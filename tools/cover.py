#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成六张封面（五册 + 合订本）的 HTML：A4 比例 1240×1754，供截图与 PDF 封面页复用。

用法：
    python3 tools/cover.py            # 写 design/covers/*.html
    python3 tools/cover.py v3         # 只生成第三册
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "design", "covers")

# 每册一个主色，五册连起来是"青 → 蓝 → 紫 → 金 → 绿"的色相推进；
# 合订本用青金双色，与全书海报同源。
BOOKS = {
    "v1": dict(no="01", tag="VOL.01", bigno="01", vol="第一册", name="行业定位", accent="#3AD6C4", accent2="#1E8F84",
               sub="认清社会、行业、职业与自我",
               q="我在哪里，我值多少",
               lines=["社会、行业、职业、自我，四个坐标相乘决定你值多少。",
                      "先把位置认清，再谈努力；否则越努力，越是在错的地方。"],
               mark="axes"),
    "v2": dict(no="02", tag="VOL.02", bigno="02", vol="第二册", name="工程难题", accent="#5B9BF3", accent2="#2F5FA8",
               sub="软件为什么难做，怎样才算做好",
               q="为什么总是延期、失控、返工",
               lines=["标准缺失、产出差异、需求随意——软件为什么天然难以控制。",
                      "在不可精确的行业里，把可控性一点一点挣回来。"],
               mark="layers"),
    "v3": dict(no="03", tag="VOL.03", bigno="03", vol="第三册", name="团队困境", accent="#A78BFA", accent2="#6D4FC4",
               sub="从写代码到带团队",
               q="人怎么带、活怎么分、绩效怎么定",
               lines=["从个人贡献者，到一线 leader，到总监。",
                      "角色、目标、招人、梯队、扩张、绩效、沟通、汇报。"],
               mark="team"),
    "v4": dict(no="04", tag="VOL.04", bigno="04", vol="第四册", name="设计悖论", accent="#E6B75F", accent2="#9A7429",
               sub="架构决策与系统演进",
               q="方案怎么想、技术怎么选、系统怎么老",
               lines=["设计不是图纸，是一组被记录下来的技术抉择，以及它的代价。",
                      "没有最优，只有代价；代价要写下来，才不会消失在解释里。"],
               mark="balance"),
    "v5": dict(no="05", tag="VOL.05", bigno="05", vol="第五册", name="其他讨论", accent="#7BD389", accent2="#3E8C4C",
               sub="学习、影响力与长期主义",
               q="怎么学、怎么被看见、怎么走得远",
               lines=["三类问题与两种复杂性作为总纲。",
                      "学习的五个层次、知识的闭环、输出与影响力，以及十年尺度上的复利。"],
               mark="curve"),
}

ALL = dict(no="00", tag="COMPLETE EDITION", bigno="全", vol="全五册", name="程序员的进阶书", accent="#3AD6C4", accent2="#E6B75F",
           sub="认知 → 工程 → 组织 → 决策 → 成长",
           q="56 章 · 26.82 万字 · 63 张手绘 SVG · 96 张表",
           lines=["写给已经会写代码，但还没想明白自己在哪里、在做什么、",
                  "和谁一起做、该怎么做决定的中国程序员。"],
           mark="ascend")

CSS = """
:root{--ink:#F2F6FD;--ink2:#AFBFD4;--ink3:#7F93AC;--line:rgba(130,180,210,.22);
  --serif:"Songti SC","Source Han Serif SC","Noto Serif SC",Georgia,serif;
  --sans:"PingFang SC","Hiragino Sans GB","Noto Sans SC",system-ui,sans-serif;
  --mono:"SF Mono",Menlo,Consolas,monospace;
  --accent:%(accent)s;--accent2:%(accent2)s}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#05080D;overflow:hidden}
.cover{position:relative;width:1240px;height:1754px;overflow:hidden;color:var(--ink);
  font-family:var(--sans);
  background:
    radial-gradient(760px 620px at 84% 4%, %(glow)s, transparent 64%),
    radial-gradient(700px 560px at 6% 96%, %(glow2)s, transparent 62%),
    linear-gradient(168deg,#060A11 0%,#0C1524 54%,#080E18 100%)}
.grid{position:absolute;inset:0;
  background-image:
    linear-gradient(to right, rgba(126,178,206,.05) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(126,178,206,.05) 1px, transparent 1px),
    linear-gradient(to right, rgba(126,178,206,.075) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(126,178,206,.075) 1px, transparent 1px);
  background-size:22px 22px,22px 22px,110px 110px,110px 110px;
  -webkit-mask-image:radial-gradient(120% 88% at 78% 6%, rgba(0,0,0,.9), rgba(0,0,0,.28) 62%, rgba(0,0,0,.8));
          mask-image:radial-gradient(120% 88% at 78% 6%, rgba(0,0,0,.9), rgba(0,0,0,.28) 62%, rgba(0,0,0,.8))}
.sheen{position:absolute;inset:0;opacity:.7;
  background:linear-gradient(118deg,transparent 32%,rgba(255,255,255,.035) 46%,transparent 60%)}
.band{position:absolute;left:0;top:0;width:100%;height:6px;display:flex}
.band i{flex:1}
.band .a{background:linear-gradient(90deg,var(--accent),var(--accent2))}
.band .b{background:linear-gradient(90deg,var(--accent2),rgba(255,255,255,.35))}
.corner{position:absolute;width:34px;height:34px;opacity:.75}
.corner::before,.corner::after{content:"";position:absolute;background:var(--accent)}
.corner::before{width:34px;height:1px}.corner::after{width:1px;height:34px}
.c-tl{left:52px;top:52px}.c-tl::before{top:0;left:0}.c-tl::after{top:0;left:0}
.c-br{right:52px;bottom:52px}.c-br::before{bottom:0;right:0}.c-br::after{bottom:0;right:0}

.inner{position:absolute;inset:74px 86px 78px 86px;display:flex;flex-direction:column}
.top{display:flex;align-items:flex-start;justify-content:space-between}
.eyebrow{font-family:var(--mono);font-size:15px;letter-spacing:.34em;color:var(--accent)}
.eyebrow b{color:rgba(255,255,255,.55);font-weight:400}
.bigno{font-family:var(--mono);font-weight:700;font-size:176px;line-height:.74;
  letter-spacing:-.05em;color:transparent;
  -webkit-text-stroke:2.6px var(--accent);opacity:.24;margin:-10px -2px 0 0}
.bigno.zh{font-family:var(--serif);font-size:150px;-webkit-text-stroke:2.2px var(--accent)}

.mark{flex:1;display:flex;align-items:center;justify-content:center;padding:34px 0 26px;min-height:430px}
.mark svg{width:94%;height:auto}

.title{margin-top:118px;font-family:var(--serif);font-weight:700;font-size:100px;
  line-height:1.12;letter-spacing:.03em;color:#FAFCFF;
  text-shadow:0 0 48px %(glow)s}
.sub{margin-top:22px;font-size:27px;letter-spacing:.06em;color:var(--ink2);font-weight:400}
.q{margin-top:14px;font-family:var(--mono);font-size:17px;letter-spacing:.14em;color:var(--accent)}
.rule{margin:30px 0 0;height:1px;background:linear-gradient(90deg,var(--accent),var(--line) 42%,transparent)}
.lines{margin-top:26px}
.lines p{font-size:21px;line-height:2.0;color:var(--ink2);letter-spacing:.01em}

.foot{margin-top:auto;padding-top:26px;border-top:1px solid var(--line);
  display:flex;align-items:flex-end;justify-content:space-between}
.series{font-family:var(--serif);font-size:21px;letter-spacing:.10em;color:rgba(255,255,255,.8)}
.series i{font-style:normal;color:var(--ink3);font-family:var(--mono);font-size:13px;
  letter-spacing:.26em;display:block;margin-bottom:8px}
.dots{display:flex;gap:9px;align-items:center}
.dots s{width:26px;height:3px;background:rgba(255,255,255,.16);text-decoration:none;display:block}
.dots s.on{background:var(--accent);box-shadow:0 0 12px %(glow)s}
.year{font-family:var(--mono);font-size:13px;letter-spacing:.2em;color:var(--ink3)}
"""

MARKS = {
    # 四个坐标：一横一竖 + 四个点
    "axes": """<svg width="760" height="470" viewBox="0 0 760 470" fill="none">
      <g stroke="var(--accent)" stroke-opacity=".55">
        <path d="M380 30 V440 M40 235 H720" stroke-width="1"/>
      </g>
      <g fill="var(--accent)">
        <circle cx="380" cy="128" r="7"/><circle cx="380" cy="342" r="7"/>
        <circle cx="252" cy="235" r="7"/><circle cx="508" cy="235" r="7"/>
      </g>
      <g fill="none" stroke="var(--accent)" stroke-opacity=".28">
        <circle cx="380" cy="235" r="150" stroke-dasharray="3 6"/>
        <circle cx="380" cy="235" r="86"/>
      </g>
      <g font-family="PingFang SC,sans-serif" font-size="17" fill="#AFBFD4">
        <text x="392" y="120">社会</text><text x="392" y="356">自我</text>
        <text x="196" y="228" text-anchor="end">行业</text><text x="520" y="228">职业</text>
      </g>
    </svg>""",
    # 分层：四个堆叠的方块
    "layers": """<svg width="760" height="470" viewBox="0 0 760 470" fill="none">
      <g stroke="var(--accent)" stroke-opacity=".6">
        <path d="M380 66 L654 196 L380 326 L106 196 Z" stroke-width="1.2"/>
        <path d="M380 130 L654 260 L380 390 L106 260 Z" stroke-width="1.1" stroke-opacity=".45"/>
        <path d="M380 194 L654 324 L380 454 L106 324 Z" stroke-width="1" stroke-opacity=".42"/>
      </g>
      <g fill="var(--accent)" fill-opacity=".10">
        <path d="M380 66 L654 196 L380 326 L106 196 Z"/>
      </g>
      <g fill="var(--accent)">
        <circle cx="380" cy="66" r="6"/><circle cx="380" cy="130" r="5" opacity=".8"/>
        <circle cx="380" cy="194" r="4" opacity=".6"/>
      </g>
    </svg>""",
    # 梯队：五个节点组成的三角
    "team": """<svg width="760" height="470" viewBox="0 0 760 470" fill="none">
      <g stroke="var(--accent)" stroke-opacity=".45">
        <path d="M380 70 L168 372 M380 70 L592 372 M168 372 H592" stroke-width="1"/>
        <path d="M380 70 L274 221 M380 70 L486 221 M168 372 L274 221 M592 372 L486 221 M274 221 H486" stroke-opacity=".22"/>
      </g>
      <g fill="var(--accent)">
        <circle cx="380" cy="70" r="9"/><circle cx="274" cy="221" r="6"/><circle cx="486" cy="221" r="6"/>
        <circle cx="168" cy="372" r="5" opacity=".8"/><circle cx="380" cy="372" r="5" opacity=".8"/>
        <circle cx="592" cy="372" r="5" opacity=".8"/>
      </g>
      <g font-family="PingFang SC,sans-serif" font-size="16" fill="#AFBFD4">
        <text x="380" y="46" text-anchor="middle">总监</text>
        <text x="380" y="418" text-anchor="middle">一线 leader / 个人贡献者</text>
      </g>
    </svg>""",
    # 取舍：两条交叉的对角线 + 支点
    "balance": """<svg width="760" height="470" viewBox="0 0 760 470" fill="none">
      <g stroke="var(--accent)" stroke-opacity=".5">
        <path d="M120 372 L640 98" stroke-width="1.2"/>
        <path d="M120 98 L640 372" stroke-width="1.2"/>
      </g>
      <g stroke="var(--accent)" stroke-opacity=".22">
        <path d="M380 60 V410" stroke-dasharray="4 8"/>
        <circle cx="380" cy="235" r="120" stroke-dasharray="2 7"/>
      </g>
      <g fill="var(--accent)">
        <circle cx="380" cy="235" r="10"/>
        <circle cx="120" cy="372" r="6"/><circle cx="640" cy="98" r="6"/>
      </g>
      <g font-family="PingFang SC,sans-serif" font-size="17" fill="#AFBFD4">
        <text x="132" y="400">快</text><text x="596" y="86">以后能改</text>
      </g>
    </svg>""",
    # 复利：上升曲线 + 刻度
    "curve": """<svg width="760" height="470" viewBox="0 0 760 470" fill="none">
      <g stroke="var(--accent)" stroke-opacity=".18">
        <path d="M80 60 V400 H700" stroke-width="1"/>
        <path d="M80 330 H700 M80 260 H700 M80 190 H700 M80 120 H700" stroke-dasharray="2 8"/>
      </g>
      <path d="M80 386 C260 380 360 340 450 262 C540 184 600 122 690 74"
            stroke="var(--accent)" stroke-width="2.2" fill="none"/>
      <path d="M80 386 C260 380 360 340 450 262 C540 184 600 122 690 74 L690 400 L80 400 Z"
            fill="var(--accent)" fill-opacity=".08"/>
      <g fill="var(--accent)">
        <circle cx="450" cy="262" r="6"/><circle cx="690" cy="74" r="7"/>
      </g>
      <g font-family="PingFang SC,sans-serif" font-size="16" fill="#AFBFD4">
        <text x="80" y="428">第 1 年</text><text x="662" y="428">第 10 年</text>
      </g>
    </svg>""",
    # 合订本：五级台阶
    "ascend": """<svg width="820" height="470" viewBox="0 0 820 470" fill="none">
      <g stroke="var(--accent)" stroke-opacity=".42">
        <path d="M80 400 H200 V330 H320 V260 H440 V190 H560 V120 H680" stroke-width="1.2"/>
      </g>
      <g fill="var(--accent2)" fill-opacity=".10">
        <path d="M80 400 H200 V330 H320 V260 H440 V190 H560 V120 H680 V400 Z"/>
      </g>
      <g fill="var(--accent)">
        <circle cx="200" cy="330" r="6"/><circle cx="320" cy="260" r="6"/>
        <circle cx="440" cy="190" r="6"/><circle cx="560" cy="120" r="6"/>
        <circle cx="680" cy="120" r="7"/>
      </g>
      <g font-family="PingFang SC,sans-serif" font-size="15" fill="#AFBFD4" text-anchor="middle">
        <text x="200" y="356">位置</text><text x="320" y="286">工程</text>
        <text x="440" y="216">组织</text><text x="560" y="146">决策</text><text x="680" y="146">成长</text>
      </g>
    </svg>""",
}


def cover(vid, data):
    # 合订本：五点全亮；单册：对应册亮
    if data["no"] == "00":
        dots = "".join('<s class="on"></s>' for _ in range(5))
    else:
        k = int(data["no"])
        dots = "".join('<s class="on"></s>' if i == k else "<s></s>" for i in range(1, 6))

    # SVG 的 presentation attribute 不支持 var()，这里直接把主色写字面值。
    # 先替换 accent2，再替换 accent（accent 是 accent2 的子串）。
    mark = MARKS[data["mark"]]
    mark = mark.replace("var(--accent2)", data["accent2"]).replace("var(--accent)", data["accent"])

    glow = "rgba(58,214,196,.13)" if data["no"] == "00" else "rgba(120,190,220,.13)"
    glow2 = "rgba(230,183,95,.10)"
    # CSS 里大量裸 %（渐变/尺寸），不走 %-format，直接字面替换，避免转义地狱
    css = CSS
    for _k, _v in (("%(accent)s", data["accent"]), ("%(accent2)s", data["accent2"]),
                   ("%(glow)s", glow), ("%(glow2)s", glow2)):
        css = css.replace(_k, _v)

    body = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>%(name)s · 封面</title>
<style>__CSS__</style></head>
<body><div class="cover">
  <div class="grid"></div><div class="sheen"></div>
  <div class="band"><i class="a"></i><i class="b"></i></div>
  <div class="corner c-tl"></div><div class="corner c-br"></div>
  <div class="inner">
    <div class="top">
      <div>
        <div class="eyebrow">%(vol)s<b>　/　%(tag)s</b></div>
      </div>
      <div class="bigno">%(bigno)s</div>
    </div>
    <div class="title">%(name)s</div>
    <div class="sub">%(sub)s</div>
    <div class="q">%(q)s</div>
    <div class="mark">%(mark)s</div>
    <div class="rule"></div>
    <div class="lines">%(lines)s</div>
    <div class="foot">
      <div class="series"><i>PROGRAMMER'S ADVANCEMENT</i>程序员的进阶书 · 五册本</div>
      <div class="dots">%(dots)s</div>
      <div class="year">2026</div>
    </div>
  </div>
</div></body></html>
"""
    lines = "".join("<p>%s</p>" % s for s in data["lines"])
    # 先渲染模板（此时只含 HTML 的占位符），再把 CSS 贴回去，避免 CSS 里的裸 % 参与格式化
    return (body % dict(data, mark=mark, dots=dots, lines=lines)).replace("__CSS__", css)


DESIGN = {
    "axes": ("四向坐标", "社会 / 行业 / 职业 / 自我四条轴交于一点，位置由四个坐标相乘得出。"),
    "layers": ("分层剖面", "三层等高线，抽象出「标准—产出—需求」叠起来才是软件难题的全貌。"),
    "team": ("梯队三角", "一个总监顶点、两个组长、三个一线，把第三册的层级结构画成形。"),
    "balance": ("取舍支点", "两条对角线交叉成一个支点：没有最优，只有代价，代价要写下来。"),
    "curve": ("复利曲线", "第一年到第十年，前期几乎不动，后期陡起——长期主义的价格。"),
    "ascend": ("五级台阶", "位置 → 工程 → 组织 → 决策 → 成长，五册就是五级台阶。"),
}

GALLERY_CSS = """
:root{--bg:#070B12;--ink:#EDF3FB;--ink2:#A9B9CD;--ink3:#7286A0}
*{box-sizing:border-box;margin:0;padding:0}
body{background:radial-gradient(900px 600px at 80% -6%,rgba(58,214,196,.10),transparent 62%),#070B12;
  color:var(--ink);font-family:"PingFang SC","Hiragino Sans GB",system-ui,sans-serif;padding:64px 40px 96px}
.wrap{max-width:1180px;margin:0 auto}
h1{font-family:"Songti SC",Georgia,serif;font-size:40px;letter-spacing:.06em;font-weight:700}
.lead{margin-top:14px;color:#A9B9CD;font-size:15.5px;line-height:1.9}
.lead code{font-family:"SF Mono",Menlo,monospace;font-size:13px;color:#3AD6C4}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:34px 30px;margin-top:48px}
@media (max-width:980px){.grid{grid-template-columns:repeat(2,1fr)}}
@media (max-width:640px){body{padding:36px 18px 64px}.grid{grid-template-columns:1fr}}
.card{display:block;text-decoration:none;color:inherit}
.card img{width:100%;display:block;border-radius:3px;
  box-shadow:0 18px 44px rgba(0,0,0,.55),0 0 0 1px rgba(140,175,205,.16);transition:transform .25s,box-shadow .25s}
.card:hover img{transform:translateY(-4px);box-shadow:0 26px 60px rgba(0,0,0,.62),0 0 0 1px rgba(58,214,196,.5)}
.meta{margin-top:16px}
.meta b{display:block;font-size:17px;letter-spacing:.03em;font-weight:600}
.meta span{display:block;margin-top:6px;font-size:12.5px;color:#7286A0;font-family:"SF Mono",Menlo,monospace;letter-spacing:.12em}
.meta p{margin-top:10px;font-size:13.5px;line-height:1.85;color:#A9B9CD}
.meta em{font-style:normal;color:#3AD6C4}
.foot{margin-top:64px;padding-top:22px;border-top:1px solid rgba(130,180,210,.18);
  font-size:13px;color:#7286A0;line-height:2}
.foot a{color:#8FB4D8;text-decoration:none}
"""


def gallery():
    """把六张封面排成一面墙，供站点 /covers.html 使用。"""
    cards = []
    for vid, data in list(BOOKS.items()) + [("all", ALL)]:
        title = "全五册合订本" if vid == "all" else "%s　%s" % (data["vol"], data["name"])
        name, desc = DESIGN[data["mark"]]
        cards.append(
            '<a class="card" href="covers/%s.html"><img src="covers/%s.jpg" alt="%s"><div class="meta">'
            '<b>%s</b><span>%s　·　%s</span><p><em>%s</em>　%s</p></div></a>'
            % (vid, vid, data["name"], title, data["tag"], name, name, desc))
    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>封面设计 · 程序员的进阶书</title><style>%s</style></head>
<body><div class="wrap">
<h1>封面设计</h1>
<div class="lead">五册各一张 A4 封面，加一张合订本封面。同一套栅格：顶部双色带与册号、中部一枚几何图示、下部书名与定位句、底部系列信息与五册进度点。<br>
每册主色沿 <code>青 → 蓝 → 紫 → 金 → 绿</code> 推进，合订本回到青金双色。点封面可看 1240×1754 的单页原稿。</div>
<div class="grid">%s</div>
<div class="foot">矢量封面同时作为各册 PDF 的第 1 页（不计页码）；正文页码由页脚「· N ·」给出，与目录一致。<br>
<a href="index.html">← 回到全书索引</a></div>
</div></body></html>
""" % (GALLERY_CSS, "".join(cards))


def render_web():
    """截图 → output/covers/<vid>.jpg（1240 宽）+ 单页 HTML 副本，供站点直接引用。"""
    import subprocess

    from PIL import Image

    web = os.path.join(ROOT, "output", "covers")
    os.makedirs(web, exist_ok=True)
    tmp = "/tmp/cover-shot"
    os.makedirs(tmp, exist_ok=True)
    for vid in list(BOOKS) + ["all"]:
        png = os.path.join(tmp, "%s.png" % vid)
        subprocess.run(["node", os.path.join(ROOT, "tools", "shot.js"),
                        os.path.join(OUT, "%s.html" % vid), png, "1240", "1754", "1"],
                       check=True, stdout=subprocess.DEVNULL)
        im = Image.open(png).convert("RGB")
        im.save(os.path.join(web, "%s.jpg" % vid), quality=90, optimize=True, progressive=True)
        im.resize((620, 877), Image.LANCZOS).save(
            os.path.join(web, "%s-s.jpg" % vid), quality=86, optimize=True, progressive=True)
        with open(os.path.join(OUT, "%s.html" % vid), encoding="utf-8") as fh:
            page = fh.read()
        with open(os.path.join(web, "%s.html" % vid), "w", encoding="utf-8") as fh:
            fh.write(page)
        print("已出网图", os.path.relpath(os.path.join(web, vid + ".jpg"), ROOT))
    with open(os.path.join(ROOT, "output", "covers.html"), "w", encoding="utf-8") as fh:
        fh.write(gallery())
    print("已生成 output/covers.html")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    targets = args or list(BOOKS) + ["all"]
    os.makedirs(OUT, exist_ok=True)
    for vid in targets:
        data = ALL if vid == "all" else BOOKS[vid]
        path = os.path.join(OUT, "%s.html" % vid)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(cover(vid, data))
        print("已生成", os.path.relpath(path, ROOT))
    if "--render" in sys.argv:
        render_web()


if __name__ == "__main__":
    main()
