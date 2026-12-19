#if !defined(_WIN32)
#define _POSIX_C_SOURCE 200809L   /* 暴露 isatty、fileno 等 POSIX 声明 */
#endif

#include "vm.h"
#include <ctype.h>
#include <errno.h>
#include <stdint.h>

#if defined(_WIN32)
#include <io.h>
#define vm_isatty(fd)  _isatty(fd)
#define vm_fileno(f)   _fileno(f)
#else
#include <unistd.h>
#define vm_isatty(fd)  isatty(fd)
#define vm_fileno(f)   fileno(f)
#endif

/* 默认样例：操作系统教材中的经典引用串（3 页框下 OPT=9、FIFO=15、LRU=12 次缺页） */
static const int SAMPLE_REF[] = {7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1};
#define SAMPLE_LEN ((int)(sizeof(SAMPLE_REF) / sizeof(SAMPLE_REF[0])))

typedef struct {
    int blocks;          /* 页框数 */
    int pages;           /* 页面数，未显式指定时由引用串最大页号推断 */
    int pagesSet;
    int pageSize;        /* 页面大小（字节） */
    int ref[MAX_REF_LEN];
    int refLen;
    int refSet;
    unsigned long seed;
    int randLen;         /* 大于 0 时随机生成长度为 randLen 的引用串 */
    const char *algoName; /* all 或具体算法名 */
    int verbose;         /* 是否输出逐次访问明细 */
    int noColor;
    const char *csvPath;
    int sweep;
} Config;

static void usage(FILE *out)
{
    fprintf(out,
        "请求分页虚存页面替换算法模拟程序\n"
        "用法: vm [选项]\n"
        "  -b, --blocks N       页框数，1..%d（默认 3）\n"
        "  -p, --pages N        页面数，1..%d（默认按引用串最大页号+1）\n"
        "  -s, --page-size N    页面大小，字节（默认 1024）\n"
        "  -r, --ref \"a b c\"    自定义页面引用串，空格或逗号分隔\n"
        "  -n, --len N          生成长度为 N 的随机引用串\n"
        "  -d, --seed N         随机种子（默认 1，相同种子结果可复现）\n"
        "  -a, --algo NAME      只运行指定算法: opt fifo lru lfu scr clock 或 all（默认 all）\n"
        "  -q, --quiet          不输出逐次访问明细，只输出汇总\n"
        "  -c, --csv PATH       导出汇总统计到 CSV 文件\n"
        "  -w, --sweep          扫描页框数 1..页面数，输出各算法缺页率（可配合 -c 导出）\n"
        "  -m, --no-color       关闭 ANSI 颜色\n"
        "  -h, --help           显示本帮助\n"
        "默认不加引用串选项时使用内置经典样例串: 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1\n",
        MAX_FRAMES, MAX_PAGES);
}

/* 解析整数参数，返回 0 成功，-1 失败 */
static int parse_long(const char *s, long *out)
{
    char *end = NULL;
    long v;
    errno = 0;
    v = strtol(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0')
        return -1;
    *out = v;
    return 0;
}

/* 解析 "7 0 1" 或 "7,0,1" 形式的引用串，返回页数，失败返回 -1 */
static int parse_ref(const char *s, int *out, int maxLen)
{
    int cnt = 0;
    const char *p = s;

    while (*p) {
        char *end = NULL;
        long v;
        while (*p && (isspace((unsigned char)*p) || *p == ','))
            p++;
        if (!*p)
            break;
        errno = 0;
        v = strtol(p, &end, 10);
        if (errno != 0 || end == p || v < 0)
            return -1;
        if (cnt >= maxLen)
            return -1;
        out[cnt++] = (int)v;
        p = end;
    }
    return cnt > 0 ? cnt : -1;
}

/* 跨平台固定序列 LCG（显式 32 位状态），避免不同 C 库 rand() 与字长差异导致结果不可复现 */
static uint32_t lcg_next(uint32_t *state)
{
    *state = (*state) * 1103515245u + 12345u;
    return (*state >> 16) & 0x7fffu;
}

static int write_summary_csv(const char *path, const Algo *chosen[], const Stats stats[], int nChosen)
{
    int i;
    FILE *fp = fopen(path, "w");
    if (!fp) {
        fprintf(stderr, "错误: 无法写入 CSV 文件 %s\n", path);
        return -1;
    }
    fprintf(fp, "algo,faults,replacements,hits,accesses,fault_rate,hit_rate\n");
    for (i = 0; i < nChosen; i++) {
        fprintf(fp, "%s,%lu,%lu,%lu,%lu,%.4f,%.4f\n",
                chosen[i]->name, stats[i].faults, stats[i].replacements,
                stats[i].hits, stats[i].accesses,
                stats_fault_rate(&stats[i]), stats_hit_rate(&stats[i]));
    }
    fclose(fp);
    return 0;
}

static void print_summary_table(const Algo *chosen[], const Stats stats[], int nChosen)
{
    int i;
    printf("\n算法     缺页次数  置换次数  命中次数   缺页率    命中率\n");
    printf("--------------------------------------------------------------\n");
    for (i = 0; i < nChosen; i++) {
        printf("%-8s %8lu %9lu %9lu   %6.2f%%   %6.2f%%\n",
               chosen[i]->name, stats[i].faults, stats[i].replacements,
               stats[i].hits,
               stats_fault_rate(&stats[i]) * 100.0,
               stats_hit_rate(&stats[i]) * 100.0);
    }
}

static int run_sweep(const Config *cfg, const Algo *chosen[], int nChosen)
{
    int frames, j;
    FILE *csv = NULL;
    FILE *out = stdout;
    Block blocks[MAX_FRAMES];

    if (cfg->csvPath) {
        csv = fopen(cfg->csvPath, "w");
        if (!csv) {
            fprintf(stderr, "错误: 无法写入 CSV 文件 %s\n", cfg->csvPath);
            return 1;
        }
        out = csv;
    }

    fprintf(out, "frames,algo,faults,replacements,hits,accesses,fault_rate,hit_rate\n");
    for (frames = 1; frames <= cfg->pages; frames++) {
        for (j = 0; j < nChosen; j++) {
            Stats st;
            chosen[j]->run(blocks, frames, cfg->ref, cfg->refLen, &st, 0, 0, stdout);
            fprintf(out, "%d,%s,%lu,%lu,%lu,%lu,%.4f,%.4f\n",
                    frames, chosen[j]->name, st.faults, st.replacements,
                    st.hits, st.accesses,
                    stats_fault_rate(&st), stats_hit_rate(&st));
        }
    }

    if (csv) {
        fclose(csv);
        printf("已完成页框数 1..%d 的扫描，共 %d 行，结果已导出: %s\n",
               cfg->pages, cfg->pages * nChosen, cfg->csvPath);
    }
    return 0;
}

static void print_ref(const Config *cfg)
{
    int i;
    printf("页面引用串(长度 %d):", cfg->refLen);
    for (i = 0; i < cfg->refLen; i++)
        printf(" %d", cfg->ref[i]);
    printf("\n");
}

int main(int argc, char **argv)
{
    Config cfg;
    int i, j;
    const Algo *chosen[MAX_ALGOS];
    int nChosen = 0;
    int maxPage = -1;
    int color;
    Block blocks[MAX_FRAMES];
    Stats results[MAX_ALGOS];

    memset(&cfg, 0, sizeof cfg);
    cfg.blocks = 3;
    cfg.pages = 0;
    cfg.pageSize = 1024;
    cfg.seed = 1;
    cfg.algoName = "all";
    cfg.verbose = 1;

    for (i = 1; i < argc; i++) {
        const char *a = argv[i];
        long v;

        if (!strcmp(a, "-h") || !strcmp(a, "--help")) {
            usage(stdout);
            return 0;
        } else if (!strcmp(a, "-q") || !strcmp(a, "--quiet")) {
            cfg.verbose = 0;
        } else if (!strcmp(a, "-m") || !strcmp(a, "--no-color")) {
            cfg.noColor = 1;
        } else if (!strcmp(a, "-w") || !strcmp(a, "--sweep")) {
            cfg.sweep = 1;
        } else if (!strcmp(a, "-b") || !strcmp(a, "--blocks")) {
            if (i + 1 >= argc || parse_long(argv[++i], &v) < 0) { fprintf(stderr, "错误: 需要合法的页框数\n"); return 1; }
            cfg.blocks = (int)v;
        } else if (!strcmp(a, "-p") || !strcmp(a, "--pages")) {
            if (i + 1 >= argc || parse_long(argv[++i], &v) < 0) { fprintf(stderr, "错误: 需要合法的页面数\n"); return 1; }
            cfg.pages = (int)v;
            cfg.pagesSet = 1;
        } else if (!strcmp(a, "-s") || !strcmp(a, "--page-size")) {
            if (i + 1 >= argc || parse_long(argv[++i], &v) < 0) { fprintf(stderr, "错误: 需要合法的页面大小\n"); return 1; }
            cfg.pageSize = (int)v;
        } else if (!strcmp(a, "-r") || !strcmp(a, "--ref")) {
            if (i + 1 >= argc) { fprintf(stderr, "错误: --ref 缺少引用串\n"); return 1; }
            cfg.refLen = parse_ref(argv[++i], cfg.ref, MAX_REF_LEN);
            if (cfg.refLen < 0) { fprintf(stderr, "错误: 引用串格式不合法\n"); return 1; }
            cfg.refSet = 1;
        } else if (!strcmp(a, "-n") || !strcmp(a, "--len")) {
            if (i + 1 >= argc || parse_long(argv[++i], &v) < 0 || v < 1 || v > MAX_REF_LEN) { fprintf(stderr, "错误: 需要合法的随机串长度\n"); return 1; }
            cfg.randLen = (int)v;
        } else if (!strcmp(a, "-d") || !strcmp(a, "--seed")) {
            if (i + 1 >= argc || parse_long(argv[++i], &v) < 0 || v < 0) { fprintf(stderr, "错误: 需要合法的随机种子\n"); return 1; }
            cfg.seed = (unsigned long)v;
        } else if (!strcmp(a, "-a") || !strcmp(a, "--algo")) {
            if (i + 1 >= argc) { fprintf(stderr, "错误: --algo 缺少算法名\n"); return 1; }
            cfg.algoName = argv[++i];
        } else if (!strcmp(a, "-c") || !strcmp(a, "--csv")) {
            if (i + 1 >= argc) { fprintf(stderr, "错误: --csv 缺少文件路径\n"); return 1; }
            cfg.csvPath = argv[++i];
        } else {
            fprintf(stderr, "错误: 未知选项 %s（-h 查看帮助）\n", a);
            return 1;
        }
    }

    /* 构造页面引用串 */
    if (cfg.refSet) {
        /* 已由 --ref 填充 */
    } else if (cfg.randLen > 0) {
        uint32_t s = (uint32_t)cfg.seed;
        int k;
        int usePages = cfg.pagesSet ? cfg.pages : 8;
        if (usePages < 1 || usePages > MAX_PAGES) {
            fprintf(stderr, "错误: 页面数必须在 1..%d 之间\n", MAX_PAGES);
            return 1;
        }
        cfg.refLen = cfg.randLen;
        for (k = 0; k < cfg.refLen; k++)
            cfg.ref[k] = (int)(lcg_next(&s) % (uint32_t)usePages);
    } else {
        cfg.refLen = SAMPLE_LEN;
        for (i = 0; i < SAMPLE_LEN; i++)
            cfg.ref[i] = SAMPLE_REF[i];
    }

    if (cfg.refLen < 1 || cfg.refLen > MAX_REF_LEN) {
        fprintf(stderr, "错误: 引用串长度必须在 1..%d 之间\n", MAX_REF_LEN);
        return 1;
    }

    for (i = 0; i < cfg.refLen; i++) {
        if (cfg.ref[i] < 0) { fprintf(stderr, "错误: 页号不能为负数\n"); return 1; }
        if (cfg.ref[i] > maxPage)
            maxPage = cfg.ref[i];
    }

    if (!cfg.pagesSet)
        cfg.pages = maxPage + 1;
    if (cfg.pages < 1 || cfg.pages > MAX_PAGES) {
        fprintf(stderr, "错误: 页面数必须在 1..%d 之间\n", MAX_PAGES);
        return 1;
    }
    for (i = 0; i < cfg.refLen; i++) {
        if (cfg.ref[i] >= cfg.pages) {
            fprintf(stderr, "错误: 页号 %d 超出范围 [0, %d)\n", cfg.ref[i], cfg.pages);
            return 1;
        }
    }
    if (cfg.blocks < 1 || cfg.blocks > MAX_FRAMES) {
        fprintf(stderr, "错误: 页框数必须在 1..%d 之间\n", MAX_FRAMES);
        return 1;
    }
    if (cfg.pageSize < 1) {
        fprintf(stderr, "错误: 页面大小必须为正整数\n");
        return 1;
    }

    /* 解析算法列表 */
    if (!strcmp(cfg.algoName, "all")) {
        for (i = 0; i < g_algoCount; i++)
            chosen[nChosen++] = &g_algos[i];
    } else {
        const Algo *a = algo_find(cfg.algoName);
        if (!a) {
            fprintf(stderr, "错误: 未知算法 %s（可选 opt fifo lru lfu scr clock all）\n", cfg.algoName);
            return 1;
        }
        chosen[nChosen++] = a;
    }

    if (cfg.sweep)
        return run_sweep(&cfg, chosen, nChosen);

    color = !cfg.noColor && vm_isatty(vm_fileno(stdout));

    printf("页框数: %d    页面数: %d    页面大小: %d 字节\n", cfg.blocks, cfg.pages, cfg.pageSize);
    print_ref(&cfg);

    for (j = 0; j < nChosen; j++) {
        printf("\n--- 算法: %s ---\n", chosen[j]->cname);
        if (cfg.verbose)
            print_step_header(stdout);
        chosen[j]->run(blocks, cfg.blocks, cfg.ref, cfg.refLen,
                       &results[j], cfg.verbose, color, stdout);
        print_result_line(stdout, chosen[j]->cname, &results[j]);
    }

    if (nChosen > 1)
        print_summary_table(chosen, results, nChosen);

    if (cfg.csvPath) {
        if (write_summary_csv(cfg.csvPath, chosen, results, nChosen) < 0)
            return 1;
        printf("\n汇总统计已导出: %s\n", cfg.csvPath);
    }

    return 0;
}