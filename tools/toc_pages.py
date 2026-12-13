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


def first_content_page(pages, keys, start=1):
    """跳过目录页：一页里出现 3 个以上章标题，就认定它是目录，不是正文。"""
    npages = [norm(t) for t in pages]
    for p in range(start, len(pages) + 1):
        hits = sum(1 for k in keys if k and k in npages[p - 1])
        if hits < 3:
            return p
    return start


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
    # 封面单独成页、正文第 1 页是总目录（可能两页）→ 用「一页里 3 个以上章标题即目录」跳过
    keys = [norm(re.split(r"[：:]", idx[v][n]["title"])[0])[:14]
            for v in CR.VOLS for n in sorted(idx[v])]
    cursor = first_content_page(pages, keys)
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
        keys = [norm(re.split(r"[：:]", idx[vid][n]["title"])[0])[:14] for n in sorted(idx[vid])]
        mapping, cursor = {}, first_content_page(pages, keys)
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
