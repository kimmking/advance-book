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
import json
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
    "v5": ("成长迷思：学习、影响力与长期主义", "第五册"),
}

CSS = """
:root{
  --paper:#fbf8f1; --side:#f7f2e5; --ink:#2f2b26; --ink-soft:#57503f; --ink-faint:#8b8069;
  --rule:#ddd4bd; --accent:#8a6d3b; --code-bg:#f2ecdd;
  --page-bg:#e9e2d2; --surface:#f2ecdd; --stripe:#fdfbf5; --quote-bg:#f7f2e4; --pre-bg:#f4efe1;
  --h2:#3a3227; --h3:#4a3f2e; --strong:#241f19; --link:#7a5c2e; --em-line:#cfc2a3;
  --accent-soft:rgba(138,109,59,.055);
  --shell-shadow:0 1px 28px rgba(80,66,40,.15);
  --serif:"Songti SC","Source Han Serif SC","Noto Serif CJK SC",Georgia,serif;
  --sans:"PingFang SC","Hiragino Sans GB","Noto Sans SC",system-ui,sans-serif;
  --mono:"SF Mono",Menlo,Consolas,monospace;
}
/* 深色：纸色转墨，强调色提亮。图版自带浅底（内联 SVG 里有 #fbf8f1 底矩形），
   深色下保持浅色卡片 + 一道细描边，不跟着反色 —— 图是手绘的，反色会毁掉可读性 */
html[data-theme="dark"]{
  --paper:#15161a; --side:#1a1c21; --ink:#e7e3d9; --ink-soft:#b4aea1; --ink-faint:#8b8578;
  --rule:#33363d; --accent:#c9a05a; --code-bg:#23252b;
  --page-bg:#0d0e11; --surface:#20222a; --stripe:#191b20; --quote-bg:#1d1f25; --pre-bg:#1c1e24;
  --h2:#ded9cd; --h3:#cdc7ba; --strong:#f4f1e9; --link:#d3ab68; --em-line:#5d5647;
  --accent-soft:rgba(201,160,90,.10);
  --shell-shadow:0 1px 34px rgba(0,0,0,.55);
}
html[data-theme="dark"] svg{box-shadow:0 0 0 1px rgba(255,255,255,.07); border-radius:3px}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{
  margin:0; background:var(--page-bg); color:var(--ink);
  font-family:var(--serif); font-size:17px; line-height:1.9;
}
#bar{position:fixed; left:0; top:0; height:3px; width:0; background:var(--accent); z-index:60;
  transition:width .1s linear}

/* ===== 框架：左目录 + 右正文（DOM 顺序 cover → toc → article，打印时靠块流自然成页）===== */
.shell{
  display:grid; grid-template-columns:296px minmax(0,1fr);
  max-width:1440px; margin:0 auto; background:var(--paper);
  box-shadow:var(--shell-shadow); min-height:100vh;
}
.cover{grid-column:2; grid-row:1; width:100%; max-width:810px; margin:0 auto;
  padding:82px 64px 38px; border-bottom:1px solid var(--rule)}
aside.toc{grid-column:1; grid-row:1 / span 2; align-self:start;
  position:sticky; top:0; height:100vh; overflow-y:auto; padding:30px 16px 46px 22px;
  border-right:1px solid var(--rule); background:var(--side);
  font-family:var(--sans); font-size:13px; line-height:1.62; z-index:20}
aside.toc::-webkit-scrollbar{width:6px}
aside.toc::-webkit-scrollbar-thumb{background:var(--rule); border-radius:3px}
article{grid-column:2; grid-row:2; width:100%; max-width:810px; margin:0 auto;
  padding:0 64px 96px; min-width:0}

/* 侧头 */
.side-head{padding-bottom:16px; border-bottom:1px solid var(--rule)}
.side-top{display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:14px}
.side-tools{display:flex; align-items:center; gap:8px}
.theme-toggle{width:26px; height:26px; line-height:1; padding:0; cursor:pointer;
  border:1px solid var(--rule); border-radius:50%; background:var(--stripe);
  color:var(--accent); font-size:13px; display:inline-flex; align-items:center;
  justify-content:center; transition:.18s}
.theme-toggle:hover{border-color:var(--accent); background:var(--accent-soft)}
@media print{.theme-toggle{display:none}}
.backlink{display:inline-block; font-size:11.5px; letter-spacing:.1em;
  color:var(--ink-faint); text-decoration:none}
.backlink:hover{color:var(--accent)}
aside.toc .bk{font-family:var(--serif); font-size:16.5px; font-weight:700; line-height:1.45;
  letter-spacing:.04em}
aside.toc .bk small{display:block; margin-top:7px; font-family:var(--sans); font-size:10.5px;
  font-weight:400; letter-spacing:.14em; color:var(--ink-faint)}

/* 目录条目 */
aside.toc ol.chaps{list-style:none; margin:14px 0 0; padding:0}
aside.toc .vol{margin:16px 0 5px; font-size:11px; font-weight:600; letter-spacing:.16em;
  color:var(--accent)}
aside.toc .vol:first-child{margin-top:2px}
aside.toc .ch>a{display:block; padding:6px 2px 6px 11px; margin-left:-11px; line-height:1.55;
  font-size:12.5px;
  border-left:2px solid transparent; color:var(--ink); text-decoration:none}
aside.toc .ch>a:hover{color:var(--accent)}
aside.toc .ch.on>a{color:var(--accent); border-left-color:var(--accent); font-weight:600;
  background:var(--accent-soft)}
aside.toc .subs{display:none; list-style:none; margin:0 0 8px; padding:0}
aside.toc .ch.on .subs{display:block}
aside.toc .subs a{display:block; padding:3px 0 3px 13px; font-size:11.5px; line-height:1.5;
  color:var(--ink-faint); text-decoration:none}
aside.toc .subs a:hover,aside.toc .subs a.on{color:var(--accent)}
aside.toc .dots,aside.toc .pg{display:none}
.toc-toggle{display:none; border:1px solid var(--rule); background:var(--stripe); color:var(--accent);
  font-family:var(--sans); font-size:12px; letter-spacing:.08em; padding:6px 12px; border-radius:2px;
  cursor:pointer}
.side-foot{margin-top:22px; padding-top:16px; border-top:1px solid var(--rule);
  font-size:11.5px; line-height:1.7; color:var(--ink-faint)}
.side-foot a{display:block; margin-top:7px; color:var(--accent); text-decoration:none}
.side-foot a:hover{text-decoration:underline}

/* ===== 文字型封面（参考页做法：不摆封面图）===== */
.cover .kicker{font-family:var(--mono); font-size:11.5px; letter-spacing:.34em;
  color:var(--accent); margin-bottom:26px}
.cover h1{font-size:clamp(36px,4.2vw,54px); line-height:1.15; font-weight:700;
  letter-spacing:.02em; margin:0}
.cover .sub{margin-top:20px; font-size:16.5px; color:var(--ink-soft); letter-spacing:.04em}
.cover .meta{margin-top:13px; font-family:var(--sans); font-size:12px; letter-spacing:.13em;
  color:var(--ink-faint)}
.cover .rule{margin-top:30px; width:64px; height:2px; background:var(--accent); opacity:.55}
.cover .byline{margin-top:22px; font-family:var(--sans); font-size:12.5px;
  letter-spacing:.22em; color:var(--ink-soft)}
.cover-vols{list-style:none; margin:26px 0 0; padding:0; font-family:var(--sans);
  font-size:14px; color:var(--ink-soft)}
.cover-vols li{margin:7px 0}
.cover-vols b{font-weight:600; color:var(--accent); margin-right:12px; letter-spacing:.08em}

/* ===== 正文 ===== */
article h1{font-size:28px; line-height:1.4; margin:64px 0 8px; padding-top:30px;
  border-top:1px solid var(--rule); font-weight:700}
article h1:first-child{margin-top:0; border-top:none; padding-top:0}
article h2{font-size:21px; line-height:1.5; margin:44px 0 12px; font-weight:700; color:var(--h2)}
article h3{font-size:17.5px; margin:30px 0 10px; font-weight:700; color:var(--h3)}
article h2::before{content:""; display:inline-block; width:6px; height:6px; background:var(--accent);
  vertical-align:middle; margin-right:10px; transform:translateY(-2px)}
p{margin:0 0 18px; text-align:justify}
strong{font-weight:700; color:var(--strong)}
em{font-style:normal; border-bottom:1px solid var(--em-line)}
blockquote{
  margin:22px 0; padding:14px 22px; border-left:3px solid var(--accent);
  background:var(--quote-bg); color:var(--ink-soft); font-size:16px;
}
blockquote p:last-child{margin-bottom:0}
ul,ol{margin:0 0 18px; padding-left:26px}
li{margin:7px 0}
li>p{margin:0}
table{border-collapse:collapse; width:100%; margin:24px 0; font-size:15px;
  font-family:"PingFang SC","Hiragino Sans GB",sans-serif; line-height:1.7}
th,td{border:1px solid var(--rule); padding:9px 12px; text-align:left; vertical-align:top}
th{background:var(--surface); font-weight:600; color:var(--h2)}
tbody tr:nth-child(even){background:var(--stripe)}
code{font-family:var(--mono); font-size:.88em;
  background:var(--code-bg); padding:1px 5px; border-radius:3px}
pre{background:var(--pre-bg); border:1px solid var(--rule); padding:16px 18px; overflow:auto;
  margin:20px 0; line-height:1.65}
pre code{background:none; padding:0; font-size:13px}
hr{border:none; border-top:1px solid var(--rule); margin:40px 0}
svg{display:block; max-width:100%; height:auto; margin:26px auto}
figure{margin:26px 0}
a{color:var(--link)}
.section-note{font-family:var(--sans); font-size:13px; color:var(--ink-soft)}
.vol-title{text-align:center; margin:96px 0 40px; padding:60px 0; border-top:1px solid var(--rule);
  border-bottom:1px solid var(--rule)}
.vol-title .series{font-family:var(--sans); font-size:13px; letter-spacing:.3em; color:var(--accent)}
.vol-title h1{font-size:26px; margin:16px 0 0; border:none; padding:0}
.footer{margin-top:70px; padding-top:22px; border-top:1px solid var(--rule);
  font-family:var(--sans); font-size:12.5px; line-height:2; color:var(--ink-faint)}
.footer a{color:var(--accent); text-decoration:none}

@media print{
  @page{size:A4; margin:20mm 16mm 22mm}
  body{background:#fff; font-size:12pt; line-height:1.78}   /* 显式定死：曾因窄屏媒体查询意外生效而变成 16px/12pt，别再靠巧合 */
  #bar{display:none}
  .shell{display:block; box-shadow:none; max-width:none; background:transparent; min-height:0}
  .cover,.article{padding:0; max-width:none}
  article{padding:0}
  /* 封面页由 output/covers/text-*.html 单独打印后合并为第 1 页（不带页眉页脚），
     所以正文里的网页封面在印刷时必须隐藏，否则会多出一页重复封面 */
  .cover{display:none; border:none}
  aside.toc{position:static; height:auto; overflow:visible; border-right:0; background:none;
    padding:0 0 6mm; page-break-after:always; break-after:page; font-size:10pt}
  aside.toc .side-head{border-bottom:1px solid var(--rule); margin-bottom:5mm; padding-bottom:4mm}
  aside.toc .backlink,aside.toc .side-foot{display:none}
  /* 高亮章的 .subs 特异性更高，印刷必须显式压掉，否则目录里会漏出条目的下级小节 */
  aside.toc .subs,aside.toc .ch.on .subs{display:none}
  aside.toc .bk{font-size:15pt}
  aside.toc .ch{display:flex; align-items:baseline; margin:7px 0}
  aside.toc .ch>a{flex:0 0 auto; margin:0; padding:0; border:0; background:none;
    font-size:12pt; font-weight:400; color:#2f2b26}
  aside.toc .ch.on>a{font-weight:400; color:#2f2b26; background:none; border:0}
  aside.toc .dots{display:block; flex:1 1 auto; border-bottom:1px dotted #c4b795;
    margin:0 8px; transform:translateY(-3px)}
  aside.toc .pg{display:inline-block; flex:0 0 auto; color:#57503f;
    font-variant-numeric:tabular-nums}
  aside.toc.all .ch{margin:3px 0; font-size:10.2pt}
  aside.toc.all .ch>a{font-size:10.2pt}
  aside.toc .vol{margin:11px 0 4px; font-size:10.8pt}
  .footer{display:none}
  .vol-title{page-break-before:always; break-before:page; page-break-after:auto; margin:0;
    padding-top:70mm; border:none}
  .vol-title h1{page-break-before:auto; break-before:auto}
  article h1{page-break-before:always; break-before:page; break-after:avoid}
  article h1:first-child{page-break-before:auto; break-before:auto}
  h2,h3,h4{page-break-after:avoid; break-after:avoid}
  p,li{orphans:2; widows:2}
  table{font-size:9.2pt; page-break-inside:auto; break-inside:auto}
  table.keep{page-break-inside:avoid; break-inside:avoid}
  thead{display:table-header-group}
  tr{page-break-inside:avoid; break-inside:avoid}
  svg,figure,blockquote,pre{page-break-inside:avoid; break-inside:avoid}
  svg{max-height:196mm}
  a{color:inherit; text-decoration:none}
}

@media screen and (max-width:1040px){   /* 必须限定 screen：Chrome 打印时视口≈A4 宽 794px，否则会命中窄屏规则把目录关掉 */
  .toc-toggle{display:inline-block}
  .shell{grid-template-columns:1fr; grid-template-rows:auto}
  .cover{grid-column:1; grid-row:1; padding:44px 22px 0}
  aside.toc{grid-column:1; grid-row:2; position:static; height:auto; overflow:visible;
    border-right:0; border-bottom:1px solid var(--rule); padding:18px 22px 20px}
  aside.toc ol.chaps{display:none}          /* 窄屏折叠，按钮展开，避免目录把正文顶到很下面 */
  aside.toc.open ol.chaps{display:block}
  aside.toc .side-head{border-bottom:none; padding-bottom:0}
  aside.toc .side-top{margin-bottom:0}
  aside.toc .bk,aside.toc .side-foot{display:none}   /* 窄屏封面已有书名，避免重复 */
  article{grid-column:1; grid-row:3; padding:0 22px 64px}
  .cover h1{font-size:32px}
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


THEME_INIT = """<script>
/* 主题：本地记忆 > 系统偏好；必须在 <body> 渲染前跑，避免闪一下浅色 */
(function(){try{
  var t=localStorage.getItem('ab-theme');
  if(!t) t=window.matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';
  if(t==='dark') document.documentElement.setAttribute('data-theme','dark');
}catch(e){}})();
</script>"""

NAV_JS = """<script>
(function(){
  var bar=document.getElementById('bar'),
      chs=[].slice.call(document.querySelectorAll('aside.toc .ch')),
      subs=[].slice.call(document.querySelectorAll('aside.toc .subs a')),
      links=chs.concat(subs);
  function top(el){var y=0; while(el){y+=el.offsetTop; el=el.offsetParent;} return y;}
  function run(){
    var h=(window.scrollY||document.documentElement.scrollTop)+150, cur=null, cs=null;
    chs.forEach(function(li){
      var a=li.querySelector('a'), t=document.getElementById(a.getAttribute('href').slice(1));
      if(t && top(t)<=h) cur=li;
    });
    subs.forEach(function(a){
      var t=document.getElementById(a.getAttribute('href').slice(1));
      if(t && top(t)<=h) cs=a;
    });
    if(!cur && chs.length) cur = chs[0];
    chs.forEach(function(li){li.classList.toggle('on', li===cur);});
    subs.forEach(function(a){a.classList.toggle('on', a===cs);});
    var max=(document.documentElement.scrollHeight-window.innerHeight)||1;
    bar.style.width=Math.max(0,Math.min(100,(window.scrollY||0)/max*100))+'%';
  }
  var th=document.querySelector('.theme-toggle');
  function paintTheme(){
    var dark=document.documentElement.getAttribute('data-theme')==='dark';
    if(th){ th.textContent=dark?'☀':'☾'; th.title=dark?'切到浅色':'切到深色'; }
  }
  if(th){ th.addEventListener('click',function(){
    var root=document.documentElement, dark=root.getAttribute('data-theme')==='dark';
    if(dark){ root.removeAttribute('data-theme'); } else { root.setAttribute('data-theme','dark'); }
    try{ localStorage.setItem('ab-theme', dark?'light':'dark'); }catch(e){}
    paintTheme();
  });}
  paintTheme();
  var tg=document.querySelector('.toc-toggle');
  if(tg){ tg.addEventListener('click',function(e){
    e.preventDefault();
    var box=document.querySelector('aside.toc');
    box.classList.toggle('open');
    tg.textContent = box.classList.contains('open') ? '收起目录' : '目录';
  });}
  window.addEventListener('scroll',run,{passive:true});
  window.addEventListener('resize',run);
  run();
})();
</script>"""


AUTHOR = "kimmking"
VERSION = "20261213-v1"      # 版本号：写进封面、页脚与 PDF 元数据

COVER_PAGE_CSS = """
@page{size:A4; margin:0}
*{box-sizing:border-box}
html,body{margin:0; padding:0; background:#fbf8f1; color:#2f2b26;
  font-family:"Songti SC","Source Han Serif SC","Noto Serif CJK SC",Georgia,serif;
  -webkit-print-color-adjust:exact; print-color-adjust:exact}
.sheet{width:210mm; height:297mm; padding:84mm 26mm 20mm; text-align:center; overflow:hidden}
.kicker{font-family:"SF Mono",Menlo,monospace; font-size:10.5pt; letter-spacing:.34em; color:#8a6d3b}
h1{font-size:38pt; line-height:1.2; letter-spacing:.05em; margin:13mm 0 0; font-weight:700}
.sub{margin-top:7mm; font-size:13.5pt; color:#57503f; letter-spacing:.04em}
.meta{margin-top:5mm; font-family:"PingFang SC",sans-serif; font-size:9.5pt;
  letter-spacing:.13em; color:#8b8069}
.rule{width:58mm; height:1px; background:#cfc2a3; margin:13mm auto 0}
.byline{margin-top:11mm; font-size:13pt; letter-spacing:.24em; color:#2f2b26}
.vols{list-style:none; margin:12mm 0 0; padding:0; font-family:"PingFang SC",sans-serif;
  font-size:10.5pt; line-height:2.05; color:#57503f}
.vols b{color:#8a6d3b; margin-right:10mm; font-weight:600}
.foot{position:absolute; left:0; right:0; bottom:20mm; text-align:center;
  font-family:"PingFang SC",sans-serif; font-size:8.5pt; letter-spacing:.2em; color:#a89b7c}
"""


def cover_block(kicker, title, sub, meta, vols=""):
    """封面正文块：网页封面与 PDF 首页共用同一份内容。"""
    v = '<ol class="vols">%s</ol>' % vols if vols else ""
    return ('<div class="kicker">%s</div>\n  <h1>%s</h1>\n  <div class="sub">%s</div>\n'
            '  <div class="meta">%s</div>\n  <div class="rule"></div>\n'
            '  <div class="byline">%s　著　·　%s</div>%s' % (kicker, title, sub, meta, AUTHOR, VERSION, v))


def cover_page_html(vid, kicker, title, sub, meta, vols=""):
    """独立封面页：单独打印成 PDF 第 1 页，不带页眉页脚。"""
    vols_html = "".join('<li><b>%s</b>%s</li>' % (a, b) for a, b in vols) if vols else ""
    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>封面 · %(title)s</title>
<meta name="author" content="%(author)s">
<style>%(css)s</style></head>
<body><div class="sheet">
  %(block)s
  <div class="foot">程序员的进阶书　·　%(author)s　·　%(version)s　·　2026</div>
</div></body></html>
""" % {"css": COVER_PAGE_CSS, "author": AUTHOR, "version": VERSION, "title": title,
       "block": cover_block(kicker, title, sub, meta, vols_html)}


def dump_outline(vid, base, items):
    """写书签数据：[[级别, 标题, 正文页码], …]，封面页偏移由 outline.py 处理。"""
    d = os.path.join(OUTPUT, "pdf")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, ".outline-%s.json" % base)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False, indent=0)


def vol_stats(vid):
    """字数按 docs/07 口径（剔 svg 块与空白字符）。"""
    d = os.path.join(MANUSCRIPT, vid)
    words = chapters = 0
    for f in sorted(os.listdir(d)):
        if not f.endswith(".md"):
            continue
        t = open(os.path.join(d, f), encoding="utf-8").read()
        words += len(re.sub(r"\s", "", re.sub(r"<svg[\s\S]*?</svg>", "", t)))
        h = re.search(r"^#\s+(.+)$", t, re.M)
        if h and re.match(r"第\s*\d+\s*章", h.group(1)):
            chapters += 1
    return chapters, words


def build_sidebar(vid, toc, pagemap, title, series):
    """左侧目录：章为一级（带页码，仅印刷可见），小节折叠在章下面。"""
    skip = {"本章要点", "思考与练习"}
    chapters, words = vol_stats(vid)
    items = []
    cur = None          # 当前章的 li 片段
    subs = []
    for level, text, anchor in toc:
        if level > 2:
            continue
        plain = re.sub(r"<[^>]+>", "", text).strip()
        if level == 2 and plain in skip:
            continue
        if level == 1:
            if cur is not None:
                items.append(cur % "".join(subs))
            pg = ('<span class="dots"></span><span class="pg">%d</span>' % pagemap[anchor]
                  if anchor in pagemap else "")
            cur = ('<li class="ch"><a href="#%s">%s</a>%s<ol class="subs">%%s</ol></li>'
                   % (anchor, text, pg))
            subs = []
        else:
            subs.append('<li><a href="#%s">%s</a></li>' % (anchor, text))
    if cur is not None:
        items.append(cur % "".join(subs))

    return """<aside class="toc">
<div class="side-head">
  <div class="side-top">
    <a class="backlink" href="index.html">← 全书目录</a>
    <span class="side-tools">
      <button class="toc-toggle" type="button">目录</button>
      <button class="theme-toggle" type="button" aria-label="切换深色 / 浅色">◐</button>
    </span>
  </div>
  <div class="bk">%s<small>%s · %d 章 · %s 字 · kimmking 著</small></div>
</div>
<ol class="chaps">%s</ol>
<div class="side-foot">屏幕阅读稿 · 目录随滚动高亮<a href="pdf/%s-%s.pdf">下载 A4 印刷稿</a></div>
</aside>""" % (title.split("：")[0], series, chapters, format(words, ","),
              "".join(items), vid, title.split("：")[0])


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

    short, sub = (title.split("：") + [""])[:2]
    chapters, words = vol_stats(vid)
    nav = build_sidebar(vid, toc, pagemap, title, series)
    page = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>程序员的进阶书 · %(series)s %(short)s</title>
<meta name="author" content="kimmking">
<style>%(css)s</style>
%(theme)s
</head>
<body>
<div id="bar"></div>
<div class="shell">
<header class="cover">
  %(cover)s
</header>
%(nav)s
<article>
%(body)s
<div class="footer">
  <p>程序员的进阶书 · %(series)s %(short)s　·　作者 kimmking　·　%(version)s</p>
  <p>源码：manuscript/%(vid)s/ · 构建：tools/build.py · 本文件为自动生成的阅读稿，请勿直接编辑。</p>
  <p>A4 印刷稿：<a href="pdf/%(vid)s-%(short)s.pdf">%(vid)s-%(short)s.pdf</a>　·　<a href="index.html">回到全书目录</a></p>
</div>
</article>
</div>
%(js)s
</body>
</html>
""" % {
        "css": CSS, "series": series, "short": short, "sub": sub, "title": title, "vid": vid,
        "no": "0%d" % (sorted(VOLUMES).index(vid) + 1),
        "chapters": chapters, "words": format(words, ","),
        "version": VERSION,
        "cover": cover_block("%s　/　VOL.0%d" % (series, sorted(VOLUMES).index(vid) + 1),
                             short, sub, "%d 章 · %s 字 · 程序员的进阶书 五册本" % (chapters, format(words, ","))),
        "theme": THEME_INIT,
        "nav": nav, "body": "\n".join(articles), "js": NAV_JS,
    }
    os.makedirs(OUTPUT, exist_ok=True)
    out = os.path.join(OUTPUT, "%s-%s.html" % (vid, title.split("：")[0]))
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    # 书签数据：章级大纲 + 目录页码（outline.py 合并后写进 PDF 大纲）
    items = [[1, "%s · %s" % (series, short), 0]]
    for level, text, anchor in toc:
        if level != 1:
            continue
        items.append([2, re.sub(r"<[^>]+>", "", text).strip(), pagemap.get(anchor, 1)])
    dump_outline("v%s" % vid[1:], base=os.path.basename(out).replace(".html", ""), items=items)

    cover_dir = os.path.join(OUTPUT, "covers")
    os.makedirs(cover_dir, exist_ok=True)
    with open(os.path.join(cover_dir, "text-%s.html" % vid), "w", encoding="utf-8") as fh:
        fh.write(cover_page_html(vid, "%s　/　VOL.0%d" % (series, sorted(VOLUMES).index(vid) + 1),
                                 short, sub, "%d 章 · %s 字" % (chapters, format(words, ","))))
    print("已生成 %s（%d 篇，%d 条目）" % (os.path.relpath(out, ROOT), len(files), len(toc)))
    return out


def build_combined():
    """五册合订本：连续页码的总目录 + 各册扉页 + 全部正文。"""
    pagemap = load_pagemap("all")
    outline_items = [[1, "程序员的进阶书", 0]]
    chapters = words = 0
    items, parts = [], []
    for vid in sorted(VOLUMES):
        rendered = render_volume(vid)
        if not rendered:
            continue
        articles, toc, _ = rendered
        title, series = VOLUMES[vid]
        parts.append('<section class="vol-title"><div class="series">%s</div><h1>%s</h1></section>'
                     % (series, title))
        parts.extend(articles)
        c, w = vol_stats(vid)
        chapters += c
        words += w
        items.append('<li class="vol">%s　%s</li>' % (series, title.split("：")[0]))
        first_ch_page = None
        for level, text, anchor in toc:
            if level != 1:
                continue
            key = "%s#%s" % (vid, anchor)
            plain = re.sub(r"<[^>]+>", "", text).strip()
            if key in pagemap and first_ch_page is None:
                first_ch_page = pagemap[key]
                outline_items.append([2, "%s · %s" % (series, title.split("：")[0]),
                                      max(1, first_ch_page - 1)])
            outline_items.append([3, plain, pagemap.get(key, first_ch_page or 1)])
            pg = ('<span class="dots"></span><span class="pg">%d</span>' % pagemap[key]
                  if key in pagemap else "")
            items.append('<li class="ch"><a href="#%s">%s</a>%s</li>' % (anchor, text, pg))

    cover_vols = "".join('<li><b>%s</b>%s</li>' % (VOLUMES[v][1], VOLUMES[v][0])
                         for v in sorted(VOLUMES))
    cover_vols_pairs = [(VOLUMES[v][1], VOLUMES[v][0]) for v in sorted(VOLUMES)]
    nav = """<aside class="toc all">
<div class="side-head">
  <div class="side-top">
    <a class="backlink" href="index.html">← 全书目录</a>
    <span class="side-tools">
      <button class="toc-toggle" type="button">目录</button>
      <button class="theme-toggle" type="button" aria-label="切换深色 / 浅色">◐</button>
    </span>
  </div>
  <div class="bk">程序员的进阶书<small>全五册 · %d 章 · %s 字 · kimmking 著</small></div>
</div>
<ol class="chaps">%s</ol>
<div class="side-foot">合订本 · 连续页码<a href="pdf/全书合订本.pdf">下载 A4 印刷稿</a></div>
</aside>""" % (chapters, format(words, ","), "".join(items))

    page = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>程序员的进阶书 · 全五册合订本</title>
<meta name="author" content="kimmking">
<style>%(css)s</style>
%(theme)s
</head>
<body>
<div id="bar"></div>
<div class="shell">
<header class="cover">
  %(cover)s
</header>
%(nav)s
<article>
%(body)s
<div class="footer">
  <p>全五册合订本 · 作者 kimmking · %(version)s　·　构建：tools/build.py · 本文件为自动生成的阅读稿，请勿直接编辑。</p>
  <p>A4 印刷稿：<a href="pdf/全书合订本.pdf">全书合订本.pdf</a>　·　<a href="index.html">回到全书目录</a></p>
</div>
</article>
</div>
%(js)s
</body>
</html>
""" % {"css": CSS, "nav": nav, "body": "\n".join(parts), "theme": THEME_INIT, "version": VERSION,
       "cover": cover_block("全五册　/　COMPLETE EDITION", "程序员的进阶书",
                            "五册合订本 · 认知 → 工程 → 组织 → 决策 → 成长",
                            "%d 章 · %s 字 · 连续页码" % (chapters, format(words, ",")),
                            cover_vols),
       "js": NAV_JS}
    os.makedirs(OUTPUT, exist_ok=True)
    out = os.path.join(OUTPUT, "全书合订本.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    dump_outline("all", base="全书合订本", items=outline_items)

    cover_dir = os.path.join(OUTPUT, "covers")
    os.makedirs(cover_dir, exist_ok=True)
    with open(os.path.join(cover_dir, "text-all.html"), "w", encoding="utf-8") as fh:
        fh.write(cover_page_html("all", "全五册　/　COMPLETE EDITION", "程序员的进阶书",
                                 "五册合订本 · 认知 → 工程 → 组织 → 决策 → 成长",
                                 "%d 章 · %s 字 · 连续页码" % (chapters, format(words, ",")),
                                 cover_vols_pairs))
    print("已生成 %s（5 册，%d 个章级条目）" % (os.path.relpath(out, ROOT), chapters))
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
