#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 manuscript/<册>/*.md 构建成单页 HTML（无第三方依赖）。

用法：
    python3 tools/build.py            # 构建全部册 + 索引
    python3 tools/build.py v1         # 只构建第一册

设计取舍：
- 只用标准库，保证任何机器上都能跑，不依赖 pandoc / markdown。
- 支持本书实际用到的语法子集：标题、段落、有序/无序列表、引用、表格、
  围栏代码、分隔线、行内代码/粗体/斜体/链接，以及原样透传的内联 SVG。
- 输出的是"纸感"单页文档，可直接浏览器打印成 PDF。
"""

import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANUSCRIPT = os.path.join(ROOT, "manuscript")
OUTPUT = os.path.join(ROOT, "output")

VOLUMES = {
    "v1": ("行业定位：认清社会、行业、职业与自我", "第一册"),
    "v2": ("工程难题：软件为什么难做，怎样才算做好", "第二册"),
    "v3": ("团队困境：从写代码到带团队", "第三册"),
    "v4": ("设计悖论：架构决策与系统演进", "第四册"),
    "v5": ("其他讨论：学习、影响力与长期主义", "第五册"),
}

CSS = """
:root{
  --paper:#fbf8f1; --ink:#2f2b26; --ink-soft:#57503f; --rule:#ddd4bd;
  --accent:#8a6d3b; --code-bg:#f2ecdd;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:#efe9db; color:var(--ink);
  font-family:"Songti SC","Source Han Serif SC","Noto Serif CJK SC",Georgia,serif;
  font-size:17px; line-height:1.9;
}
.page{
  max-width:820px; margin:0 auto; background:var(--paper);
  padding:72px 76px 96px; box-shadow:0 1px 24px rgba(80,66,40,.14);
}
.book-head{border-bottom:2px solid var(--rule); padding-bottom:26px; margin-bottom:40px}
.book-head .series{font-family:"PingFang SC","Hiragino Sans GB",sans-serif; font-size:13px;
  letter-spacing:.22em; color:var(--accent); text-transform:uppercase}
.book-head h1{font-size:34px; line-height:1.35; margin:14px 0 8px; font-weight:700}
.book-head .sub{font-family:"PingFang SC",sans-serif; font-size:14px; color:var(--ink-soft)}
nav.toc{font-family:"PingFang SC",sans-serif; font-size:14px; background:#f6f1e3;
  border:1px solid var(--rule); padding:22px 26px; margin:0 0 54px}
nav.toc h2{font-size:14px; letter-spacing:.16em; margin:0 0 12px; color:var(--accent); font-weight:600}
nav.toc ol{margin:0; padding-left:0; list-style:none}
nav.toc li{margin:4px 0; line-height:1.55}
nav.toc a{color:var(--ink); text-decoration:none; border-bottom:1px dotted transparent}
nav.toc a:hover{color:var(--accent); border-bottom-color:#c4b795}
nav.toc .lv1{margin-top:9px; font-weight:600}
nav.toc .lv2{padding-left:20px; font-size:13px; color:var(--ink-soft); font-weight:400}
nav.toc .dots,nav.toc .pg{display:none}
nav.toc .lv2 a{color:var(--ink-soft)}
article h1{font-size:28px; line-height:1.4; margin:64px 0 8px; padding-top:30px;
  border-top:1px solid var(--rule); font-weight:700}
article h1:first-child{margin-top:0; border-top:none; padding-top:0}
article h2{font-size:21px; line-height:1.5; margin:44px 0 12px; font-weight:700; color:#3a3227}
article h3{font-size:17.5px; margin:30px 0 10px; font-weight:700; color:#4a3f2e}
article h2::before{content:""; display:inline-block; width:6px; height:6px; background:var(--accent);
  vertical-align:middle; margin-right:10px; transform:translateY(-2px)}
p{margin:0 0 18px; text-align:justify}
strong{font-weight:700; color:#241f19}
em{font-style:normal; border-bottom:1px solid #cfc2a3}
blockquote{
  margin:22px 0; padding:14px 22px; border-left:3px solid var(--accent);
  background:#f7f2e4; color:var(--ink-soft); font-size:16px;
}
blockquote p:last-child{margin-bottom:0}
ul,ol{margin:0 0 18px; padding-left:26px}
li{margin:7px 0}
li>p{margin:0}
table{border-collapse:collapse; width:100%; margin:24px 0; font-size:15px;
  font-family:"PingFang SC","Hiragino Sans GB",sans-serif; line-height:1.7}
th,td{border:1px solid var(--rule); padding:9px 12px; text-align:left; vertical-align:top}
th{background:#f2ecdd; font-weight:600; color:#3a3227}
tbody tr:nth-child(even){background:#fdfbf5}
code{font-family:"SF Mono",Menlo,Consolas,monospace; font-size:.88em;
  background:var(--code-bg); padding:1px 5px; border-radius:3px}
pre{background:#f4efe1; border:1px solid var(--rule); padding:16px 18px; overflow:auto;
  margin:20px 0; line-height:1.65}
pre code{background:none; padding:0; font-size:13px}
hr{border:none; border-top:1px solid var(--rule); margin:40px 0}
svg{display:block; max-width:100%; height:auto; margin:26px auto}
figure{margin:26px 0}
a{color:#7a5c2e}
.section-note{font-family:"PingFang SC",sans-serif; font-size:13px; color:var(--ink-soft)}
.vol-title{text-align:center; margin:96px 0 40px; padding:60px 0; border-top:1px solid var(--rule);
  border-bottom:1px solid var(--rule)}
.vol-title .series{font-family:"PingFang SC",sans-serif; font-size:13px; letter-spacing:.3em; color:var(--accent)}
.vol-title h1{font-size:26px; margin:16px 0 0; border:none; padding:0}
nav.toc .vol{margin:16px 0 6px; font-weight:700; color:var(--accent); font-size:14px; letter-spacing:.06em}
nav.toc .vol:first-child{margin-top:0}
.cover-vols{margin:26px 0 0; font-family:"PingFang SC",sans-serif; font-size:14px; color:var(--ink-soft)}
.cover-vols li{margin:6px 0}
@media print{
  @page{size:A4; margin:20mm 16mm 22mm}
  body{background:#fff; font-size:10.8pt; line-height:1.78}
  .page{box-shadow:none; margin:0; padding:0; max-width:none; background:transparent}
  .book-head{page-break-after:always; break-after:page; border-bottom:none; margin-bottom:0}
  .book-head h1{font-size:30pt; margin-top:26mm}
  .book-head .buildnote{display:none}      /* 印刷稿封面不出现构建说明 */
  .vol-title{page-break-before:always; break-before:page; page-break-after:auto; margin:0; padding-top:70mm;
    border:none}
  .vol-title h1{page-break-before:auto; break-before:auto}   /* 扉页标题不再另起一页 */
  nav.toc{page-break-after:always; break-after:page; background:none; border:none; padding:0; margin:0}
  nav.toc .lv2{display:none}          /* 印刷版目录只到章，避免目录占三页 */
  nav.toc .lv1{margin:7px 0; font-size:12pt; display:flex; align-items:baseline}
  nav.toc.all .lv1{margin:3px 0; font-size:10.2pt}          /* 合订本总目录：66 条压到两页 */
  nav.toc.all .vol{margin:11px 0 4px; font-size:10.8pt}
  nav.toc .lv1 a{flex:0 0 auto}
  nav.toc .dots{display:block; flex:1 1 auto; border-bottom:1px dotted #c4b795;
    margin:0 8px; transform:translateY(-3px)}
  nav.toc .pg{display:inline-block; flex:0 0 auto; color:#57503f; font-variant-numeric:tabular-nums}
  article h1{page-break-before:always; break-before:page; break-after:avoid}
  article h1:first-child{page-break-before:auto; break-before:auto}
  h2,h3,h4{page-break-after:avoid; break-after:avoid}
  p,li{orphans:2; widows:2}
  table{font-size:9.2pt; page-break-inside:auto; break-inside:auto}
  table.keep{page-break-inside:avoid; break-inside:avoid}   /* 10 行以内整表不拆页 */
  thead{display:table-header-group}    /* 表格跨页时表头重出 */
  tr{page-break-inside:avoid; break-inside:avoid}   /* 行不破 */
  svg,figure,blockquote,pre{page-break-inside:avoid; break-inside:avoid}
  svg{max-height:196mm}
  a{color:inherit; text-decoration:none}
}
@media (max-width:700px){
  .page{padding:34px 20px 60px}
  body{font-size:16px}
  .book-head h1{font-size:26px}
}
"""

INLINE_RULES = [
    (re.compile(r"`([^`]+)`"), r"<code>\1</code>"),
    (re.compile(r"\*\*(.+?)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])"), r"<em>\1</em>"),
    (re.compile(r"\[([^\]]+)\]\(([^)]+)\)"), r'<a href="\2">\1</a>'),
]


def inline(text):
    out = html.escape(text, quote=False)
    # 先保护行内代码，避免其中的 * 被当成强调
    saved = []

    def stash(m):
        saved.append(m.group(1))
        return "\x00%d\x00" % (len(saved) - 1)

    out = re.sub(r"`([^`]+)`", stash, out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<em>\1</em>", out)
    out = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\x00(\d+)\x00", lambda m: "<code>%s</code>" % html.escape(saved[int(m.group(1))], quote=False), out)
    return out


def slug(text, used):
    base = re.sub(r"<[^>]+>", "", text)
    base = re.sub(r"[^\w\u4e00-\u9fa5]+", "-", base).strip("-").lower() or "sec"
    name, i = base, 2
    while name in used:
        name = "%s-%d" % (base, i)
        i += 1
    used.add(name)
    return name


def convert(md):
    lines = md.split("\n")
    # 跳过 YAML front matter
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                lines = lines[i + 1:]
                break
    body, toc, used = [], [], set()
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        raw = line.rstrip()

        # 空行
        if not raw.strip():
            i += 1
            continue

        # 围栏代码
        if raw.lstrip().startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].lstrip().startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            i += 1
            body.append("<pre><code>%s</code></pre>" % "\n".join(buf))
            continue

        # 原生 HTML（内联 SVG 等）：整块透传，遇到配对闭合标签为止
        if raw.lstrip().startswith("<"):
            m_tag = re.match(r"\s*<([a-zA-Z][\w-]*)", raw)
            block = [raw]
            i += 1
            if m_tag and not raw.rstrip().endswith("/>"):
                tag = m_tag.group(1)
                close = "</%s>" % tag
                while i < n and close not in "\n".join(block):
                    block.append(lines[i])
                    i += 1
            body.append("\n".join(block))
            continue

        # 分隔线
        if re.match(r"^\s*(---|\*\*\*|___)\s*$", raw):
            body.append("<hr/>")
            i += 1
            continue

        # 标题
        m = re.match(r"^(#{1,4})\s+(.*)$", raw)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            anchor = slug(text, used)
            if level == 1:
                body.append('<h1 id="%s">%s</h1>' % (anchor, inline(text)))
                toc.append((1, inline(text), anchor))
            elif level == 2:
                body.append('<h2 id="%s">%s</h2>' % (anchor, inline(text)))
                toc.append((2, inline(text), anchor))
            elif level == 3:
                body.append('<h3 id="%s">%s</h3>' % (anchor, inline(text)))
                toc.append((3, inline(text), anchor))
            else:
                body.append("<h4>%s</h4>" % inline(text))
            i += 1
            continue

        # 表格
        if raw.lstrip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header = [c.strip() for c in raw.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th = "".join("<th>%s</th>" % inline(c) for c in header)
            trs = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows)
            cls = "keep" if len(rows) <= 10 else "flow"
            body.append('<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
                        % (cls, th, trs))
            continue

        # 引用
        if raw.lstrip().startswith(">"):
            buf = []
            while i < n and lines[i].lstrip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]).rstrip())
                i += 1
            inner = convert_block("\n".join(buf))
            body.append("<blockquote>%s</blockquote>" % inner)
            continue

        # 列表
        if re.match(r"^\s*([-*+]|\d+\.)\s+", raw):
            ordered = bool(re.match(r"^\s*\d+\.\s+", raw))
            items = []
            while i < n:
                cur = lines[i]
                m2 = re.match(r"^(\s*)([-*+]|\d+\.)\s+(.*)$", cur)
                if m2:
                    items.append([len(m2.group(1)), m2.group(3)])
                    i += 1
                elif cur.strip() and cur.startswith("  ") and items:
                    items[-1][1] += " " + cur.strip()
                    i += 1
                else:
                    break
            tag = "ol" if ordered else "ul"
            lis = "".join("<li>%s</li>" % inline(t) for _, t in items)
            body.append("<%s>%s</%s>" % (tag, lis, tag))
            continue

        # 段落：连续非空行合并
        buf = []
        while i < n:
            cur = lines[i]
            if not cur.strip():
                break
            if re.match(r"^(#{1,4})\s+", cur) or cur.lstrip().startswith(("<", "|", ">", "```")):
                break
            if re.match(r"^\s*([-*+]|\d+\.)\s+", cur):
                break
            if re.match(r"^\s*(---|\*\*\*|___)\s*$", cur):
                break
            buf.append(cur.strip())
            i += 1
        if buf:
            body.append("<p>%s</p>" % inline("".join(buf)))
    return "\n".join(body), toc


def convert_block(text):
    html_body, _ = convert(text)
    return html_body


def load_pagemap(vid):
    """读取两遍导出第一遍得到的"章节锚点 → 页码"映射（tools/toc_pages.py 生成）。"""
    path = os.path.join(OUTPUT, "pdf", ".tocmap-%s.json" % vid)
    if not os.path.exists(path):
        return {}
    try:
        import json
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def render_volume(vid):
    """把一册的 md 转成 (articles, toc)：单册页与合订本共用。"""
    folder = os.path.join(MANUSCRIPT, vid)
    if not os.path.isdir(folder):
        return None
    files = sorted(f for f in os.listdir(folder) if f.endswith(".md"))
    if not files:
        return None
    articles, toc = [], []
    for f in files:
        with open(os.path.join(folder, f), encoding="utf-8") as fh:
            md = fh.read()
        body, t = convert(md)
        articles.append(body)
        toc.extend(t)
    return articles, toc, files


def cover_plate(vid):
    """单册页顶部的封面图版；尚未出图时返回空串。"""
    img = os.path.join(OUTPUT, "covers", "%s.jpg" % vid)
    if not os.path.exists(img):
        return ""
    return ('<figure class="bookcover"><a href="covers/%s.html" title="查看封面原稿">'
            '<img src="covers/%s.jpg" alt="%s 封面"></a></figure>\n' % (vid, vid, vid))


def build_volume(vid):
    rendered = render_volume(vid)
    if not rendered:
        print("跳过（无稿件）：%s" % vid)
        return None
    articles, toc, files = rendered
    title, series = VOLUMES.get(vid, (vid, vid))
    pagemap = load_pagemap(vid)
    nav = ["<nav class=\"toc\"><h2>目录</h2><ol>"]
    skip = {"本章要点", "思考与练习"}
    for level, text, anchor in toc:
        if level > 2:
            continue
        plain = re.sub(r"<[^>]+>", "", text).strip()
        if level == 2 and plain in skip:
            continue
        cls = "lv2" if level == 2 else "lv1"
        if level == 1 and anchor in pagemap:
            nav.append('<li class="%s"><a href="#%s">%s</a><span class="dots"></span>'
                       '<span class="pg">%d</span></li>' % (cls, anchor, text, pagemap[anchor]))
        else:
            nav.append('<li class="%s"><a href="#%s">%s</a></li>' % (cls, anchor, text))
    nav.append("</ol></nav>")

    page = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>程序员的进阶书 · %(series)s %(title)s</title>
<style>%(css)s</style>
<style>
/* 屏幕版封面图版：点击可看 1240×1754 单页原稿；印刷稿由 PDF 首矢量页承担，这里隐藏 */
.backlink{display:inline-block;margin:0 0 22px;font-size:13px;letter-spacing:.12em;
  color:#8a6d3b;text-decoration:none;border-bottom:1px solid transparent}
.backlink:hover{border-bottom-color:#8a6d3b}
.bookcover{margin:0 0 54px;display:flex;justify-content:center}
.bookcover img{width:min(430px,70vw);display:block;border-radius:2px;
  box-shadow:0 22px 54px rgba(20,32,46,.28),0 0 0 1px rgba(20,40,60,.10);transition:transform .25s,box-shadow .25s}
.bookcover a:hover img{transform:translateY(-4px);box-shadow:0 30px 66px rgba(20,32,46,.34),0 0 0 1px rgba(30,120,150,.45)}
@media print{.bookcover,.backlink{display:none}}
</style>
</head>
<body>
<div class="page">
<a class="backlink" href="index.html">← 全书目录</a>
%(cover)s<header class="book-head">
  <div class="series">程序员的进阶书 · %(series)s</div>
  <h1>%(title)s</h1>
  <div class="sub buildnote">源码：manuscript/%(vid)s/ · 构建：tools/build.py · 本文件为自动生成的阅读稿</div>
</header>
%(nav)s
<article>
%(body)s
</article>
</div>
</body>
</html>
""" % {
        "css": CSS, "series": series, "title": title, "vid": vid,
        "nav": "\n".join(nav), "body": "\n".join(articles), "cover": cover_plate(vid),
    }
    os.makedirs(OUTPUT, exist_ok=True)
    out = os.path.join(OUTPUT, "%s-%s.html" % (vid, title.split("：")[0]))
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("已生成 %s（%d 篇，%d 条目）" % (os.path.relpath(out, ROOT), len(files), len(toc)))
    return out


def build_combined():
    """五册合订本：连续页码的总目录 + 各册扉页 + 全部正文。"""
    pagemap = load_pagemap("all")
    nav = ['<nav class="toc all"><h2>总目录</h2><ol>']
    parts, toc_count = [], 0
    for vid in sorted(VOLUMES):
        rendered = render_volume(vid)
        if not rendered:
            continue
        articles, toc, _ = rendered
        title, series = VOLUMES[vid]
        parts.append('<section class="vol-title"><div class="series">%s</div><h1>%s</h1></section>'
                     % (series, title))
        parts.extend(articles)
        nav.append('<li class="vol">%s　%s</li>' % (series, title))
        for level, text, anchor in toc:
            if level != 1:
                continue
            key = "%s#%s" % (vid, anchor)
            if key in pagemap:
                nav.append('<li class="lv1"><a href="#%s">%s</a><span class="dots"></span>'
                           '<span class="pg">%d</span></li>' % (anchor, text, pagemap[key]))
            else:
                nav.append('<li class="lv1"><a href="#%s">%s</a></li>' % (anchor, text))
            toc_count += 1
    nav.append("</ol></nav>")

    cover_vols = "".join("<li>%s　%s</li>" % (VOLUMES[v][1], VOLUMES[v][0]) for v in sorted(VOLUMES))
    page = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>程序员的进阶书 · 全五册合订本</title>
<style>%(css)s</style>
<style>
/* 屏幕版封面图版：点击可看 1240×1754 单页原稿；印刷稿由 PDF 首矢量页承担，这里隐藏 */
.bookcover{margin:0 0 54px;display:flex;justify-content:center}
.bookcover img{width:min(430px,70vw);display:block;border-radius:2px;
  box-shadow:0 22px 54px rgba(20,32,46,.28),0 0 0 1px rgba(20,40,60,.10);transition:transform .25s,box-shadow .25s}
.bookcover a:hover img{transform:translateY(-4px);box-shadow:0 30px 66px rgba(20,32,46,.34),0 0 0 1px rgba(30,120,150,.45)}
@media print{.bookcover{display:none}}
</style>
</head>
<body>
<div class="page">
<header class="book-head">
  <div class="series">程序员的进阶书</div>
  <h1>程序员的进阶书</h1>
  <div class="sub">五册合订本 · 认知 → 工程 → 组织 → 决策 → 成长</div>
  <ol class="cover-vols">%(vols)s</ol>
</header>
%(nav)s
<article>
%(body)s
</article>
</div>
</body>
</html>
""" % {"css": CSS, "vols": cover_vols, "nav": "\n".join(nav), "body": "\n".join(parts)}
    os.makedirs(OUTPUT, exist_ok=True)
    out = os.path.join(OUTPUT, "全书合订本.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("已生成 %s（5 册，%d 个章级条目）" % (os.path.relpath(out, ROOT), toc_count))
    return out


def build_index(entries):
    if not entries:
        return
    lis = "".join('<li><a href="%s">%s　%s</a></li>'
                  % (os.path.basename(p), VOLUMES.get(v, ("", ""))[1], VOLUMES.get(v, ("", "?"))[0])
                  for v, p in entries)
    pdfs = []
    for v, p in entries:
        base = os.path.basename(p).replace(".html", "")
        pdf = "pdf/%s.pdf" % base
        if os.path.exists(os.path.join(OUTPUT, pdf)):
            pdfs.append('<li><a href="%s">%s　%s（PDF）</a></li>'
                        % (pdf, VOLUMES.get(v, ("", ""))[1], VOLUMES.get(v, ("", "?"))[0]))
    allpdf = os.path.exists(os.path.join(OUTPUT, "pdf", "全书合订本.pdf"))
    pdf_block = ""
    if pdfs:
        pdf_block = ("<h2>印刷稿（A4）</h2><ul>%s%s</ul>"
                     "<p class=\"section-note\">合订本为连续页码，单册各自从第 1 页起；"
                     "重出见 README 的「构建与导出」。</p>"
                     % ("".join(pdfs),
                        '<li><a href="pdf/全书合订本.pdf">全五册合订本（PDF）</a></li>' if allpdf else ""))
    wall = []
    for v, _p in entries:
        thumb = os.path.join(OUTPUT, "covers", "%s-s.jpg" % v)
        if not os.path.exists(thumb):
            continue
        wall.append('<a class="cv" href="covers/%s.html"><img src="covers/%s-s.jpg" alt="封面"></a>'
                    % (v, v))
    if os.path.exists(os.path.join(OUTPUT, "covers", "all-s.jpg")):
        wall.append('<a class="cv" href="covers/all.html"><img src="covers/all-s.jpg" alt="合订本封面"></a>')
    cover_block = ""
    if wall:
        cover_block = ('<h2>封面</h2><div class="coverwall">%s</div>'
                       '<p class="section-note">五册各一张 A4 封面，加一张合订本封面；'
                       '点图看 1240×1754 原稿，合览见 <a href="covers.html">covers.html</a>。</p>'
                       % "".join(wall))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>程序员的进阶书 · 构建索引</title><style>%s</style>
<style>.coverwall{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin:20px 0 6px}
.coverwall .cv img{width:100%%;display:block;border-radius:2px;box-shadow:0 10px 24px rgba(20,32,46,.22)}
.coverwall .cv:hover img{box-shadow:0 16px 32px rgba(20,32,46,.3)}
@media (max-width:900px){.coverwall{grid-template-columns:repeat(3,1fr)}}
@media print{.coverwall{display:none}}</style></head>
<body><div class="page">
<header class="book-head"><div class="series">程序员的进阶书</div>
<h1>构建索引</h1><div class="sub">本页由 tools/build.py 生成，列出已构建的全部册与印刷稿</div></header>
<article>%s<h2>阅读稿（屏幕）</h2><ul>%s</ul>
<p class="section-note">合订本：<a href="全书合订本.html">全书合订本.html</a></p>
%s
</article></div></body></html>""" % (CSS, cover_block, lis, pdf_block)
    out = os.path.join(OUTPUT, "index.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("已生成 %s" % os.path.relpath(out, ROOT))


def main():
    targets = sys.argv[1:] or sorted(VOLUMES)
    entries = []
    for vid in targets:
        out = build_volume(vid)
        if out:
            entries.append((vid, out))
    if not sys.argv[1:]:
        build_index(entries)
        build_combined()


if __name__ == "__main__":
    main()
