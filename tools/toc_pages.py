#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第一遍导出后，从 PDF 里反查每章起始页，写成目录页码映射；
配合 build.py 重出一遍，印刷版目录即可带真实页码。

用法：python3 tools/toc_pages.py     # 读 output/pdf/.body/*.pdf，写 output/pdf/.tocmap-<册>.json
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_refs as CR

PDF_DIR = os.path.join(CR.ROOT, "output", "pdf", ".body")   # 正文（无封面）
MAP_DIR = os.path.join(CR.ROOT, "output", "pdf")             # 映射写给 build.py 读，仍放 pdf/ 下
VOL_FILE = {"v1": "v1-行业定位", "v2": "v2-工程难题", "v3": "v3-团队困境",
            "v4": "v4-设计悖论", "v5": "v5-其他讨论"}


def page_texts(pdf):
    n = int(re.search(r"Pages:\s+(\d+)",
                      subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    out = []
    for i in range(1, n + 1):
        r = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"],
                           capture_output=True, text=True)
        out.append(r.stdout)
    return out


def norm(s):
    return re.sub(r"[\s\"“”「」'’·•]+", "", s)


def combined():
    """合订本：全书连续页码，键为 vN#锚点。"""
    pdf = os.path.join(PDF_DIR, "全书合订本.pdf")
    if not os.path.exists(pdf):
        return
    idx = CR.load_chapters()
    pages = page_texts(pdf)
    npages = {i + 1: norm(t) for i, t in enumerate(pages)}
    # 合订本第 1 页是封面，第 2 页起是总目录（可能两页）；正文从第一张"册扉页"开始
    cursor = 3
    for p in range(3, len(pages) + 1):
        txt = pages[p - 1]
        if len(norm(txt)) < 300 and ("第一册" in txt or "行业定位" in txt):
            cursor = p
            break
    mapping, miss = {}, []
    for vid in CR.VOLS:
        for num in sorted(idx[vid]):
            ch = idx[vid][num]
            key = norm(re.split(r"[：:]", ch["title"])[0])[:14]
            found = None
            for p in range(cursor, len(pages) + 1):
                if key and key in npages[p]:
                    found = p
                    break
            if found:
                mapping["%s#%s" % (vid, slug(ch["title"]))] = found
                cursor = found
            else:
                miss.append((vid, num))
    out = os.path.join(MAP_DIR, ".tocmap-all.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(mapping, fh, ensure_ascii=False, indent=1)
    print("全书合订本：%d 章定位成功%s" % (len(mapping), "" if not miss else "，缺 %s" % miss))


def main():
    idx = CR.load_chapters()
    combined()
    for vid, base in VOL_FILE.items():
        pdf = os.path.join(PDF_DIR, base + ".pdf")
        if not os.path.exists(pdf):
            print("跳过（无 PDF）：", base)
            continue
        pages = page_texts(pdf)
        npages = {i + 1: norm(t) for i, t in enumerate(pages)}
        mapping, cursor = {}, 3  # 第 1 页封面、第 2 页目录，正文从第 3 页起
        miss = []
        for num in sorted(idx[vid]):
            ch = idx[vid][num]
            title = ch["title"]
            head = re.split(r"[：:]", title)[0]
            key = norm(head)[:14]
            found = None
            for p in range(cursor, len(pages) + 1):
                if key and key in npages[p]:
                    found = p
                    break
            if found:
                mapping[slug(title)] = found
                cursor = found
            else:
                miss.append((num, title))
        out = os.path.join(MAP_DIR, ".tocmap-%s.json" % vid)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(mapping, fh, ensure_ascii=False, indent=1)
        print("%s：%d 章定位成功%s → %s" % (
            base, len(mapping), "" if not miss else "，缺 %s" % miss, os.path.basename(out)))


def slug(text):
    """复刻 build.py 的 slug()：去标签、非文字字符转 -、小写。"""
    base = re.sub(r"<[^>]+>", "", text)
    base = re.sub(r"[^\w\u4e00-\u9fa5]+", "-", base).strip("-").lower() or "sec"
    return base


if __name__ == "__main__":
    main()
