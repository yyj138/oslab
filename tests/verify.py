#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立模拟六种页面置换算法，与 vm 可执行程序导出的 CSV 做交叉核对。

用法:
    python3 tests/verify.py [可执行文件路径，默认 ./vm]
"""

import csv
import os
import subprocess
import sys
import tempfile

ALGOS = ["opt", "fifo", "lru", "lfu", "scr", "clock"]
SAMPLE = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]


def gen_ref(seed, length, pages):
    """与 src/main.c 相同的 32 位 LCG，用于核对随机引用串"""
    ref = []
    s = seed
    for _ in range(length):
        s = (s * 1103515245 + 12345) & 0xFFFFFFFF
        ref.append(((s >> 16) & 0x7FFF) % pages)
    return ref


def simulate_opt(ref, frames):
    slots = [None] * frames
    faults = hits = repl = 0
    for t, page in enumerate(ref):
        if page in slots:
            hits += 1
            continue
        faults += 1
        if None in slots:
            slots[slots.index(None)] = page
            continue
        repl += 1
        victim, max_dist = 0, -1
        for i, s in enumerate(slots):
            dist = len(ref) - t  # 之后不再出现
            for k in range(t + 1, len(ref)):
                if ref[k] == s:
                    dist = k - t
                    break
            if dist > max_dist:
                max_dist, victim = dist, i
        slots[victim] = page
    return faults, repl, hits


def simulate(algo, ref, frames):
    """模拟 OPT/FIFO/LRU/LFU/SCR/Clock，返回 (faults, replacements, hits)。"""
    if algo == "opt":
        return simulate_opt(ref, frames)

    slots = []      # 每个元素为 dict(page, load, last, count, ref)
    order = []      # FIFO 与 SCR 的队列（存块下标）
    hand = 0        # Clock 指针
    faults = hits = repl = 0
    tick = 0

    def load(page):
        nonlocal tick
        tick += 1
        return {"page": page, "load": tick, "last": tick, "count": 1, "ref": 1}

    for page in ref:
        hit = next((i for i, s in enumerate(slots) if s["page"] == page), None)
        if hit is not None:
            hits += 1
            tick += 1
            slots[hit]["last"] = tick
            slots[hit]["ref"] = 1
            if algo == "lfu":
                slots[hit]["count"] += 1
            continue

        faults += 1
        if len(slots) < frames:          # 直接装入空闲块
            slots.append(load(page))
            if algo in ("fifo", "scr"):
                order.append(len(slots) - 1)
            continue

        repl += 1
        if algo == "fifo":
            victim = min(order, key=lambda i: slots[i]["load"])
            order.remove(victim)
            slots[victim] = load(page)
            order.append(victim)
        elif algo == "lru":
            victim = min(range(len(slots)), key=lambda i: slots[i]["last"])
            slots[victim] = load(page)
        elif algo == "lfu":
            victim = min(range(len(slots)),
                         key=lambda i: (slots[i]["count"], slots[i]["last"], i))
            slots[victim] = load(page)
        elif algo == "scr":
            while True:
                front = order.pop(0)
                if slots[front]["ref"] == 1:
                    slots[front]["ref"] = 0
                    order.append(front)
                else:
                    victim = front
                    break
            slots[victim] = load(page)
            order.append(victim)
        elif algo == "clock":
            while slots[hand]["ref"] == 1:
                slots[hand]["ref"] = 0
                hand = (hand + 1) % frames
            victim = hand
            hand = (hand + 1) % frames
            slots[victim] = load(page)
    return faults, repl, hits


def run_vm(exe, args):
    res = subprocess.run([os.path.abspath(exe)] + args, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError("vm 运行失败: %s\n%s" % (args, res.stderr))
    return res.stdout


def read_summary_csv(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["algo"]] = (int(row["faults"]), int(row["replacements"]),
                                int(row["hits"]))
    return out


def check_case(exe, name, ref_args, ref, frames, pages):
    """用 vm 导出汇总 CSV，与 Python 模拟结果逐算法核对"""
    ok = True
    with tempfile.TemporaryDirectory() as td:
        csv_path = os.path.join(td, "out.csv")
        args = ref_args + ["-b", str(frames), "-p", str(pages), "-q", "-m",
                           "-c", csv_path]
        run_vm(exe, args)
        got = read_summary_csv(csv_path)
        for algo in ALGOS:
            exp = simulate(algo, ref, frames)
            if got.get(algo) != exp:
                ok = False
                print("  [FAIL] %s %s frames=%d: vm=%s sim=%s"
                      % (name, algo, frames, got.get(algo), exp))
    print("  [%s] %s frames=%d" % ("OK" if ok else "FAIL", name, frames))
    return ok


def check_sweep(exe, name, ref_args, ref, pages):
    """核对 --sweep 输出的每一行"""
    ok = True
    with tempfile.TemporaryDirectory() as td:
        csv_path = os.path.join(td, "sweep.csv")
        run_vm(exe, ref_args + ["-p", str(pages), "-m", "-w", "-c", csv_path])
        with open(csv_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            algo = row["algo"]
            exp = simulate(algo, ref, int(row["frames"]))
            got = (int(row["faults"]), int(row["replacements"]), int(row["hits"]))
            if got != exp:
                ok = False
                print("  [FAIL] sweep %s frames=%s: vm=%s sim=%s"
                      % (name, algo, row["frames"], got, exp))
    print("  [%s] %s sweep 页框数 1..%d（共 %d 行）"
          % ("OK" if ok else "FAIL", name, pages, len(rows)))
    return ok


def main():
    exe = sys.argv[1] if len(sys.argv) > 1 else "./vm"
    all_ok = True

    print("1) 经典样例手算值核对（3 页框: OPT=9, FIFO=15, LRU=12）")
    for algo, faults in (("opt", 9), ("fifo", 15), ("lru", 12)):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "a.csv")
            run_vm(exe, ["-a", algo, "-q", "-m", "-c", p])
            got = read_summary_csv(p)[algo][0]
            ok = got == faults
            all_ok &= ok
            print("  [%s] %s 缺页次数=%d（期望 %d）"
                  % ("OK" if ok else "FAIL", algo, got, faults))

    print("2) 固定样例 3 页框与逐页框扫描（1..8）核对")
    all_ok &= check_case(exe, "sample", [], SAMPLE, 3, 8)
    all_ok &= check_sweep(exe, "sample", [], SAMPLE, 8)

    print("3) 随机引用串交叉核对（固定 seed）")
    for seed, length, pages, frames in ((1, 15, 5, 3), (2, 30, 6, 3),
                                        (7, 60, 8, 4), (42, 40, 4, 5)):
        ref = gen_ref(seed, length, pages)
        ref_args = ["-n", str(length), "-d", str(seed), "-p", str(pages)]
        all_ok &= check_case(exe, "random(seed=%d,len=%d,pages=%d)"
                             % (seed, length, pages), ref_args, ref, frames, pages)
        all_ok &= check_sweep(exe, "random(seed=%d)" % seed, ref_args, ref, pages)

    print("4) 边界用例")
    all_ok &= check_case(exe, "frames=1", [], SAMPLE, 1, 8)
    all_ok &= check_case(exe, "frames=pages", [], SAMPLE, 8, 8)
    all_ok &= check_case(exe, "frames>pages", [], SAMPLE, 10, 8)
    all_ok &= check_case(exe, "single-page", ["-r", "3 3 3 3 3"], [3, 3, 3, 3, 3], 2, 4)
    big_ref = gen_ref(123, 50, 10)
    all_ok &= check_sweep(exe, "random(seed=123,len=50,pages=10)",
                          ["-n", "50", "-d", "123", "-p", "10"], big_ref, 10)

    print("5) 非法参数应返回非 0 且给出中文提示")
    bad_cases = [
        ["-b", "0"], ["-b", "65"], ["-p", "0"], ["-r", "1 a 3"],
        ["-r", "1 9 3", "-p", "5"], ["-s", "0"], ["-a", "nope"], ["--unknown"],
    ]
    for args in bad_cases:
        res = subprocess.run([os.path.abspath(exe)] + args, capture_output=True, text=True)
        ok = res.returncode != 0 and ("错误" in res.stderr)
        all_ok &= ok
        print("  [%s] %s -> exit=%d %s"
              % ("OK" if ok else "FAIL", " ".join(args), res.returncode,
                 res.stderr.strip()[:40]))

    print("\n全部通过" if all_ok else "\n存在未通过项")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())