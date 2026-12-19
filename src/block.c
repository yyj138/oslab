#include "vm.h"

/* 主存块与统计量的公共操作，以及终端输出辅助 */

void block_reset(Block *b, int n)
{
    int i;
    for (i = 0; i < n; i++) {
        b[i].pageID = -1;
        b[i].state = BLOCK_IDLE;
        b[i].loadTime = 0;
        b[i].lastTime = 0;
        b[i].time = 0;
        b[i].count = 0;
        b[i].refBit = 0;
    }
}

int block_find_page(const Block *b, int n, int page)
{
    int i;
    for (i = 0; i < n; i++) {
        if (b[i].state == BLOCK_BUSY && b[i].pageID == page)
            return i;
    }
    return -1;
}

int block_find_idle(const Block *b, int n)
{
    int i;
    for (i = 0; i < n; i++) {
        if (b[i].state == BLOCK_IDLE)
            return i;
    }
    return -1;
}

/* 返回装入时刻最早的块下标；平局取下标小者；无忙块时返回 -1 */
int block_oldest(const Block *b, int n)
{
    int i, idx = -1;
    for (i = 0; i < n; i++) {
        if (b[i].state != BLOCK_BUSY)
            continue;
        if (idx < 0 || b[i].loadTime < b[idx].loadTime)
            idx = i;
    }
    return idx;
}

void stats_reset(Stats *s)
{
    s->accesses = 0;
    s->hits = 0;
    s->faults = 0;
    s->replacements = 0;
}

double stats_fault_rate(const Stats *s)
{
    return s->accesses ? (double)s->faults / (double)s->accesses : 0.0;
}

double stats_hit_rate(const Stats *s)
{
    return s->accesses ? (double)s->hits / (double)s->accesses : 0.0;
}

/* ----- 终端输出 ----- */

#define COL_RESET  "\033[0m"
#define COL_GREEN  "\033[1;32m"
#define COL_YELLOW "\033[1;33m"
#define COL_RED    "\033[1;31m"

/* 事件文本按显示宽度补齐到 20 列，中文按两列估算 */
static const char *event_text(EventType evt)
{
    switch (evt) {
    case EVT_HIT:     return "命中";
    case EVT_LOAD:    return "缺页-装入空闲块";
    default:          return "缺页-置换";
    }
}

static const char *event_padded(EventType evt)
{
    switch (evt) {
    case EVT_HIT:     return "命中                ";
    case EVT_LOAD:    return "缺页-装入空闲块     ";
    default:          return "缺页-置换           ";
    }
}

static const char *event_color(EventType evt)
{
    switch (evt) {
    case EVT_HIT:     return COL_GREEN;
    case EVT_LOAD:    return COL_YELLOW;
    default:          return COL_RED;
    }
}

void print_step_header(FILE *out)
{
    fprintf(out, " 序号  页面  事件                淘汰页  主存块状态\n");
}

void print_step(FILE *out, int useColor, const Block *blocks, int n,
                int accessNo, int page, EventType evt, int victim, int highlightIdx)
{
    int i;
    const char *col = useColor ? event_color(evt) : "";
    const char *reset = useColor ? COL_RESET : "";

    fprintf(out, " %4d  %4d  %s", accessNo, page, event_padded(evt));
    if (victim >= 0)
        fprintf(out, "  %4d  ", victim);
    else
        fprintf(out, "     -  ");

    for (i = 0; i < n; i++) {
        if (blocks[i].state != BLOCK_BUSY) {
            fprintf(out, "[  ] ");
        } else if (i == highlightIdx) {
            fprintf(out, "%s[%2d]%s ", col, blocks[i].pageID, reset);
        } else {
            fprintf(out, "[%2d] ", blocks[i].pageID);
        }
    }
    fprintf(out, "\n");
    (void)event_text; /* 保留原始事件名，便于后续扩展 */
    (void)reset;
}

void print_result_line(FILE *out, const char *algo, const Stats *s)
{
    fprintf(out,
            "汇总[%s]: 访问 %lu 次, 缺页 %lu 次 (缺页率 %.2f%%), "
            "置换 %lu 次, 命中 %lu 次 (命中率 %.2f%%)\n",
            algo, s->accesses, s->faults, stats_fault_rate(s) * 100.0,
            s->replacements, s->hits, stats_hit_rate(s) * 100.0);
}