#include "vm.h"
#include <ctype.h>

/* 六种页面置换算法的实现，统一入口签名见 vm.h 中的 Algo */

static void load_page(Block *b, int idx, int page, long long tick)
{
    b[idx].pageID = page;
    b[idx].state = BLOCK_BUSY;
    b[idx].loadTime = tick;
    b[idx].lastTime = tick;
    b[idx].time = tick;
    b[idx].count = 1;
    b[idx].refBit = 1;
}

/* OPT：淘汰未来最长时间不再被访问的页面；距离相同或均不再访问时取块下标小者 */
static void algo_opt(Block *b, int n, const int *ref, int nRef,
                     Stats *st, int verbose, int useColor, FILE *out)
{
    int t, i, k;

    block_reset(b, n);
    stats_reset(st);

    for (t = 0; t < nRef; t++) {
        int page = ref[t];
        int hit = block_find_page(b, n, page);
        int hi, victim = -1;
        EventType evt;

        if (hit >= 0) {
            b[hit].lastTime = t + 1;
            b[hit].time = t + 1;
            b[hit].refBit = 1;
            st->accesses++;
            st->hits++;
            evt = EVT_HIT;
            hi = hit;
        } else {
            int idle = block_find_idle(b, n);
            st->accesses++;
            st->faults++;

            if (idle >= 0) {
                evt = EVT_LOAD;
                hi = idle;
            } else {
                int v = 0;
                int maxDist = -1;
                for (i = 0; i < n; i++) {
                    int dist = nRef - t; /* 本次访问之后不再出现时的距离 */
                    for (k = t + 1; k < nRef; k++) {
                        if (ref[k] == b[i].pageID) {
                            dist = k - t;
                            break;
                        }
                    }
                    if (dist > maxDist) {
                        maxDist = dist;
                        v = i;
                    }
                }
                evt = EVT_REPLACE;
                hi = v;
                victim = b[v].pageID;
                st->replacements++;
            }
            load_page(b, hi, page, t + 1);
            b[hi].refBit = 1;
        }

        if (verbose)
            print_step(out, useColor, b, n, t + 1, page, evt, victim, hi);
    }
}

/* FIFO：淘汰最先装入主存的页面，命中不改变装入次序 */
static void algo_fifo(Block *b, int n, const int *ref, int nRef,
                      Stats *st, int verbose, int useColor, FILE *out)
{
    int t;

    block_reset(b, n);
    stats_reset(st);

    for (t = 0; t < nRef; t++) {
        int page = ref[t];
        int hit = block_find_page(b, n, page);
        int hi, victim = -1;
        EventType evt;
        long long now = t + 1;

        if (hit >= 0) {
            b[hit].lastTime = now;
            b[hit].refBit = 1;
            st->accesses++;
            st->hits++;
            evt = EVT_HIT;
            hi = hit;
        } else {
            int idle = block_find_idle(b, n);
            st->accesses++;
            st->faults++;

            if (idle >= 0) {
                evt = EVT_LOAD;
                hi = idle;
            } else {
                hi = block_oldest(b, n);
                victim = b[hi].pageID;
                st->replacements++;
                evt = EVT_REPLACE;
            }
            load_page(b, hi, page, now);
        }

        if (verbose)
            print_step(out, useColor, b, n, t + 1, page, evt, victim, hi);
    }
}

/* LRU：淘汰最近最久未被使用的页面 */
static void algo_lru(Block *b, int n, const int *ref, int nRef,
                     Stats *st, int verbose, int useColor, FILE *out)
{
    int t;

    block_reset(b, n);
    stats_reset(st);

    for (t = 0; t < nRef; t++) {
        int page = ref[t];
        int hit = block_find_page(b, n, page);
        int hi, victim = -1;
        EventType evt;
        long long now = t + 1;

        if (hit >= 0) {
            b[hit].lastTime = now;
            b[hit].time = now;
            b[hit].refBit = 1;
            st->accesses++;
            st->hits++;
            evt = EVT_HIT;
            hi = hit;
        } else {
            int idle = block_find_idle(b, n);
            st->accesses++;
            st->faults++;

            if (idle >= 0) {
                evt = EVT_LOAD;
                hi = idle;
            } else {
                int i;
                hi = 0;
                for (i = 1; i < n; i++) {
                    if (b[i].lastTime < b[hi].lastTime)
                        hi = i;
                }
                victim = b[hi].pageID;
                st->replacements++;
                evt = EVT_REPLACE;
            }
            load_page(b, hi, page, now);
        }

        if (verbose)
            print_step(out, useColor, b, n, t + 1, page, evt, victim, hi);
    }
}

/* LFU：淘汰驻留期间访问次数最少的页面；次数相同按 LRU 规则，仍相同取块下标小者 */
static void algo_lfu(Block *b, int n, const int *ref, int nRef,
                     Stats *st, int verbose, int useColor, FILE *out)
{
    int t;

    block_reset(b, n);
    stats_reset(st);

    for (t = 0; t < nRef; t++) {
        int page = ref[t];
        int hit = block_find_page(b, n, page);
        int hi, victim = -1;
        EventType evt;
        long long now = t + 1;

        if (hit >= 0) {
            b[hit].count++;
            b[hit].lastTime = now;
            b[hit].refBit = 1;
            st->accesses++;
            st->hits++;
            evt = EVT_HIT;
            hi = hit;
        } else {
            int idle = block_find_idle(b, n);
            st->accesses++;
            st->faults++;

            if (idle >= 0) {
                evt = EVT_LOAD;
                hi = idle;
            } else {
                int i;
                hi = 0;
                for (i = 1; i < n; i++) {
                    if (b[i].count < b[hi].count ||
                        (b[i].count == b[hi].count &&
                         b[i].lastTime < b[hi].lastTime))
                        hi = i;
                }
                victim = b[hi].pageID;
                st->replacements++;
                evt = EVT_REPLACE;
            }
            load_page(b, hi, page, now); /* 换入页计数从 1 重新开始 */
        }

        if (verbose)
            print_step(out, useColor, b, n, t + 1, page, evt, victim, hi);
    }
}

/* SCR：简单时钟算法。按装入次序排队，访问位置 1；
 * 缺页时检查队首页：访问位为 1 则清 0 并移到队尾给第二次机会，为 0 则淘汰 */
static void algo_scr(Block *b, int n, const int *ref, int nRef,
                     Stats *st, int verbose, int useColor, FILE *out)
{
    int t;
    long long tick = 0;

    block_reset(b, n);
    stats_reset(st);

    for (t = 0; t < nRef; t++) {
        int page = ref[t];
        int hit = block_find_page(b, n, page);
        int hi, victim = -1;
        EventType evt;

        if (hit >= 0) {
            b[hit].lastTime = t + 1;
            b[hit].refBit = 1;
            st->accesses++;
            st->hits++;
            evt = EVT_HIT;
            hi = hit;
        } else {
            int idle = block_find_idle(b, n);
            st->accesses++;
            st->faults++;

            if (idle >= 0) {
                evt = EVT_LOAD;
                hi = idle;
            } else {
                int frontier;
                for (;;) {
                    frontier = block_oldest(b, n);
                    if (b[frontier].refBit == 1) {
                        b[frontier].refBit = 0;
                        b[frontier].loadTime = ++tick; /* 移到队尾 */
                        if (verbose)
                            fprintf(out, "        -> 页面 %d 访问位为 1，清 0 并给第二次机会\n",
                                    b[frontier].pageID);
                    } else {
                        break;
                    }
                }
                hi = frontier;
                victim = b[hi].pageID;
                st->replacements++;
                evt = EVT_REPLACE;
            }
            load_page(b, hi, page, ++tick);
        }

        if (verbose)
            print_step(out, useColor, b, n, t + 1, page, evt, victim, hi);
    }
}

/* Clock：主存块成环，维护扫描指针；访问位置 1；
 * 缺页时指针循环扫描：遇 1 清 0 并后移，遇 0 即淘汰，装入后指针后移 */
static void algo_clock(Block *b, int n, const int *ref, int nRef,
                       Stats *st, int verbose, int useColor, FILE *out)
{
    int t;
    int hand = 0;
    long long tick = 0;

    block_reset(b, n);
    stats_reset(st);

    for (t = 0; t < nRef; t++) {
        int page = ref[t];
        int hit = block_find_page(b, n, page);
        int hi, victim = -1;
        EventType evt;

        if (hit >= 0) {
            b[hit].lastTime = t + 1;
            b[hit].refBit = 1;
            st->accesses++;
            st->hits++;
            evt = EVT_HIT;
            hi = hit;
        } else {
            int idle = block_find_idle(b, n);
            st->accesses++;
            st->faults++;

            if (idle >= 0) {
                evt = EVT_LOAD;
                hi = idle;
            } else {
                while (b[hand].refBit == 1) {
                    b[hand].refBit = 0;
                    if (verbose)
                        fprintf(out, "        -> 指针扫描到页面 %d，访问位清 0，指针后移\n",
                                b[hand].pageID);
                    hand = (hand + 1) % n;
                }
                hi = hand;
                hand = (hand + 1) % n;
                victim = b[hi].pageID;
                st->replacements++;
                evt = EVT_REPLACE;
            }
            load_page(b, hi, page, ++tick);
        }

        if (verbose)
            print_step(out, useColor, b, n, t + 1, page, evt, victim, hi);
    }
}

const Algo g_algos[] = {
    {"opt",   "OPT 最佳置换算法",        algo_opt},
    {"fifo",  "FIFO 先进先出置换算法",   algo_fifo},
    {"lru",   "LRU 最近最久未使用算法",  algo_lru},
    {"lfu",   "LFU 最少使用频率算法",    algo_lfu},
    {"scr",   "SCR 简单时钟算法",        algo_scr},
    {"clock", "Clock 时钟置换算法",      algo_clock},
};

const int g_algoCount = (int)(sizeof(g_algos) / sizeof(g_algos[0]));

static int str_ieq(const char *a, const char *b)
{
    while (*a && *b) {
        if (tolower((unsigned char)*a) != tolower((unsigned char)*b))
            return 0;
        a++;
        b++;
    }
    return *a == '\0' && *b == '\0';
}

const Algo *algo_find(const char *name)
{
    int i;
    for (i = 0; i < g_algoCount; i++) {
        if (str_ieq(g_algos[i].name, name))
            return &g_algos[i];
    }
    return NULL;
}