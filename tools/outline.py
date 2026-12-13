#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把章级大纲写进 PDF 书签（大纲 / outline）。

数据来自 build.py 写的 output/pdf/.outline-<base>.json（正文页码），
这里负责把「正文页码」换算成「物理页」：封面页是单独打印后合到最前面的，
不计入页脚编号，所以合并过的 PDF 要整体 +1。

用法：python3 tools/outline.py        # 处理 output/pdf/*.pdf，幂等
"""

import json
import os

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(ROOT, "output", "pdf")
MARK = "cover-merged-1"
BASES = ["v1-行业定位", "v2-工程难题", "v3-团队困境", "v4-设计悖论",
         "v5-其他讨论", "全书合订本"]


def build_toc(items, off, total):
    toc = []
    for level, title, page in items:
        p = max(1, min(total, page + off))
        toc.append([level, title, p])
    return toc


def main():
    for base in BASES:
        pdf = os.path.join(PDF_DIR, base + ".pdf")
        data = os.path.join(PDF_DIR, ".outline-%s.json" % base)
        if not (os.path.exists(pdf) and os.path.exists(data)):
            print("跳过（缺文件）：", base)
            continue
        with open(data, encoding="utf-8") as fh:
            items = json.load(fh)
        doc = pymupdf.open(pdf)
        off = 1 if doc.metadata.get("keywords") == MARK else 0
        toc = build_toc(items, off, doc.page_count)
        doc.set_toc(toc)
        tmp = pdf + ".tmp"
        doc.save(tmp, garbage=3, deflate=True)
        doc.close()
        os.replace(tmp, pdf)
        print("已写书签 %-12s %2d 条（偏移 +%d）" % (base, len(toc), off))


if __name__ == "__main__":
    main()
