#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把封面页合成到正文 PDF 的首页，产出最终印刷稿。

分层原因：
  output/pdf/.body/<base>.pdf    Chrome 打印的正文，页脚页码 1..N 从正文第一页起算
  output/pdf/.covers/<vid>.pdf   1240×1754 px 的封面单页（矢量）
  output/pdf/<base>.pdf          最终稿 = 封面（不编号）+ 正文

目录页码由 toc_pages.py 从 .body/ 反查，与页脚编号一致；封面页不计入编号，
读者按页脚找页即可对上目录。

用法：python3 tools/merge_cover.py [--force]
"""

import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import AUTHOR, VERSION   # 作者 / 版本只在 build.py 定义一次

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_DIR = os.path.join(ROOT, "output", "pdf")
BODY_DIR = os.path.join(PDF_DIR, ".body")
COVER_DIR = os.path.join(PDF_DIR, ".covers")

# 最终稿文件名 → 封面 vid
MAP = [
    ("v1-行业定位", "v1"),
    ("v2-工程难题", "v2"),
    ("v3-团队困境", "v3"),
    ("v4-设计悖论", "v4"),
    ("v5-成长迷思", "v5"),
    ("全书合订本", "all"),
]

A4 = pymupdf.paper_rect("a4")
MARK = "cover-merged-1"


def main():
    force = "--force" in sys.argv
    ok = 0
    for base, vid in MAP:
        body = os.path.join(BODY_DIR, base + ".pdf")
        cover = os.path.join(COVER_DIR, vid + ".pdf")
        final = os.path.join(PDF_DIR, base + ".pdf")
        if not (os.path.exists(body) and os.path.exists(cover)):
            print("跳过（缺文件）：", base)
            continue
        if os.path.exists(final) and not force:
            if pymupdf.open(final).metadata.get("keywords") == MARK:
                print("已合成，跳过：", base)
                continue

        out = pymupdf.open()
        page = out.new_page(width=A4.width, height=A4.height)
        with pymupdf.open(cover) as cd:
            page.show_pdf_page(page.rect, cd, 0)  # 封面 1240×1754 等比缩到 A4
        with pymupdf.open(body) as bd:
            out.insert_pdf(bd)
        out.set_metadata({"title": base, "author": AUTHOR,
                          "subject": "程序员的进阶书 · 五册本 · %s" % VERSION,
                          "keywords": MARK, "creator": "tools/merge_cover.py"})
        tmp = final + ".tmp"
        out.save(tmp, garbage=3, deflate=True)
        out.close()
        os.replace(tmp, final)
        n = pymupdf.open(final).page_count
        print("已合成 %-14s 共 %d 页（封面 1 + 正文 %d）" % (base, n, n - 1))
        ok += 1
    print("完成，合成 %d 份" % ok)


if __name__ == "__main__":
    main()
