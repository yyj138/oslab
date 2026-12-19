#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""根据 vm 导出的 CSV 绘制报告用统计图。

数据文件（均由 vm 生成，位于 docs/）:
    summary.csv      固定样例 3 页框六算法汇总   -> fig_compare.png
    sweep.csv        固定样例页框数 1..8 扫描     -> fig_sweep.png
    belady_fifo.csv  FIFO 的 Belady 异常用例     -> fig_belady.png

用法:
    python3 tests/plot.py
"""

import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")

ALGO_ORDER = ["opt", "fifo", "lru", "lfu", "scr", "clock"]
ALGO_LABEL = {"opt": "OPT", "fifo": "FIFO", "lru": "LRU",
              "lfu": "LFU", "scr": "SCR", "clock": "Clock"}


def setup_font():
    candidates = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
                  "WenQuanYi Micro Hei", "Source Han Sans SC", "PingFang SC"]
    names = {f.name for f in font_manager.fontManager.ttflist}
    for c in candidates:
        if c in names:
            plt.rcParams["font.sans-serif"] = [c, "DejaVu Sans"]
            plt.rcParams["axes.unicode_minus"] = False
            return c
    print("警告: 未找到中文字体，图中中文可能显示为方框", file=sys.stderr)
    return None


def read_csv(name):
    with open(os.path.join(DOCS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plot_compare():
    rows = {r["algo"]: r for r in read_csv("summary.csv")}
    algos = [a for a in ALGO_ORDER if a in rows]
    faults = [int(rows[a]["faults"]) for a in algos]
    rates = [float(rows[a]["fault_rate"]) * 100 for a in algos]
    colors = ["#2f6fb0", "#d95f4b", "#3f9b61", "#e0a022", "#7d5bb5", "#4a4a4a"]

    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    bars = ax.bar([ALGO_LABEL[a] for a in algos], faults,
                  color=colors[:len(algos)], width=0.56)
    for bar, n, r in zip(bars, faults, rates):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                "%d 次\n%.1f%%" % (n, r), ha="center", va="bottom", fontsize=9)
    ax.set_ylim(0, max(faults) * 1.25)
    ax.set_xlabel("页面置换算法")
    ax.set_ylabel("缺页次数（访问 20 次）")
    ax.set_title("固定样例 3 页框下六种算法缺页次数对比")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(DOCS, "fig_compare.png"), dpi=160)
    plt.close(fig)


def plot_sweep():
    rows = read_csv("sweep.csv")
    frames = sorted({int(r["frames"]) for r in rows})
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    markers = ["o", "s", "^", "v", "D", "x"]
    for i, algo in enumerate(ALGO_ORDER):
        pts = {int(r["frames"]): float(r["fault_rate"]) * 100
               for r in rows if r["algo"] == algo}
        if not pts:
            continue
        ax.plot(sorted(pts), [pts[f] for f in sorted(pts)],
                marker=markers[i % len(markers)], linewidth=1.6,
                label=ALGO_LABEL[algo])
    ax.set_xticks(frames)
    ax.set_xlabel("页框数")
    ax.set_ylabel("缺页率（%）")
    ax.set_title("固定样例在不同页框数下的缺页率变化")
    ax.set_ylim(bottom=0)
    ax.grid(linestyle="--", alpha=0.35)
    ax.legend(ncol=3, frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(DOCS, "fig_sweep.png"), dpi=160)
    plt.close(fig)


def plot_belady():
    rows = [r for r in read_csv("belady_fifo.csv") if r["algo"] == "fifo"]
    rows.sort(key=lambda r: int(r["frames"]))
    xs = [int(r["frames"]) for r in rows]
    ys = [int(r["faults"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(xs, ys, marker="o", color="#d95f4b", linewidth=1.8)
    for x, y in zip(xs, ys):
        ax.annotate(str(y), (x, y), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=9)
        if x in (3, 4):
            ax.plot([x], [y], marker="o", markersize=10, markerfacecolor="none",
                    markeredgecolor="#2f6fb0", markeredgewidth=1.6)
    ax.annotate("3 页框 9 次 -> 4 页框 10 次\n出现 Belady 异常",
                xy=(3.45, 9.3), xytext=(1.05, 5.2), fontsize=9,
                arrowprops=dict(arrowstyle="->", color="#2f6fb0"))
    ax.set_xticks(xs)
    ax.set_ylim(0, max(ys) + 2.5)
    ax.set_xlabel("页框数")
    ax.set_ylabel("缺页次数")
    ax.set_title("FIFO 算法的 Belady 异常示例（引用串 1 2 3 4 1 2 5 1 2 3 4 5）")
    ax.grid(linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(DOCS, "fig_belady.png"), dpi=160)
    plt.close(fig)


def main():
    setup_font()
    plot_compare()
    plot_sweep()
    plot_belady()
    print("已生成: fig_compare.png, fig_sweep.png, fig_belady.png（位于 docs/）")


if __name__ == "__main__":
    main()