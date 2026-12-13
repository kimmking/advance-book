#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交叉引用核查：把全书"第 X 册第 Y 章"/"第 N 章"引用逐条落到目标章，
输出越界、指代异常与语义低重合的清单，供人工逐条核对。

用法：
    python3 tools/check_refs.py             # 全量报告
    python3 tools/check_refs.py --only-bad  # 只看需要人工复核的条目
"""

import glob
import os
import re
import sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANUSCRIPT = os.path.join(ROOT, "manuscript")
VOLS = ["v1", "v2", "v3", "v4", "v5"]
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8,
      "九": 9, "十": 10, "十一": 11, "十二": 12, "十三": 13}
VOL_NAME = {"v1": "第一册", "v2": "第二册", "v3": "第三册", "v4": "第四册", "v5": "第五册"}

# 语义比对时忽略的高频虚词/术语，避免"套话重合"给出虚假高分
STOP = set("""的了是在和也就都而及与着或一个这个那个我们你们他们它们不没有很更最
可以这样那样因为所以但是不过如果就是不是还是这些那些什么怎么为什么已经并且以及
时候问题事情东西方式方法内容部分情况其中第一第二第三第四第五本章本册这章那章
讲的是说的看做事人工作系统团队技术程序员""".split())


def cn2int(s):
    s = s.strip()
    if s.isdigit():
        return int(s)
    return CN.get(s)


def load_chapters():
    idx = OrderedDict()
    for v in VOLS:
        idx[v] = OrderedDict()
        for f in sorted(glob.glob(os.path.join(MANUSCRIPT, v, "*.md"))):
            text = open(f, encoding="utf-8").read()
            first = next((l for l in text.split("\n") if l.startswith("# ")), "")
            title = first[2:].strip()
            m = re.match(r"第\s*(\d+)\s*章", title)
            num = int(m.group(1)) if m else (0 if "导言" in title else None)
            if num is None and "附录" in title:
                num = 13
            # 章内小节（## 标题）作为"该章讲了什么"的索引
            secs = [l[3:].strip() for l in text.split("\n") if l.startswith("## ")]
            idx[v][num] = {"file": f, "title": title, "text": text, "secs": secs}
    return idx


def plain(text):
    t = re.sub(r"<[^>]+>", " ", text)
    t = re.sub(r"[*`#>|\-]+", " ", t)
    return re.sub(r"\s+", " ", t)


def bigrams(s):
    s = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)} - STOP


def overlap(sentence, target_text):
    a, b = bigrams(sentence), bigrams(target_text)
    if not a:
        return 0.0
    return len(a & b) / len(a)


REF_VOL = re.compile(r"第\s*([一二三四五])\s*册")
REF_CH = re.compile(r"第\s*([一二三四五六七八九十\d]+)\s*章")


def find_refs(idx):
    out = []
    for v in VOLS:
        for num, ch in idx[v].items():
            lines = ch["text"].split("\n")
            for ln, line in enumerate(lines, 1):
                for m in REF_CH.finditer(line):
                    cnum = cn2int(m.group(1))
                    # 往回找最近的"第 X 册"（限同一句内，40 字内）
                    head = line[max(0, m.start() - 40):m.start()]
                    hb = [x for x in REF_VOL.finditer(head)]
                    cross = hb[-1] if hb else None
                    tv = CN[cross.group(1)] if cross else None
                    tvol = "v%d" % tv if tv else v
                    # 前一句里的册（"第二册第 8 章讲的清理容量，第三册……"这类并联）
                    if cross is None:
                        prev = line[:m.start()]
                        pm = list(REF_VOL.finditer(prev))
                        if pm and len(pm) >= 1 and "第" not in prev[pm[-1].end():m.start()].replace(" ", ""):
                            tvol = v  # 保持本册
                    ctx = line.strip()
                    sent = ctx
                    for sep in ["。", "；"]:
                        parts = [p for p in sent.split(sep)]
                        for p in parts:
                            if m.group(0) in p:
                                sent = p
                                break
                    out.append({
                        "vol": v, "ch": num, "file": os.path.relpath(ch["file"], ROOT),
                        "line": ln, "ref": m.group(0), "target_vol": tvol,
                        "target_ch": cnum, "explicit_vol": bool(cross),
                        "ctx": ctx, "sent": sent,
                    })
    return out


def main():
    only_bad = "--only-bad" in sys.argv
    idx = load_chapters()
    refs = find_refs(idx)
    bad, good = [], []
    for r in refs:
        tgt = idx.get(r["target_vol"], {}).get(r["target_ch"])
        r["target_title"] = tgt["title"] if tgt else None
        r["score"] = round(overlap(r["sent"], plain(tgt["text"])), 3) if tgt else None
        if tgt is None:
            r["verdict"] = "越界：目标章不存在"
            bad.append(r)
        elif r["explicit_vol"] and r["target_vol"] == r["vol"]:
            r["verdict"] = "体例：本册自引用却加册名"
            bad.append(r)
        elif r["explicit_vol"] and r["score"] is not None and r["score"] < 0.30:
            r["verdict"] = "待核：语义重合低"
            bad.append(r)
        else:
            good.append(r)

    print("# 交叉引用核查\n")
    print("共 %d 处章引用，其中带册名的跨册引用 %d 处。\n"
          % (len(refs), sum(1 for r in refs if r["explicit_vol"])))
    print("## 需要人工复核（%d）\n" % len(bad))
    for r in bad:
        print("- [%s] %s:%d  「%s」→ %s 第 %s 章《%s》 重合 %.2f"
              % (r["verdict"], r["file"], r["line"], r["ref"],
                 VOL_NAME.get(r["target_vol"], r["target_vol"]), r["target_ch"],
                 r["target_title"], r["score"] or 0))
        print("    句：%s" % r["sent"][:200])
    if not only_bad:
        print("\n## 全部条目（%d）\n" % len(refs))
        cur = None
        for r in refs:
            if r["file"] != cur:
                cur = r["file"]
                print("\n### %s" % cur)
            print("- L%d 「%s」→ 第 %s 章《%s》 %.2f %s"
                  % (r["line"], r["ref"], r["target_ch"], r["target_title"],
                     r["score"] or 0, "★" if r in bad else ""))


if __name__ == "__main__":
    main()
