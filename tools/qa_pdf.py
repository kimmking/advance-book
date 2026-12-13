#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF 版面体检：越界、图被切、章节起页、孤行标题、目录页码一致性。

用法：python3 tools/qa_pdf.py [--shots 页码,页码]    # --shots 把指定页渲染成 PNG 便于目检
产物：output/pdf/qa-report.md
"""

import glob
import json
import os
import re
import sys

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(ROOT, "output", "pdf", ".body")
MAP_DIR = os.path.join(ROOT, "output", "pdf")   # 目录页码映射在 pdf/ 下，不在 .body/

# A4 + 20mm/16mm/22mm 边距，换算成 pt（1mm = 2.8346pt）
M_LEFT = M_RIGHT = 16 * 2.8346
M_TOP = 20 * 2.8346
M_BOT = 22 * 2.8346
TOL = 4.0          # 容差
HEADER_ZONE = M_TOP - 12   # 页眉在上边距内
FOOTER_ZONE = 841.92 - M_BOT + 10


def page_content_bbox(page):
    """正文（排除页眉页脚）的外接框。"""
    xs0, ys0, xs1, ys1 = [], [], [], []
    for b in page.get_text("blocks"):
        x0, y0, x1, y1 = b[:4]
        if y1 < HEADER_ZONE or y0 > FOOTER_ZONE:
            continue
        xs0.append(x0); ys0.append(y0); xs1.append(x1); ys1.append(y1)
    return (min(xs0), min(ys0), max(xs1), max(ys1)) if xs0 else None


def main():
    shots = []
    if "--shots" in sys.argv:
        shots = [int(x) for x in sys.argv[sys.argv.index("--shots") + 1].split(",")]

    lines = ["# PDF 版面体检\n"]
    for pdf in sorted(glob.glob(os.path.join(PDF_DIR, "*.pdf"))):
        base = os.path.basename(pdf)
        doc = pymupdf.open(pdf)
        m = re.match(r"(v\d)", base)
        vid = m.group(1) if m else "all"
        mp_path = os.path.join(MAP_DIR, ".tocmap-%s.json" % vid)
        pagemap = json.load(open(mp_path, encoding="utf-8")) if os.path.exists(mp_path) else {}

        issues = []
        content_width = 595.28 - M_LEFT - M_RIGHT
        for i, page in enumerate(doc, 1):
            bb = page_content_bbox(page)
            if bb is None:
                issues.append((i, "空白页")) 
                continue
            x0, y0, x1, y1 = bb
            if x0 < M_LEFT - TOL or x1 > 595.28 - M_RIGHT + TOL:
                issues.append((i, "横向越界 x0=%.1f x1=%.1f" % (x0, x1)))
            if y1 > 841.92 - M_BOT + TOL + 6:
                issues.append((i, "压到底边 y1=%.1f" % y1))
            # 图（矢量绘制）是否贴页顶/页底，判断有无被切断
            drawings = [d for d in page.get_drawings()
                        if not (d["rect"].width * d["rect"].height > 0.6 * 595.28 * 841.92
                                and min(d["fill"] or (0, 0, 0)) > 0.9)]
            if drawings:
                dy0 = min(d["rect"].y0 for d in drawings)
                dy1 = max(d["rect"].y1 for d in drawings)
                big = [d for d in drawings if d["rect"].height > 3 and d["rect"].width > 3]
                if big:
                    by0 = min(d["rect"].y0 for d in big)
                    by1 = max(d["rect"].y1 for d in big)
                    if by0 < M_TOP - 6 and by0 > 40:
                        issues.append((i, "图形触及版心顶部（疑似跨页被切）y0=%.1f" % by0))
                    if by1 > 841.92 - M_BOT - 4:
                        issues.append((i, "图形触及版心底边（疑似跨页被切）y1=%.1f" % by1))
            # 页首若直接是正文续行而非标题，检查上一页是否以标题结尾（孤行标题）
            span_first = [b for b in page.get_text("dict")["blocks"] if b["type"] == 0]
            if span_first:
                first = span_first[0]
                # 上一页最后一行的字号若明显大于正文（≥15pt），视为标题孤行
                if i > 1:
                    prev = doc[i - 2]
                    plines = [l for b in prev.get_text("dict")["blocks"] if b["type"] == 0
                              for l in b["lines"]]
                    if plines:
                        last = plines[-1]
                        size = max(s["size"] for s in last["spans"])
                        if size >= 15 and last["bbox"][3] > 700:
                            issues.append((i - 1, "标题孤行在页尾（%.1fpt）" % size))
        # 章节起页：目录声明的页码处，页首第一块应是该章标题
        for anchor, pno in pagemap.items():
            label = anchor.split("#")[-1] if "#" in anchor else anchor
            if pno > doc.page_count:
                issues.append((pno, "目录页码超出总页数：%s" % label))
                continue
            pg = doc[pno - 1]
            blocks = [b for b in pg.get_text("blocks") if b[1] < HEADER_ZONE or True]
            head = pg.get_text("text", clip=pymupdf.Rect(0, 0, 595, 170))
            if "第 " not in head and "导言" not in head and "附录" not in head:
                issues.append((pno, "目录指向的页首不是章标题：%s" % label))

        lines.append("## %s（%d 页）\n" % (base, doc.page_count))
        if issues:
            for pno, msg in issues:
                lines.append("- 第 %d 页：%s" % (pno, msg))
        else:
            lines.append("- 未发现越界、图被切、标题孤行；章节起页与目录一致。")
        lines.append("")
        doc.close()

    report = os.path.join(PDF_DIR, "qa-report.md")
    open(report, "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))

    for pno in shots:
        for pdf in sorted(glob.glob(os.path.join(PDF_DIR, "v1*.pdf"))):
            doc = pymupdf.open(pdf)
            page = doc[pno - 1]
            out = "/tmp/qa/shot-%d.png" % pno
            page.get_pixmap(dpi=110).save(out)
            print("渲染", out)
            doc.close()


if __name__ == "__main__":
    main()
