#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全书结构体检：章号一致性、固定骨架、小节编号连续性、图表计数、
跨册重复句、引用指向。输出一份可逐条核对的清单。

用法：python3 tools/audit_book.py
"""

import glob
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_refs as CR

ROOT = CR.ROOT
MANUSCRIPT = CR.MANUSCRIPT

SKELETON = ["本章要点", "思考与练习"]


def norm(s):
    return re.sub(r"\s+", "", s)


def main():
    idx = CR.load_chapters()
    issues = defaultdict(list)
    stats = []
    sent_owner = defaultdict(set)

    for v in CR.VOLS:
        for num, ch in idx[v].items():
            path = os.path.relpath(ch["file"], ROOT)
            text = ch["text"]
            name = os.path.basename(ch["file"])
            m = re.match(r"(\d+)-", name)
            # 1 章号一致性
            if m and num is not None and int(m.group(1)) != num:
                issues["章号与文件名不一致"].append("%s：文件名 %s，标题写第 %s 章" % (path, m.group(1), num))
            # 2 骨架
            missing = [s for s in SKELETON if ("## " + s) not in text]
            if missing and num != 0:
                issues["缺固定骨架"].append("%s：缺 %s" % (path, "、".join(missing)))
            # 3 小节编号
            secs = re.findall(r"^##\s+(\d+)\.(\d+)\s", text, re.M)
            if secs:
                expect_ch = {int(a) for a, _ in secs}
                nums = [int(b) for _, b in secs]
                if len(expect_ch) > 1:
                    issues["小节前缀混用"].append("%s：小节前缀 %s" % (path, sorted(expect_ch)))
                if nums != list(range(1, len(nums) + 1)):
                    issues["小节编号不连续"].append("%s：%s" % (path, nums))
                if num is not None and expect_ch != {num} and num != 0:
                    issues["小节前缀与章号不符"].append("%s：章 %s，小节用 %s" % (path, num, sorted(expect_ch)))
            # 4 图表
            svg = text.count("<svg")
            tbl = len(re.findall(r"^\|.+\|\s*$", text, re.M))
            stats.append((v, num, ch["title"].split("　")[-1], len(norm(text)), svg, tbl))
            if num != 0 and "附录" not in ch["title"] and svg == 0:
                issues["无图章"].append("%s" % path)
            # 5 句子指纹，用于查跨册重复
            plain = CR.plain(text)
            for s in re.split(r"[。！？；]", plain):
                s = norm(s)
                if 18 <= len(s) <= 120:
                    sent_owner[s].add(v)

    # 6 跨册重复句（同一句话出现在两册以上）
    dup = [s for s, vs in sent_owner.items() if len(vs) > 1]
    for s in dup[:40]:
        issues["跨册重复句"].append("%s → %s" % (s[:60], sorted(sent_owner[s])))

    # 7 引用
    refs = CR.find_refs(idx)
    for r in refs:
        tgt = idx.get(r["target_vol"], {}).get(r["target_ch"])
        if tgt is None:
            issues["引用越界"].append("%s:%d「%s」" % (r["file"], r["line"], r["ref"]))
        elif r["explicit_vol"] and r["target_vol"] == r["vol"]:
            issues["本册自引用加册名"].append("%s:%d「%s」" % (r["file"], r["line"], r["ref"]))
        elif r["explicit_vol"] and CR.overlap(r["sent"], CR.plain(tgt["text"])) < 0.30:
            issues["跨册引用语义重合低"].append("%s:%d「%s」→ 第 %s 章" % (r["file"], r["line"], r["ref"], r["target_ch"]))
    # 8 册名写法不统一（阿拉伯数字）
    for v in CR.VOLS:
        for num, ch in idx[v].items():
            for m in re.finditer(r"第\s*\d\s*册", ch["text"]):
                issues["册名用阿拉伯数字"].append("%s：%s" % (os.path.relpath(ch["file"], ROOT), m.group(0)))

    print("# 全书结构体检\n")
    print("## 逐章统计（字数＝去空白字符数）\n")
    print("| 册 | 章 | 标题 | 字数 | 图 | 表 |")
    print("|---|---|---|---|---|---|")
    for v, num, title, n, svg, tbl in stats:
        print("| %s | %s | %s | %s | %d | %d |" % (v, num, title, format(n, ","), svg, tbl))
    total = sum(s[3] for s in stats)
    print("| — | — | **合计** | **%s** | **%d** | **%d** |"
          % (format(total, ","), sum(s[4] for s in stats), sum(s[5] for s in stats)))

    print("\n## 问题清单\n")
    if not issues:
        print("无。")
    for k, items in issues.items():
        print("### %s（%d）" % (k, len(items)))
        for it in items:
            print("- %s" % it)
        print()


if __name__ == "__main__":
    main()
