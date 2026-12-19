# 请求分页虚存页面替换算法模拟（oslab）

操作系统原理实践项目：按《Linux 操作系统实验教程》第 6 章实验 2 的要求，实现请求分页虚存页面替换算法模拟程序。核心实现 OPT、FIFO、LRU、Clock 四种算法，并拓展实现 LFU、SCR 两种算法，支持彩色区分命中/置换/装入空闲块、逐次访问明细、缺页率统计、CSV 导出与多页框数扫描。

## 目录结构

```text
.
├─ src/
│  ├─ vm.h        公共数据结构、算法入口签名与函数声明
│  ├─ block.c     主存块操作、统计计算与终端表格/颜色输出
│  ├─ algo.c      六种置换算法实现与算法注册表
│  └─ main.c      命令行解析、引用串生成、主流程、CSV 与扫描
├─ tests/
│  ├─ verify.py   独立 Python 模拟，与程序输出交叉核对
│  ├─ plot.py     读取 CSV 生成报告图表
│  └─ run_tests.sh
├─ docs/          运行记录 txt、统计 CSV、报告图表 PNG（实践报告另见其目录）
├─ Makefile
└─ 项目推进计划书.md
```

## 编译与运行

Ubuntu（课程验收环境）：

```bash
make            # 生成可执行文件 vm
./vm            # 用默认样例串跑六种算法
make clean      # 清理 build/ 与 vm
```

Windows（MinGW）下未装 make 时等价命令：

```powershell
gcc -std=c99 -Wall -Wextra -O2 -o vm.exe src/main.c src/block.c src/algo.c
```

## 命令行参数

| 选项 | 说明 | 默认值 |
| --- | --- | --- |
| `-b, --blocks N` | 页框数，1 到 64 | 3 |
| `-p, --pages N` | 页面数，1 到 64 | 引用串最大页号 + 1 |
| `-s, --page-size N` | 页面大小（字节） | 1024 |
| `-r, --ref "a b c"` | 自定义引用串，空格或逗号分隔 | 内置经典样例串 |
| `-n, --len N` | 生成长度为 N 的随机引用串 | 不使用 |
| `-d, --seed N` | 随机种子（32 位 LCG，跨平台可复现） | 1 |
| `-a, --algo NAME` | 只运行指定算法：`opt` `fifo` `lru` `lfu` `scr` `clock` `all` | all |
| `-q, --quiet` | 不输出逐次访问明细，只输出汇总 | 输出明细 |
| `-c, --csv PATH` | 导出统计 CSV | 不导出 |
| `-w, --sweep` | 页框数从 1 扫描到页面数并输出 CSV | 不扫描 |
| `-m, --no-color` | 关闭 ANSI 颜色（输出不是终端时自动关闭） | 跟随终端 |
| `-h, --help` | 显示帮助 | — |

## 运行示例

默认样例（经典引用串，3 页框）：

```bash
./vm
```

汇总结果（访问 20 次）：

```text
算法     缺页次数  置换次数  命中次数   缺页率    命中率
--------------------------------------------------------------
opt             9         6        11    45.00%    55.00%
fifo           15        12         5    75.00%    25.00%
lru            12         9         8    60.00%    40.00%
lfu            11         8         9    55.00%    45.00%
scr            14        11         6    70.00%    30.00%
clock          14        11         6    70.00%    30.00%
```

常用命令：

```bash
./vm -a lru -b 4                     # 只跑 LRU，4 个页框
./vm -q -m -c docs/summary.csv       # 静默无色，导出六算法汇总 CSV
./vm -w -m -q -c docs/sweep.csv      # 页框数 1..8 扫描并导出 CSV
./vm -r "1 2 3 4 1 2 5 1 2 3 4 5" -p 6 -a fifo -w -m   # 复现 FIFO 的 Belady 异常
./vm -n 30 -d 7 -p 8 -b 4            # 固定种子随机串
```

## 六种算法的语义约定

- **OPT**：淘汰未来最长时间不再被访问的页面；距离相同或均不再访问时淘汰块下标较小者。
- **FIFO**：淘汰最先装入主存的页面（按 `loadTime` 最小者），命中不改变装入次序。
- **LRU**：淘汰最近最久未被访问的页面（按 `lastTime` 最小者）。
- **LFU**：淘汰当前驻留期间访问次数最少的页面；次数相同按 LRU 规则，仍相同取块下标较小者；页面换出后计数丢弃，重新装入从 1 开始。
- **SCR（简单时钟）**：按装入次序排队，被访问的页访问位置 1；缺页时检查队首页，访问位为 1 则清 0 并移到队尾给第二次机会，为 0 则淘汰。装入时访问位置 1。
- **Clock**：主存块组成环形队列并维护扫描指针，被访问的页访问位置 1；缺页时指针循环扫描，遇 1 清 0 后移，遇 0 淘汰并装入，装入后指针后移。装入时访问位置 1。
- 统计口径：缺页次数 = 装入空闲块次数 + 置换次数；命中率 = 1 - 缺页率。
- 颜色约定：命中绿色、缺页装入空闲块黄色、缺页置换红色；SCR 与 Clock 在明细模式下会输出 `->` 开头的访问位清除日志。

## 测试

```bash
make
python3 tests/verify.py ./vm      # 或 bash tests/run_tests.sh
```

`tests/verify.py` 用一份独立的 Python 模拟对六种算法在固定样例、固定种子随机串、不同页框数与边界条件（页框数为 1、页框数不小于页面数、单页重复串、非法参数）下的结果逐项比对，并核对教材手算值：3 页框固定样例下 OPT 9 次、FIFO 15 次、LRU 12 次缺页。

## 数据与图表

`docs/` 下的文件由程序与本脚本生成，可完整复现：

| 文件 | 来源 |
| --- | --- |
| `run_all_detail.txt` | `./vm -m` 的完整逐次访问输出 |
| `run_summary.txt` | `./vm -q -m` 的汇总输出 |
| `summary.csv` | `./vm -q -m -c docs/summary.csv` |
| `sweep.csv` | `./vm -q -m -w -c docs/sweep.csv` |
| `belady_fifo.csv` | `./vm -r "1 2 3 4 1 2 5 1 2 3 4 5" -p 6 -a fifo -w -m -c docs/belady_fifo.csv` |
| `fig_compare.png` 等 | `python3 tests/plot.py` |

## 说明

- 退出码：正常 0，参数或文件错误 1。
- 源码不依赖除 C 标准库以外的任何库；Windows 下仅用 `<io.h>` 判断终端状态，Linux 下用 `<unistd.h>`。
- 提交压缩包时不包含 `build/`、`vm`/`vm.exe` 等编译产物，`.gitignore` 已忽略。