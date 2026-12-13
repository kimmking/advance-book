#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成站点首页 output/site.html（部署后即 kimmking.cn/advance-book 的 index.html）。

数字全部现场复算：字数按 docs/07 口径（剔 <svg> 块与空白字符），
章数按 h1 是否为「第 N 章」，页数从 output/pdf/*.pdf 读。
"""

import os
import re
import sys

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import AUTHOR, VERSION   # 作者与版本只在 build.py 里定义一次
OUTPUT = os.path.join(ROOT, "output")
MANUSCRIPT = os.path.join(ROOT, "manuscript")

VOLS = [
    ("v1", "第一册", "行业定位", "认清社会、行业、职业与自我",
     "四个坐标相乘，决定你值多少", ["社会", "行业", "职业", "自我"]),
    ("v2", "第二册", "工程难题", "软件为什么难做，怎样才算做好",
     "标准、产出、需求三层叠加，才是难题的全貌", ["标准缺失", "产出差异", "需求随意"]),
    ("v3", "第三册", "团队困境", "从写代码到带团队",
     "角色、招人、梯队、绩效、沟通、汇报", ["一线", "中层", "总监"]),
    ("v4", "第四册", "设计悖论", "架构决策与系统演进",
     "设计不是图纸，是一组被记录下来的技术抉择和它的代价", ["取舍", "记录", "演进"]),
    ("v5", "第五册", "其他讨论", "学习、影响力与长期主义",
     "学习的五个层次、知识的闭环、十年尺度上的复利", ["学", "输出", "复利"]),
]


def words_of(vol):
    s = 0
    d = os.path.join(MANUSCRIPT, vol)
    for f in sorted(os.listdir(d)):
        if not f.endswith(".md"):
            continue
        t = open(os.path.join(d, f), encoding="utf-8").read()
        s += len(re.sub(r"\s", "", re.sub(r"<svg[\s\S]*?</svg>", "", t)))
    return s


def chapters_of(vol):
    d = os.path.join(MANUSCRIPT, vol)
    n = 0
    for f in sorted(os.listdir(d)):
        if not f.endswith(".md"):
            continue
        h = re.search(r"^#\s+(.+)$", open(os.path.join(d, f), encoding="utf-8").read(), re.M)
        if h and re.match(r"第\s*\d+\s*章", h.group(1)):
            n += 1
    return n


def counts():
    svg = table = 0
    for v, _ in [(x[0], x) for x in VOLS]:
        for f in os.listdir(os.path.join(MANUSCRIPT, v)):
            if f.endswith(".md"):
                t = open(os.path.join(MANUSCRIPT, v, f), encoding="utf-8").read()
                svg += t.count("<svg")
                # 表数 = 分隔行（|---|）的个数，不是表格行数
                table += len(re.findall(r"^\|[-: |]+\|\s*$", t, re.M))
    return svg, table


def pages(base):
    p = os.path.join(OUTPUT, "pdf", base + ".pdf")
    return pymupdf.open(p).page_count if os.path.exists(p) else 0


CSS = """
:root{--paper:#fbf8f1;--card:#fffdf8;--ink:#2b2721;--soft:#5c5546;--mute:#8c8474;
  --rule:#e3dac6;--accent:#1d6f66;--accent2:#a8722c;
  --serif:"Songti SC","Source Han Serif SC",Georgia,serif;
  --sans:"PingFang SC","Hiragino Sans GB",system-ui,sans-serif;
  --mono:"SF Mono",Menlo,monospace}
html[data-theme="dark"]{
  --paper:#15161a; --card:#1c1e23; --ink:#e7e3d9; --soft:#b4aea1; --mute:#8b8578;
  --rule:#33363d; --accent:#c9a05a; --accent2:#c9a05a;
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--paper);color:var(--ink);font-family:var(--sans);
  -webkit-font-smoothing:antialiased;
  background-image:radial-gradient(900px 420px at 82% -8%,rgba(29,111,102,.07),transparent 60%)}
.wrap{max-width:1080px;margin:0 auto;padding:76px 32px 88px}
.cover{padding:34px 0 46px;text-align:center;border-bottom:2px solid var(--rule)}
.cover .kicker{font-family:var(--mono);font-size:12px;letter-spacing:.34em;color:var(--accent)}
.cover h1{font-family:var(--serif);font-size:clamp(40px,6vw,72px);line-height:1.14;
  letter-spacing:.03em;margin:26px 0 0;font-weight:700}
.cover .sub{margin-top:22px;font-size:17px;color:var(--soft);letter-spacing:.05em}
.cover .meta{margin-top:14px;font-family:var(--mono);font-size:12px;letter-spacing:.14em;
  color:var(--mute)}
.cover .byline{margin-top:16px;font-size:13.5px;letter-spacing:.2em;color:var(--soft)}
.lead{margin:44px auto 0;max-width:720px;font-size:16.5px;line-height:2.0;color:var(--soft);
  text-align:center}
.stats{display:flex;flex-wrap:wrap;gap:0 44px;margin-top:38px;padding:22px 0;
  border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
.stats div{min-width:96px}
.stats b{display:block;font-family:var(--serif);font-size:30px;letter-spacing:.02em}
.stats span{display:block;margin-top:6px;font-size:12px;letter-spacing:.18em;color:var(--mute);
  font-family:var(--mono)}
h2{font-family:var(--serif);font-size:23px;letter-spacing:.06em;margin:64px 0 0;
  padding-bottom:12px;border-bottom:1px solid var(--rule);font-weight:700}
h2 em{font-style:normal;float:right;font-family:var(--mono);font-size:11.5px;
  letter-spacing:.2em;color:var(--mute);padding-top:12px}
.wall{display:grid;grid-template-columns:repeat(6,1fr);gap:16px;margin-top:26px}
.wall a{display:block;text-decoration:none}
.wall img{width:100%;display:block;border-radius:2px;
  box-shadow:0 12px 26px rgba(38,32,22,.22);transition:transform .22s,box-shadow .22s}
.wall a:hover img{transform:translateY(-4px);box-shadow:0 18px 34px rgba(38,32,22,.28)}
.vols{margin-top:8px}
.vol{display:grid;grid-template-columns:120px 1fr auto;gap:26px;align-items:start;
  padding:26px 0;border-bottom:1px solid var(--rule)}
.vol .no{font-family:var(--mono);font-size:12px;letter-spacing:.2em;color:var(--accent);
  padding-top:7px}
.vol .no b{display:block;font-family:var(--serif);font-size:16px;letter-spacing:.05em;
  color:var(--ink);margin-top:10px}
.vol h3{font-family:var(--serif);font-size:25px;letter-spacing:.04em;font-weight:700}
.vol p{margin-top:10px;font-size:14.5px;line-height:1.95;color:var(--soft);max-width:600px}
.vol .tags{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap}
.vol .tags i{font-style:normal;font-size:11.5px;letter-spacing:.1em;color:var(--accent);
  border:1px solid rgba(29,111,102,.32);border-radius:2px;padding:3px 8px}
.vol .meta{margin-top:14px;font-family:var(--mono);font-size:11.5px;letter-spacing:.14em;
  color:var(--mute)}
.acts{display:flex;flex-direction:column;gap:9px;align-items:stretch;padding-top:4px}
.acts a{display:block;text-align:center;text-decoration:none;font-size:13px;
  letter-spacing:.12em;padding:10px 18px;border:1px solid var(--ink);color:var(--ink);
  border-radius:2px;transition:.18s;white-space:nowrap}
.acts a:hover{background:var(--ink);color:var(--paper)}
.acts a.k{background:var(--accent);border-color:var(--accent);color:#fff}
html[data-theme="dark"] .acts a.k{color:#15161a}   /* 深色下主按钮是金底，白字对比不足 */
.acts a.k:hover{background:#155a53;border-color:#155a53}
html[data-theme="dark"] .acts a.k:hover{background:#b08c4a;border-color:#b08c4a}
.all{margin-top:34px;padding:30px 32px;background:var(--card);border:1px solid var(--rule);
  border-radius:3px;display:flex;gap:26px;align-items:center;flex-wrap:wrap}
.all .t{flex:1;min-width:260px}
.all b{font-family:var(--serif);font-size:21px;letter-spacing:.04em}
.all p{margin-top:10px;font-size:14px;line-height:1.9;color:var(--soft)}
.all .acts{flex-direction:row}
footer{margin-top:70px;padding-top:24px;border-top:1px solid var(--rule);
  font-size:12.5px;line-height:2.1;color:var(--mute)}
footer a{color:var(--accent);text-decoration:none}
@media (max-width:880px){
  .wrap{padding:52px 20px 64px}h1{font-size:42px}
  .wall{grid-template-columns:repeat(3,1fr)}
  .vol{grid-template-columns:1fr;gap:14px}
  .vol .no{padding-top:0}.vol .no b{display:inline;margin-left:10px}
  .acts{flex-direction:row}.all .acts{flex-direction:column;width:100%}
}
"""


def main():
    vols = []
    tw = tc = 0
    for vid, no, name, sub, line, tags in VOLS:
        w = words_of(vid)
        c = chapters_of(vid)
        tw += w
        tc += c
        pg = pages("%s-%s" % (vid, name))
        vols.append(
            '<div class="vol"><div class="no">%s<b>%s 章</b></div>'
            '<div><h3>%s</h3><p>%s。%s</p><div class="tags">%s</div>'
            '<div class="meta">%s 字 · %s 页</div></div>'
            '<div class="acts"><a class="k" href="%s-%s.html">开始阅读</a>'
            '<a href="pdf/%s-%s.pdf">下载 PDF</a></div></div>'
            % (no, c, name, sub, line,
               "".join("<i>%s</i>" % t for t in tags),
               format(w, ","), pg or "—", vid, name, vid, name))
    svg, table = counts()
    total_pages = pages("全书合订本")

    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>程序员的进阶书 · 五册本</title>
<meta name="description" content="56 章、%.2f 万字，写给已经会写代码、但还没想明白自己在哪里、在做什么、和谁一起做、该怎么做决定的中国程序员。">
<style>%s</style>
<script>(function(){try{var t=localStorage.getItem('ab-theme');
if(!t)t=window.matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';
if(t==='dark')document.documentElement.setAttribute('data-theme','dark');}catch(e){}})();</script>
</head>
<body><div class="wrap">
<div class="topbar"><button class="theme-toggle" type="button" aria-label="切换深色 / 浅色">◐</button></div>
<header class="cover">
  <div class="kicker">PROGRAMMER'S ADVANCEMENT　·　2026</div>
  <h1>程序员的进阶书</h1>
  <div class="sub">五册本　·　认知 → 工程 → 组织 → 决策 → 成长</div>
  <div class="meta">5 册 · %d 章 · %.2f 万字 · %d 张手绘 SVG · %d 张表 · 合订本 %s 页</div>
  <div class="byline">%s　著　·　%s</div>
</header>
<p class="lead">写给已经会写代码，但还没想明白自己在哪里、在做什么、和谁一起做、该怎么做决定的中国程序员。
全书不教语法，只处理四类问题：你值多少、软件为什么难做、人怎么带、方案怎么选。</p>

<h2>五册<em>FIVE VOLUMES</em></h2>
<div class="vols">%s</div>

<div class="all"><div class="t"><b>全五册合订本</b>
<p>五册合一，连续页码，共 %s 页（含封面）。适合通读与检索；单册适合按主题精读。</p></div>
<div class="acts"><a class="k" href="全书合订本.html">整本阅读</a>
<a href="pdf/全书合订本.pdf">下载 PDF</a>
<a href="covers.html">封面一览</a></div></div>

<footer>本站由 <code>tools/build.py</code> 从 Markdown 生成静态页面，PDF 经 Chrome 打印并回填目录页码。<br>
单册 PDF 各自从第 1 页起算，合订本为连续页码；每份 PDF 首页为封面页，不计入页码。<br>
© 2026 %s　·　%s　·　<a href="covers.html">封面设计</a>　·　<a href="https://kimmking.cn">kimmking.cn</a></footer>
</div>
<script>(function(){
  var b=document.querySelector('.theme-toggle'), root=document.documentElement;
  function paint(){var d=root.getAttribute('data-theme')==='dark';
    b.textContent=d?'☀':'☾'; b.title=d?'切到浅色':'切到深色';}
  b.addEventListener('click',function(){var d=root.getAttribute('data-theme')==='dark';
    if(d){root.removeAttribute('data-theme');}else{root.setAttribute('data-theme','dark');}
    try{localStorage.setItem('ab-theme',d?'light':'dark');}catch(e){} paint();});
  paint();
})();</script>
</body></html>
""" % (tw / 10000.0, CSS, tc, tw / 10000.0, svg, table,
       format(total_pages, ",") if total_pages else "—",
       AUTHOR, VERSION,                      # 封面署名
       "".join(vols),
       AUTHOR, VERSION,                      # 页脚
       format(total_pages, ",") if total_pages else "—")

    out = os.path.join(OUTPUT, "site.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("已生成 %s（%d 章 / %s 字 / %d 图 / %d 表 / 合订本 %d 页）"
          % (os.path.relpath(out, ROOT), tc, format(tw, ","), svg, table, total_pages))


if __name__ == "__main__":
    main()
