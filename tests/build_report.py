#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按《操作系统原理》实践报告模板生成 docs/实践报告.docx（依赖 python-docx）。

用法:
    python tests/build_report.py [输出文件路径]
"""

from pathlib import Path
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

BASE = Path(__file__).resolve().parent.parent
DOCS = BASE / "docs"
SCREEN = DOCS / "screenshots"
SEP_TEXT = "-" * 139

doc = Document()

# ---------- 页面设置（与模板一致：上下 2.54cm，左右 1.91cm） ----------
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.54)
sec.bottom_margin = Cm(2.54)
sec.left_margin = Cm(1.91)
sec.right_margin = Cm(1.91)


def add_page_number(section):
    """页脚居中显示页码，与模板一致。"""
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    set_run(run, size=10.5)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE   \\* MERGEFORMAT "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    num = OxmlElement("w:t")
    num.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, fld_sep, num, fld_end):
        run._r.append(el)


def set_run(run, cn="宋体", latin="Times New Roman", size=10.5, bold=False):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:eastAsia"), cn)


def body(text, indent=True, size=10.5, bold=False, cn="宋体", align=None,
         space_before=0, space_after=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    run = p.add_run(text)
    set_run(run, cn=cn, size=size, bold=bold)
    return p


def h2(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    run = p.add_run(text)
    set_run(run, cn="宋体", size=11, bold=True)
    return p


def h3(text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_before = Pt(3)
    pf.space_after = Pt(0)
    pf.keep_with_next = True
    run = p.add_run(text)
    set_run(run, cn="宋体", size=10.5, bold=True)
    return p


def section_label(label, value=None):
    """模板中的一级栏目标题，如“名称：”“目标：”，宋体加粗。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_before = Pt(8)
    pf.space_after = Pt(2)
    if value is None:
        pf.keep_with_next = True
    r1 = p.add_run(label)
    set_run(r1, cn="宋体", size=10.5, bold=True)
    if value is not None:
        r2 = p.add_run(value)
        set_run(r2, cn="宋体", size=10.5, bold=False)
    return p


def separator():
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_before = Pt(4)
    pf.space_after = Pt(4)
    run = p.add_run(SEP_TEXT)
    set_run(run, cn="宋体", size=10.5)
    return p


def code_block(text, size=8.0):
    lines = text.strip("\n").split("\n")
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.left_indent = Cm(0.25)
    pf.line_spacing = 1.0
    pf.space_before = Pt(3)
    pf.space_after = Pt(6)
    pf.keep_together = True
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)
    for i, line in enumerate(lines):
        run = p.add_run(line if line else " ")
        set_run(run, cn="宋体", latin="Consolas", size=size)
        if i < len(lines) - 1:
            run.add_break()
    return p


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing = 1.2
    pf.space_before = Pt(2)
    pf.space_after = Pt(6)
    run = p.add_run(text)
    set_run(run, cn="宋体", size=9.5)
    return p


def table_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing = 1.2
    pf.space_before = Pt(6)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    run = p.add_run(text)
    set_run(run, cn="宋体", size=9.5)
    return p


def _border(el, edge, val="single", sz="12"):
    b = OxmlElement("w:" + edge)
    b.set(qn("w:val"), val)
    b.set(qn("w:sz"), sz)
    b.set(qn("w:space"), "0")
    b.set(qn("w:color"), "000000")
    el.append(b)


def three_line_table(headers, rows, widths=None, font_size=9.5):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    _border(borders, "top", "single", "12")
    _border(borders, "bottom", "single", "12")
    for edge in ("left", "right", "insideH", "insideV"):
        _border(borders, edge, "none", "0")
    tblPr.append(borders)

    all_rows = [headers] + rows
    for r_idx, row_data in enumerate(all_rows):
        for c_idx, val in enumerate(row_data):
            cell = t.cell(r_idx, c_idx)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(str(val))
            set_run(run, cn="黑体" if r_idx == 0 else "宋体",
                    latin="Times New Roman", size=font_size, bold=(r_idx == 0))
            if widths:
                cell.width = Cm(widths[c_idx])
            if r_idx == 0:
                tcPr = cell._tc.get_or_add_tcPr()
                tcb = OxmlElement("w:tcBorders")
                _border(tcb, "bottom", "single", "6")
                tcPr.append(tcb)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 1.0
    set_run(sp.add_run(""), size=6)
    return t


def code_table(rows, size=7.8):
    """把所有关键源代码集中放在一个表格里。rows: [(说明, 代码文本), ...]"""
    headers = ["模块与功能", "关键源代码"]
    t = doc.add_table(rows=1 + len(rows), cols=2)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    widths = [2.6, 14.2]

    for j, h in enumerate(headers):
        cell = t.cell(0, j)
        cell.text = ""
        cell.width = Cm(widths[j])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        set_run(p.add_run(h), cn="黑体", size=9.5, bold=True)

    for r_idx, (label, code) in enumerate(rows, start=1):
        cell = t.cell(r_idx, 0)
        cell.text = ""
        cell.width = Cm(widths[0])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        set_run(p.add_run(label), cn="宋体", size=8.5)

        cell = t.cell(r_idx, 1)
        cell.text = ""
        cell.width = Cm(widths[1])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F2F2F2")
        pPr.append(shd)
        lines = code.strip("\n").split("\n")
        for i, line in enumerate(lines):
            run = p.add_run(line if line else " ")
            set_run(run, cn="宋体", latin="Consolas", size=size)
            if i < len(lines) - 1:
                run.add_break()

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing = 1.0
    set_run(sp.add_run(""), size=6)
    return t


def figure(path, cap, width=15.5):
    doc.add_picture(str(path), width=Cm(width))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    caption(cap)


# ==================== 页眉信息（与模板一致） ====================
add_page_number(sec)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(6)
set_run(p.add_run("2026~2027学年 秋季学期 《操作系统原理》实践报告"),
        cn="宋体", size=14, bold=True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(2)
for text, bold in (("学号：", True), ("______________", False),
                   ("     姓名：", True), ("易雨杰", False)):
    set_run(p.add_run(text), cn="宋体", size=10.5, bold=bold)

separator()

# ==================== 名称 ====================
section_label("名称：", "模拟实现请求分页虚存页面置换算法（含 LFU、SCR 拓展）")
body("题目来源：费翔林主编《Linux 操作系统实验教程》第 6 章实验 2（第 171-180 页）。"
     "在教材给出的请求分页存储管理模拟框架基础上，完成 OPT、FIFO、LRU、Clock 四种基本页面置换算法，"
     "并拓展实现原书主函数未调用的 LFU（最少使用频率）与 SCR（简单时钟）算法，"
     "最终形成一个可在 Ubuntu 下用 make 编译、在 Windows 下用 gcc 编译运行的命令行模拟程序 vm。")

# ==================== 目标 ====================
section_label("目标：")
body("（1）理解请求分页虚存管理的基本原理，掌握页框、页面、缺页、置换、访问位、命中率与缺页率等概念，"
     "弄清一次访存从查页、命中、缺页调入到页面淘汰的完整过程。")
body("（2）掌握 OPT、FIFO、LRU、Clock 四种必做页面置换算法的规则、数据结构与实现方法，"
     "并掌握 LFU、SCR 两种拓展算法的实现与区别。")
body("（3）用 C 语言实现一个结构清晰、可扩展的模拟程序：支持命令行参数、自定义引用串与固定种子随机引用串、"
     "逐次访问明细、统计汇总表、CSV 导出、页框数扫描以及终端彩色输出。")
body("（4）通过独立 Python 模拟程序交叉核对六种算法的结果，验证边界输入与非法参数处理，"
     "并复现 FIFO 的 Belady 异常；同时练习 Makefile、Git 版本管理与项目推进计划等工程化方法。")

# ==================== 内容 ====================
section_label("内容：")
h2("1. 实验要求")
body("模拟请求分页虚拟存储管理中的页面置换过程。给定页面数、页框数、页面大小与页面引用串，"
     "按指定算法模拟每次页面访问：若所访问页已在主存则命中；否则产生缺页，有空闲块时直接装入，"
     "无空闲块时按算法选择一页换出再装入。程序需要输出每次访问的页号、事件、被淘汰页号与主存块状态，"
     "并统计缺页次数、置换次数、命中次数及缺页率、命中率。")

h2("2. 程序功能")
body("本程序在完成基本要求的基础上实现了以下功能：")
body("（1）六种置换算法：OPT、FIFO、LRU、Clock 为必做算法，LFU、SCR 为拓展算法，"
     "六者共用统一算法接口和同一套统计、输出逻辑。")
body("（2）引用串输入：默认使用操作系统教材中的经典引用串 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1；"
     "可用 -r 指定任意引用串，或用 -n 与 -d 按固定种子生成可复现的随机引用串。")
body("（3）输出形式：默认输出逐次访问明细，命中、装入空闲块、置换分别以绿、黄、红三色高亮当前块；"
     "加 -q 只输出汇总；加 -c 可导出 CSV；加 -w 可对页框数 1 到页面数进行扫描。")
body("（4）兼容与测试：Ubuntu 下 make 编译无警告；tests/verify.py 用独立 Python 模拟逐项核对算法结果、"
     "扫描结果、随机串、边界用例与非法参数。")

table_caption("表 1  程序主要命令行选项")
three_line_table(
    ["选项", "说明", "默认值"],
    [
        ["-b, --blocks N", "页框数，取值 1 到 64", "3"],
        ["-p, --pages N", "页面数，取值 1 到 64", "引用串最大页号加 1"],
        ["-s, --page-size N", "页面大小（字节）", "1024"],
        ["-r, --ref \"...\"", "自定义引用串，空格或逗号分隔", "内置经典样例串"],
        ["-n, --len N / -d, --seed N", "生成长度为 N 的随机引用串及随机种子", "不使用 / 1"],
        ["-a, --algo NAME", "opt、fifo、lru、lfu、scr、clock、all", "all"],
        ["-q, --quiet", "只输出汇总，不输出逐次明细", "输出明细"],
        ["-c, --csv PATH", "导出统计结果到 CSV 文件", "不导出"],
        ["-w, --sweep", "页框数从 1 扫描到页面数", "不扫描"],
        ["-m, --no-color / -h, --help", "关闭 ANSI 颜色 / 显示帮助", "跟随终端"],
    ],
    widths=[5.2, 7.8, 4.0],
)

separator()

# ==================== 方法和步骤 ====================
section_label("方法和步骤（论述方法与步骤后再给出关键的源代码）：")

h2("1. 总体设计")
body("程序按职责划分为四个源文件，头文件统一声明公共数据结构、常量和函数原型，各模块之间只通过该接口交互：")
body("（1）src/vm.h：定义 Block、Stats、Algo 结构体与常量 MAX_FRAMES、MAX_PAGES、MAX_REF_LEN、MAX_ALGOS，"
     "并声明块操作、统计、输出与算法实现函数。Block 在教材框架的页号、状态、装入时间、最近访问时间、"
     "时间字段基础上，增加 LFU 使用的 count 与 SCR/Clock 使用的 refBit，使六种算法可以共用同一块数组。")
body("（2）src/block.c：实现主存块初始化、按页号查找、查找空闲块、按装入时间取最早块（FIFO 与 SCR 共用），"
     "以及缺页率、命中率计算和终端输出。print_step 按事件类型把当前页所在块显示为绿（命中）、"
     "黄（缺页装入空闲块）或红（缺页置换），输出重定向到文件或加 -m 时不带颜色控制符。")
body("（3）src/algo.c：实现六种算法函数，定义算法注册表 g_algos，并提供不区分大小写的 algo_find 查找函数。"
     "新增算法只需实现一个同签名函数并加入注册表，主程序、CSV 导出、页框扫描与测试脚本无需改动。")
body("（4）src/main.c：解析命令行选项并严格校验参数；构造引用串；根据算法列表依次调用算法；"
     "输出汇总表、写出 CSV；实现 --sweep 页框数扫描；随机模式使用显式 32 位 LCG，保证 Windows 与 Ubuntu 下结果一致。")
body("所有算法使用统一入口 void (*run)(Block *, int, const int *, int, Stats *, int, int, FILE *)，"
     "由 Algo 结构体封装英文名、中文名与函数指针，主程序通过算法表即可统一调度六种算法。")

h2("2. 核心数据结构")
body("主存块结构体保存一个页框内的全部状态，不同算法只读写自己关心的字段；"
     "统计结构体记录一次运行的总访问、命中、缺页与置换次数。关键定义见表 2。")

h2("3. 模拟流程")
body("程序一次运行的步骤为：")
body("（1）初始化默认配置：页框数 3、页面大小 1024 字节、随机种子 1、算法 all、输出逐次明细。"
     "未给出 -r 或 -n 时载入经典引用串 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1。")
body("（2）解析命令行：整数参数用 strtol 完整校验，出现非数字、越界值、未知算法或未知选项时向 stderr 输出中文错误并返回 1。")
body("（3）校验引用串：页号必须非负且小于页面数；未用 -p 指定页面数时取最大页号加 1；页框数必须在 1 到 64 之间。")
body("（4）对每一次页面访问 t：先在块数组中查找 pageID。命中时 accesses 与 hits 加 1，并按算法需要更新 "
     "lastTime、refBit 或 count；缺页时 accesses 与 faults 加 1，若存在空闲块则直接装入（事件记为装入空闲块），"
     "否则按当前算法的规则选出牺牲块，replacements 加 1 后装入新页（事件记为置换）。")
body("（5）每次访问结束后调用 print_step 输出访问序号、页号、事件、淘汰页号与各块内容；一轮运行结束后输出汇总行，"
     "所有算法跑完后输出六算法汇总表。")
body("（6）如指定 -c 则写出包含 algo、faults、replacements、hits、accesses、fault_rate、hit_rate 的 CSV；"
     "在 --sweep 模式下则对页框数 frames 从 1 到页面数循环，对每种算法重新运行并输出 CSV 行。")
body("统计口径统一为：缺页次数等于装入空闲块次数与置换次数之和；缺页率等于缺页次数除以访问次数；"
     "命中率等于 1 减缺页率。")

h2("4. 六种算法的实现要点")
body("公共的装入函数把页号写入指定块，同时把装入时间、最近访问时间设为当前时刻，把 count 置为 1，refBit 置为 1。"
     "命中与缺页的分支结构在六个算法中保持一致，区别只在命中时更新哪些状态，以及缺页时如何选牺牲块。")

h3("（1）OPT（最佳置换算法）")
body("缺页且无空闲块时，对每个驻留页从当前位置向后扫描引用串，记录下一次被访问的距离；"
     "之后不再被访问的页距离记为 nRef - t。取距离最大的页淘汰；多个页距离相同时，"
     "由于比较使用严格大于且按下标从小到大遍历，保留块下标较小者，结果确定且可复现。")

h3("（2）FIFO（先进先出算法）")
body("命中时只更新 lastTime 与 refBit，不改变 loadTime，因此页面在主存中的先后次序不受访问影响。"
     "缺页置换时调用 block_oldest 选出 loadTime 最小的块；若有多个块装入时间相同（初始同时装入不会出现，"
     "但作为通用规则保留），取块下标较小者。")

h3("（3）LRU（最近最久未使用算法）")
body("每次命中都把该块的 lastTime 更新为当前时刻；缺页置换时从块中选出 lastTime 最小的块。"
     "由于所有块都处于忙状态，lastTime 最小即最长时间未被访问。")

h3("（4）LFU（最少使用频率算法，拓展）")
body("每个驻留页维护 count，命中时加 1；缺页置换时先比较 count，淘汰 count 最小者；"
     "count 相同时比较 lastTime，淘汰最近最久未使用者；两者仍相同则保留下标较小的候选块。"
     "页面换出后计数随之丢弃，重新装入时由 load_page 置为 1，而不是累计该页的历史访问总次数，"
     "这样避免过去频繁访问但已换出的页长期影响判断。")

h3("（5）SCR（简单时钟算法，拓展）")
body("SCR 可以看作给 FIFO 的每一页增加一个访问位。本实现用 loadTime 维护一个按装入次序排列的队列，"
     "而不真正移动数组元素：命中时更新该页的 lastTime 并把 refBit 置 1，排队位置仍由 loadTime 决定；"
     "缺页且无空闲块时反复检查队首页（loadTime 最小者），若其 refBit 为 1，则清 0 并把 loadTime 改为当前递增的 tick，"
     "使其排到队尾获得第二次机会，若为 0 则淘汰该页。明细模式下每清一个访问位就输出一条箭头日志，"
     "因此能直观看到第二次机会的过程。")

h3("（6）Clock（时钟置换算法）")
body("Clock 与 SCR 思想相同，但组织方式不同：主存块按数组下标构成环形队列，另设扫描指针 hand。"
     "命中时把对应块 refBit 置 1（同时更新 lastTime，但淘汰扫描只看 refBit）；缺页置换时从 hand 开始循环扫描，"
     "遇到 refBit 为 1 就清 0 并后移，遇到 0 就淘汰该块，装入新页后 hand 再后移一位。"
     "由于每轮扫描都会把访问位清 0，最坏情况下扫描两圈必能找到牺牲块，不会死循环。")

h2("5. 关键源代码")
body("上述数据结构与六种算法的核心代码统一汇总在表 2 中，所有代码均摘自最终提交版本，只在排版上做了少量缩进调整。")
table_caption("表 2  关键源代码汇总")
code_table([
    (
        "公共数据结构与算法接口（src/vm.h）",
        """
typedef struct {
    int pageID;          /* 驻留页号，空闲块为 -1 */
    int state;           /* BLOCK_IDLE / BLOCK_BUSY */
    long long loadTime;  /* 装入时刻：FIFO 与 SCR 使用 */
    long long lastTime;  /* 最近访问时刻：LRU 使用，兼作 LFU 平局依据 */
    long long time;      /* 教材框架中的时间字段，保留用于对照 */
    int count;           /* 驻留期间访问次数：LFU 使用 */
    int refBit;          /* 访问位：SCR 与 Clock 使用 */
} Block;

typedef struct {
    unsigned long accesses;      /* 总访问次数 */
    unsigned long hits;          /* 命中次数 */
    unsigned long faults;        /* 缺页次数（装入 + 置换） */
    unsigned long replacements;  /* 置换次数 */
} Stats;

typedef struct {
    const char *name;    /* 英文短名，如 opt */
    const char *cname;   /* 中文名，用于终端标题 */
    void (*run)(Block *, int, const int *, int, Stats *, int, int, FILE *);
} Algo;
""",
    ),
    (
        "页面装入函数 load_page（src/algo.c）",
        """
static void load_page(Block *b, int idx, int page, long long tick)
{
    b[idx].pageID = page;       b[idx].state = BLOCK_BUSY;
    b[idx].loadTime = tick;     b[idx].lastTime = tick;
    b[idx].time = tick;
    b[idx].count = 1;           /* LFU：换入页重新计数 */
    b[idx].refBit = 1;          /* SCR / Clock：装入后访问位置 1 */
}
""",
    ),
    (
        "OPT 淘汰页选择（src/algo.c）",
        """
int v = 0, maxDist = -1;
for (i = 0; i < n; i++) {
    int dist = nRef - t;              /* 之后不再出现 */
    for (k = t + 1; k < nRef; k++) {
        if (ref[k] == b[i].pageID) { dist = k - t; break; }
    }
    if (dist > maxDist) { maxDist = dist; v = i; }
}
""",
    ),
    (
        "FIFO 与 LRU 淘汰页选择（src/block.c、src/algo.c）",
        """
/* FIFO：block_oldest 返回 loadTime 最小的块 */
int idx = -1;
for (i = 0; i < n; i++) {
    if (b[i].state != BLOCK_BUSY) continue;
    if (idx < 0 || b[i].loadTime < b[idx].loadTime) idx = i;
}

/* LRU：hi 初始为 0，取 lastTime 最小的块 */
for (i = 1; i < n; i++)
    if (b[i].lastTime < b[hi].lastTime)
        hi = i;
""",
    ),
    (
        "LFU 淘汰页选择（src/algo.c）",
        """
/* count 最小者；平局取 lastTime 最小者；再平局保留较小下标 */
hi = 0;
for (i = 1; i < n; i++) {
    if (b[i].count < b[hi].count ||
        (b[i].count == b[hi].count &&
         b[i].lastTime < b[hi].lastTime))
        hi = i;
}
""",
    ),
    (
        "SCR 第二次机会扫描（src/algo.c）",
        """
for (;;) {
    frontier = block_oldest(b, n);          /* 当前队首页 */
    if (b[frontier].refBit == 1) {
        b[frontier].refBit = 0;
        b[frontier].loadTime = ++tick;      /* 移到队尾 */
        if (verbose)
            fprintf(out, "        -> 页面 %d 访问位为 1，清 0 并给第二次机会\\n",
                    b[frontier].pageID);
    } else {
        break;
    }
}
hi = frontier;
victim = b[hi].pageID;
st->replacements++;
load_page(b, hi, page, ++tick);
""",
    ),
    (
        "Clock 环形扫描（src/algo.c）",
        """
while (b[hand].refBit == 1) {
    b[hand].refBit = 0;
    if (verbose)
        fprintf(out, "        -> 指针扫描到页面 %d，访问位清 0，指针后移\\n",
                b[hand].pageID);
    hand = (hand + 1) % n;
}
hi = hand;
hand = (hand + 1) % n;
victim = b[hi].pageID;
st->replacements++;
load_page(b, hi, page, ++tick);
""",
    ),
])

h2("6. 测试与调试")
body("（1）独立交叉验证：tests/verify.py 用 Python 重新实现六种算法（slots 列表加字典保存页号、装入时间、"
     "最近访问时间、计数与访问位），调用 vm 导出 CSV 后逐算法比对。覆盖内容有：经典样例手算值（3 页框下 OPT 9 次、"
     "FIFO 15 次、LRU 12 次缺页）、固定样例 3 页框与 1 到 8 页框扫描、四组固定种子随机串（含长度为 15、30、40、60 的情况）"
     "及其扫描、边界用例（frames=1、frames=pages、frames>pages、单页重复串）以及 8 组非法参数。")
body("（2）跨平台问题：在 Windows 下用 MinGW gcc 8.1 编译运行，Ubuntu 虚拟机中 gcc 15.2 与 make 4.4 编译运行。"
     "初期随机串用 unsigned long 存储随机状态，在 64 位 Linux 与 32 位状态的 MinGW 下字长不同，导致同一 seed 生成不同序列；"
     "改为显式 uint32_t 的线性同余算法并同步修改 Python 核对脚本后，两平台结果一致。")
body("（3）Ubuntu 编译问题：使用 -std=c99 时 glibc 隐藏 fileno、isatty 等 POSIX 声明，首次编译报 "
     "implicit declaration of function 'fileno'。在 main.c 顶部对非 Windows 平台定义 _POSIX_C_SOURCE 200809L，"
     "并在 Windows 下用宏映射到 _isatty、_fileno 后，两个平台编译均无警告。")
body("（4）运行方式：Ubuntu 虚拟机中通过 GitHub 仓库 clone 项目到 ~/操作系统/三级项目，用 VS Code 打开文件夹，"
     "在集成终端执行 ./vm 即可看到彩色结果；Makefile 统一管理 build/*.o 与 vm 的生成与清理。")

separator()

# ==================== 结果与分析 ====================
section_label("结果与分析：")

h2("1. 默认样例运行结果")
body("默认参数为 3 页框、8 个页面、页面大小 1024 字节，引用串长度为 20："
     "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1。程序输出六种算法的统计结果如表 3 所示。")

table_caption("表 3  默认样例（3 页框）六种算法统计结果")
three_line_table(
    ["算法", "缺页次数", "置换次数", "命中次数", "缺页率", "命中率"],
    [
        ["OPT", "9", "6", "11", "45.00%", "55.00%"],
        ["FIFO", "15", "12", "5", "75.00%", "25.00%"],
        ["LRU", "12", "9", "8", "60.00%", "40.00%"],
        ["LFU", "11", "8", "9", "55.00%", "45.00%"],
        ["SCR", "14", "11", "6", "70.00%", "30.00%"],
        ["Clock", "14", "11", "6", "70.00%", "30.00%"],
    ],
    widths=[2.4, 2.9, 2.9, 2.9, 2.9, 2.9],
)

body("图 1 为 Ubuntu 虚拟机中在 VS Code 集成终端运行 ./vm -a scr 的截图（左侧为项目源码，下方为彩色逐次访问明细与汇总行），"
     "最后一行显示访问 20 次、缺页 14 次（缺页率 70.00%）、置换 11 次、命中 6 次（命中率 30.00%），与表 3 一致。")
figure(SCREEN / "ubuntu_vscode_scr.png", "图 1  Ubuntu 下在 VS Code 中运行 SCR 算法的逐次访问明细", 14.2)

body("图 2 为同一环境中运行 ./vm -q 的截图，可以看到六种算法的汇总行和汇总表，"
     "LFU 与 SCR 两个拓展算法的结果同样列在表中。")
figure(SCREEN / "ubuntu_vscode_summary.png", "图 2  Ubuntu 下在 VS Code 中运行 ./vm -q 得到的六算法汇总表", 14.2)

body("为便于对比，图 3 将表 3 的缺页次数与缺页率绘制为柱状图。OPT 的缺页次数最少，FIFO 最多；"
     "LRU 与 LFU 介于二者之间，LRU 为 12 次，LFU 为 11 次；SCR 与 Clock 均为 14 次。")
figure(DOCS / "fig_compare.png", "图 3  默认样例 3 页框下六种算法缺页次数对比", 15.5)

h2("2. 结果正确性核对")
body("对必做算法，经典样例在 3 页框下的教材手算值为 OPT 9 次缺页、FIFO 15 次缺页、LRU 12 次缺页，程序输出与之一致；"
     "同时 OPT 的缺页次数是六种算法中最少的，符合其“需要预知未来的理论最优算法”的性质；"
     "FIFO 只按装入先后淘汰，完全忽略访问的局部性，在该串上缺页率最高（75%）。")
body("对拓展算法，LFU 在同一引用串上缺页 11 次、缺页率 55%，优于 LRU：该串前段 2、3、0 等页反复出现，"
     "访问计数容易把它们保留在主存中。但 LFU 并不总是优于 LRU，若早期高频页在后期不再使用，"
     "其计数仍很高，会挤占新页；实现中把计数限定在驻留期间并将平局交给 LRU 处理，缓解了这一问题。"
     "SCR 与 Clock 在该串上缺页均为 14 次：两种算法都用访问位记录近期被访问过的页，"
     "本质都是对 LRU 的近似，而页面数为 8 却只有 3 个页框且引用串较长，第二次机会带来的改善有限，"
     "因此缺页率高于能精确记录最近访问次序的 LRU。")
body("程序在 Ubuntu（gcc 15.2）与 Windows（MinGW gcc 8.1）两端均运行 tests/verify.py 并输出“全部通过”，"
     "说明六种算法在固定样例、随机串、页框扫描和边界情况下都与独立 Python 模拟一致；"
     "8 组非法参数均以非 0 退出码结束并打印中文错误提示。")

h2("3. 页框数与 Belady 异常分析")
body("图 4 是固定样例在页框数 1 到 8 变化时六种算法缺页率的变化曲线（数据见 docs/sweep.csv）。"
     "页框数为 1 时所有算法缺页率均为 100%；该串共涉及 8 个页面（页号 0 到 7），实际出现 6 个不同页号"
     "（0、1、2、3、4、7）；页框数增至 6 以后，这 6 个页可以同时驻留，缺页次数稳定为 6 次且置换次数为 0。"
     "随着页框数增加，大部分算法的缺页率下降，但并非严格单调：在本样例的扫描中，"
     "FIFO 从 3 页框的 9 次缺页上升为 4 页框的 10 次，已表现出反常；LRU 在 2 页框时为 17 次缺页，"
     "比 2 页框下的 FIFO（15 次）还多，说明算法之间的优劣依赖具体引用串的局部性结构。")
figure(DOCS / "fig_sweep.png", "图 4  固定样例在不同页框数下的缺页率变化", 15.5)

body("图 5 使用更短的经典引用串 1 2 3 4 1 2 5 1 2 3 4 5（6 个页面）单独复现 FIFO 的 Belady 异常："
     "3 页框时缺页 9 次，4 页框时反而缺页 10 次，5 页框和 6 页框时降为 5 次。数据来自 docs/belady_fifo.csv，"
     "对应命令为 ./vm -r \"1 2 3 4 1 2 5 1 2 3 4 5\" -p 6 -a fifo -w -m。这与理论结论一致："
     "FIFO 不满足栈式算法性质，增加页框可能换出将要被访问的页，从而产生更多缺页；"
     "OPT 是理论最优算法，页框数增加时缺页次数不会上升；LRU 满足栈式算法的包含性质，也不会出现这种现象。")
figure(DOCS / "fig_belady.png", "图 5  FIFO 的 Belady 异常：3 页框缺页 9 次，4 页框缺页 10 次", 14.5)

h2("4. SCR 与 Clock 的对比分析")
body("从表 3 看，SCR 与 Clock 在默认样例上的缺页次数、置换次数、命中次数完全相同（均为缺页 14 次、置换 11 次、"
     "命中 6 次），在页框扫描中也给出相同数据。这不是实现重复，而是因为两者遵循相同的规则：访问位置 1，"
     "缺页时循环检查访问位，为 1 则清 0 跳过，为 0 则淘汰。SCR 用 loadTime 维护一个按装入次序排列的队列，"
     "被清 0 的页移到队尾；Clock 将页框排成环并维护扫描指针 hand。按本实现的输出统计，"
     "默认样例中两者共清 0 16 次，被清 0 的页面顺序也完全一致（7、0、1、0、2、0、3、3、4、2、2、0、3、1、2、0）。"
     "可见在页框数固定时两者行为等价，差别主要在数据结构与日志表述：SCR 用队列和装入时间维护次序，"
     "日志说明某页被清 0 并给第二次机会；Clock 用环形数组与指针，日志说明指针扫描到某页并后移。"
     "把两者都实现出来，有助于看清简单时钟算法与经典 Clock 算法的等价关系，"
     "而不是把教材中两个名字当成互不相关的算法。")

separator()

# ==================== 感想 ====================
section_label("感想：")
body("这次三级项目从选题、写代码、调试验证到写报告，完整走了一遍一个小型工程的生命周期。"
     "最直接的收获是对“请求分页、缺页中断、页面置换”这些课本名词有了具体的代码印象："
     "以前做题时只是按表格一步步画，真正写程序时才意识到，算法之间的差别其实就落在命中时改哪个字段、"
     "缺页时比较哪个字段。比如 FIFO 命中时不能更新装入时间，LRU 命中时必须更新最近访问时间，"
     "LFU 命中时还要累加计数；一个字段忘记更新，整个算法的结果就会改变。")

body("最有收获的是拓展实现 LFU 与 SCR 的过程。LFU 看起来只是给每页加一个计数器，真正动手时才发现细节很多："
     "计数要不要随页面换出清零？如果不清零，一个早期被频繁访问、后来早已换出的页面重新装入时会带着很大的计数，"
     "容易长期霸占主存；最终我选择只在驻留期间计数、重新装入从 1 开始，并在次数相同时用最近访问时间打破平局，"
     "仍相同时取块下标小者，把规则写死在注释、README 和报告里，保证每次运行结果一致。"
     "测试时验证 LFU 在固定样例上缺页 11 次，优于 LRU 的 12 次，但也明白这种优势依赖引用串，"
     "不能简单说 LFU 一定比 LRU 好，这也是我后来补充“高频历史页会拖累新页”这一分析的原因。")

body("SCR 是原书主函数没有调用的拓展算法，最初我不清楚它和 Clock 到底差在哪里。"
     "按照先队首页检查、访问位为 1 就清 0 并移到队尾、为 0 就淘汰的规则写出循环后，"
     "再用 VS Code 看逐行日志，看到某个页被打上“清 0 并给第二次机会”的提示、过几轮又被换出，"
     "才真正理解访问位是如何近似“最近是否被访问”的。把它们跑在同一组数据上，"
     "两者缺页次数相同，清 0 日志的页面顺序也一致，但日志措辞与内部结构不同，"
     "这个发现比单纯背规则更有意思，也让我意识到实现时可以抓住算法的等价本质，而不是死记两个名字。")

body("工程习惯上的收获同样明显。六种算法共用一个函数签名和一张算法表，"
     "让新增算法、导出 CSV、扫描页框数都不必复制输出和统计代码；"
     "用独立 Python 模拟脚本核对 C 程序的结果，比只用眼睛看输出可靠得多，"
     "固定种子随机串能发现两平台随机数生成不一致的问题，边界用例能逼着人处理页框为 1、"
     "页框数大于页面数和非法输入等容易忽略的情况。还有 Ubuntu 下 fileno 隐式声明的问题让我记住了："
     "C 标准与 POSIX 扩展的边界、以及 #define _POSIX_C_SOURCE 的作用。")
body("当然，本项目也有不足：OPT 需要预知未来引用串，只是理论上的参照；LFU 的计数没有随时间衰减；"
     "SCR 与 Clock 在样例上的效果接近，还可以继续做增强型 Clock、二次机会计数等改进；"
     "真实的操作系统还要处理页表、缺页中断、磁盘换入换出和并发，模型远比赛题复杂。"
     "但这些不足并不妨碍它作为一块踏板，让我对操作系统的存储管理和工程化实践更有底气。")

separator()

# ==================== 参考文献 ====================
section_label("参考文献：")
refs = [
    "费翔林. Linux 操作系统实验教程[M]. 北京: 高等教育出版社, 2009: 171-180.",
    "Silberschatz A, Galvin P B, Gagne G. Operating System Concepts[M]. 10th ed. Hoboken: Wiley, 2018.",
    "Tanenbaum A S, Bos H. Modern Operating Systems[M]. 4th ed. Boston: Pearson, 2015.",
    "The Open Group. The Open Group Base Specifications Issue 7, 2018 edition (POSIX.1-2017)[EB/OL]. https://pubs.opengroup.org/onlinepubs/9699919799/.",
    "Linux man-pages project. isatty(3), fileno(3)[EB/OL]. https://man7.org/linux/man-pages/.",
]
for i, ref in enumerate(refs, start=1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(21)
    pf.first_line_indent = Pt(-21)
    set_run(p.add_run("%d、" % i), cn="宋体", size=10.5, bold=True)
    set_run(p.add_run(ref), cn="宋体", size=10.5)

out = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS / "实践报告.docx"
doc.save(str(out))
print("已生成:", out)