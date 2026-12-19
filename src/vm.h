#ifndef VM_H
#define VM_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>

#define MAX_FRAMES   64
#define MAX_PAGES    64
#define MAX_REF_LEN  4096
#define MAX_ALGOS    8

/* 主存块状态 */
#define BLOCK_IDLE 0
#define BLOCK_BUSY 1

/* 一次页面访问的事件类型 */
typedef enum {
    EVT_HIT = 0,      /* 命中 */
    EVT_LOAD = 1,     /* 缺页，直接装入空闲块 */
    EVT_REPLACE = 2   /* 缺页，置换后装入 */
} EventType;

/* 主存块：在书框架 Block 的基础上扩展 LFU 计数与 Clock 族访问位 */
typedef struct {
    int pageID;          /* 驻留页号，空闲块为 -1 */
    int state;           /* BLOCK_IDLE / BLOCK_BUSY */
    long long loadTime;  /* 装入时刻，FIFO 与 SCR 使用 */
    long long lastTime;  /* 最近访问时刻，LRU 使用 */
    long long time;      /* 书框架中的时间字段，保留用于对照 */
    int count;           /* 驻留期间访问次数，LFU 使用 */
    int refBit;          /* 访问位，SCR 与 Clock 使用 */
} Block;

/* 单次运行的统计量 */
typedef struct {
    unsigned long accesses;      /* 总访问次数 */
    unsigned long hits;          /* 命中次数 */
    unsigned long faults;        /* 缺页次数（装入 + 置换） */
    unsigned long replacements;  /* 置换次数 */
} Stats;

/* 算法描述与统一入口 */
typedef struct {
    const char *name;    /* 英文短名，用于命令行与 CSV */
    const char *cname;   /* 中文名，用于终端标题 */
    void (*run)(Block *blocks, int nBlocks, const int *ref, int nRef,
                Stats *st, int verbose, int useColor, FILE *out);
} Algo;

/* ===== block.c ===== */
void block_reset(Block *b, int n);
int  block_find_page(const Block *b, int n, int page);
int  block_find_idle(const Block *b, int n);
int  block_oldest(const Block *b, int n);
void stats_reset(Stats *s);
double stats_fault_rate(const Stats *s);
double stats_hit_rate(const Stats *s);
void print_step_header(FILE *out);
void print_step(FILE *out, int useColor, const Block *blocks, int n,
                int accessNo, int page, EventType evt, int victim, int highlightIdx);
void print_result_line(FILE *out, const char *algo, const Stats *s);

/* ===== algo.c ===== */
extern const Algo g_algos[];
extern const int  g_algoCount;
const Algo *algo_find(const char *name);

#endif /* VM_H */