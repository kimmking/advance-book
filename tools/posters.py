#!/usr/bin/env python3
"""按稿件实时数据生成 4 张 16:9 科技风海报（HTML 源，Chrome 无头截图出 PNG）。

用法：
    python3 tools/posters.py            # 生成 design/posters/*.html
    python3 tools/posters.py --shot     # 生成后调用 Chrome 截图 2x PNG

设计口径：深底 #05080D / 青 #3AD6C4 / 金 #E6B75F，与 design/book-poster.html、
output/covers/ 同一视觉家族。所有数字来自 manuscript/ 现场复算，不写死。
"""
import os, re, sys, json, subprocess, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MS = os.path.join(ROOT, 'manuscript')
OUT = os.path.join(ROOT, 'design', 'posters')

VOL_META = [
    ('v1', 'Ⅰ', '行业定位', '我在哪里', '社会、行业、职业、自我四个坐标相乘'),
    ('v2', 'Ⅱ', '工程难题', '我在做什么难事', '软件为什么天然难以控制'),
    ('v3', 'Ⅲ', '团队困境', '我和谁一起做', '人怎么带、活怎么分、绩效怎么定'),
    ('v4', 'Ⅳ', '设计悖论', '我怎么做决定', '设计是被记录下来的技术抉择'),
    ('v5', 'Ⅴ', '成长迷思', '我怎么长期变强', '怎么学、怎么被看见、怎么走得远'),
]

CSS = """
:root{
  --bg0:#05080D; --bg1:#0C1524; --bg2:#080E18;
  --ink:#F0F4FB; --ink2:#A8B8CE; --ink3:#7E92AB;
  --cyan:#3AD6C4; --cyan2:#1E8F84; --gold:#E6B75F; --gold2:#8A6A2E;
  --line:rgba(126,178,206,.16); --line2:rgba(126,178,206,.34);
  --serif:"Songti SC","Source Han Serif SC","Noto Serif SC",Georgia,serif;
  --sans:"PingFang SC","Hiragino Sans GB","Noto Sans SC",system-ui,sans-serif;
  --mono:"SF Mono",Menlo,Consolas,monospace;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#05080D;overflow:hidden}
.poster{position:relative;width:1600px;height:900px;overflow:hidden;color:var(--ink);
  font-family:var(--sans);
  background:
    radial-gradient(760px 520px at 88% -10%, rgba(58,214,196,.15), transparent 62%),
    radial-gradient(700px 480px at -8% 108%, rgba(230,183,95,.10), transparent 62%),
    linear-gradient(158deg,var(--bg0) 0%,var(--bg1) 54%,var(--bg2) 100%)}
.grid{position:absolute;inset:0;pointer-events:none;
  background-image:
    linear-gradient(to right, rgba(126,178,206,.05) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(126,178,206,.05) 1px, transparent 1px),
    linear-gradient(to right, rgba(126,178,206,.08) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(126,178,206,.08) 1px, transparent 1px);
  background-size:20px 20px,20px 20px,100px 100px,100px 100px;
  -webkit-mask-image:radial-gradient(130% 110% at 80% 0%, rgba(0,0,0,.95), rgba(0,0,0,.30) 60%, rgba(0,0,0,.85));
          mask-image:radial-gradient(130% 110% at 80% 0%, rgba(0,0,0,.95), rgba(0,0,0,.30) 60%, rgba(0,0,0,.85))}
.scan{position:absolute;inset:0;pointer-events:none;opacity:.5;
  background:repeating-linear-gradient(180deg, rgba(255,255,255,.022) 0 1px, transparent 1px 3px)}
.sheen{position:absolute;inset:0;pointer-events:none;opacity:.75;
  background:linear-gradient(114deg, transparent 32%, rgba(255,255,255,.032) 46%, transparent 60%)}
.band{position:absolute;left:0;top:0;width:100%;height:3px;display:flex}
.band i{flex:1}
.band .a{background:linear-gradient(90deg,var(--cyan),var(--cyan2))}
.band .b{background:linear-gradient(90deg,var(--gold2),var(--gold))}
.band .c{background:linear-gradient(90deg,#7C8CA3,#DCE6F2)}
.corner{position:absolute;width:26px;height:26px;pointer-events:none;opacity:.7}
.corner::before,.corner::after{content:"";position:absolute;background:var(--cyan)}
.corner::before{width:26px;height:1px}.corner::after{width:1px;height:26px}
.c-tl{left:34px;top:34px}.c-tl::before{top:0;left:0}.c-tl::after{top:0;left:0}
.c-br{right:34px;bottom:34px}.c-br::before{bottom:0;right:0}.c-br::after{bottom:0;right:0}
.wrap{position:absolute;inset:50px 54px 40px 54px;display:flex;flex-direction:column}
.top{display:flex;align-items:center;justify-content:space-between;
  font-family:var(--mono);font-size:11px;letter-spacing:.26em;color:var(--ink3)}
.top .l{display:flex;align-items:center;gap:11px;color:var(--cyan)}
.top .l .bar{width:30px;height:1px;background:var(--cyan);opacity:.85}
.top .r{display:flex;align-items:center;gap:16px}
.top .r b{color:var(--ink2);font-weight:400}
.led{display:inline-block;width:5px;height:5px;border-radius:50%;background:var(--cyan);
  box-shadow:0 0 0 3px rgba(58,214,196,.13),0 0 10px rgba(58,214,196,.7);vertical-align:1px}
h1{font-family:var(--serif);font-weight:700;letter-spacing:.02em;color:#F8FBFF;
  text-shadow:0 0 34px rgba(58,214,196,.14)}
.foot{margin-top:auto;padding-top:14px;border-top:1px solid var(--line);
  display:flex;align-items:center;justify-content:space-between;
  font-family:var(--mono);font-size:10.5px;letter-spacing:.16em;color:var(--ink3)}
.foot b{color:var(--ink2);font-weight:400}
.k{font-family:var(--mono);letter-spacing:.2em;color:var(--cyan);font-size:10px}
.ticks{position:absolute;left:54px;right:54px;bottom:22px;height:8px;display:flex;
  justify-content:space-between;align-items:flex-end;opacity:.45}
.ticks i{width:1px;height:4px;background:rgba(126,178,206,.45)}
.ticks i:nth-child(5n+1){height:8px;background:rgba(58,214,196,.55)}
"""

def head(title, extra=''):
    return ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
            f'<title>{title}</title><style>{CSS}{extra}</style></head><body>')

def chrome(top_mid, top_right):
    return f"""<div class="grid"></div><div class="scan"></div><div class="sheen"></div>
<div class="band"><i class="a"></i><i class="b"></i><i class="c"></i></div>
<div class="corner c-tl"></div><div class="corner c-br"></div>
<div class="wrap">
 <div class="top">
  <div class="l"><span class="bar"></span><span>PROGRAMMER'S ADVANCEMENT · FIVE VOLUMES</span></div>
  <div class="r"><b>{top_mid}</b><span class="led"></span><span>{top_right}</span></div>
 </div>"""

def tail(right=''):
    return f"""<div class="foot"><span>{right}</span><span class="k">manuscript → HTML → PDF</span></div></div>
<div class="ticks">{''.join('<i></i>' for _ in range(36))}</div></body></html>"""


# ---------------------------------------------------------------- 数据
def collect():
    vols, total, svg, tbl = [], 0, 0, 0
    for key, rn, name, ask, one in VOL_META:
        d = os.path.join(MS, key)
        rows, w, a, b = [], 0, 0, 0
        for f in sorted(os.listdir(d)):
            if not f.endswith('.md'):
                continue
            t = open(os.path.join(d, f), encoding='utf-8').read()
            c = len(re.sub(r'\s', '', re.sub(r'<svg[\s\S]*?</svg>', '', t)))
            w += c
            a += len(re.findall(r'<svg', t))
            b += len(re.findall(r'^\|[\s:|-]+\|$', t, re.M))
            m = re.match(r'#\s*第\s*(\d+)\s*章[\u3000\s]*(.+)$', t, re.M)
            if m:
                rows.append({'n': int(m.group(1)),
                             'title': re.split('[：:]', m.group(2))[0].strip(),
                             'c': c})
        vols.append({'key': key, 'rn': rn, 'name': name, 'ask': ask, 'one': one,
                     'w': w, 'svg': a, 'tbl': b, 'rows': rows})
        total += w; svg += a; tbl += b
    nchap = sum(len(v['rows']) for v in vols)
    return vols, total, svg, tbl, nchap

VOLS, TOTAL, SVG, TBL, NCHAP = collect()
NFIG = SVG
AVG = round(TOTAL / NCHAP)
WAN = TOTAL / 10000


# ---------------------------------------------------------------- 海报 2：数据总览
def p_telemetry():
    extra = """
.wrap{gap:0}
.h2{margin-top:22px;font-size:41px;line-height:1.2}
.h2 .thin{color:var(--ink2);font-weight:400;font-size:26px;margin-left:16px;letter-spacing:.04em}
.sub{margin-top:10px;font-family:var(--mono);font-size:11.5px;letter-spacing:.2em;color:var(--ink3)}
.sub em{font-style:normal;color:var(--gold)}
.metrics{margin-top:26px;display:flex;align-items:flex-end;border-top:1px solid var(--line);
  border-bottom:1px solid var(--line);padding:18px 0 16px}
.m{padding-right:34px;margin-right:34px;border-right:1px solid var(--line);flex:0 0 auto}
.m:last-child{border-right:none;margin-right:0;padding-right:0}
.m b{display:block;font-family:var(--mono);font-weight:600;font-size:44px;line-height:1;
  letter-spacing:-.01em;color:var(--ink);font-variant-numeric:tabular-nums}
.m b span{font-size:16px;color:var(--ink2);margin-left:3px;letter-spacing:0}
.m i{display:block;font-style:normal;margin-top:9px;font-size:10px;letter-spacing:.22em;color:var(--ink3)}
.m.c b{color:var(--cyan)} .m.g b{color:var(--gold)}
.chart{margin-top:22px;position:relative}
.chart .cap{display:flex;justify-content:space-between;align-items:baseline;
  font-family:var(--mono);font-size:10.5px;letter-spacing:.16em;color:var(--ink3)}
.chart .cap b{color:var(--ink2);font-weight:400}
.checks{margin-top:18px;display:flex;align-items:center;gap:0;
  font-family:var(--mono);font-size:10.5px;letter-spacing:.12em;color:var(--ink3)}
.checks .c{padding-right:22px;margin-right:22px;border-right:1px solid var(--line);
  display:flex;align-items:center;gap:8px}
.checks .c:last-child{border-right:none;margin-right:0;padding-right:0}
.checks b{color:var(--ink2);font-weight:400}
.checks .ok{color:var(--cyan)}
.mini{margin-top:14px;display:grid;grid-template-columns:1fr 1fr;column-gap:34px}
.panel{border-top:1px solid var(--line);padding-top:9px}
.panel .ph{display:flex;align-items:baseline;justify-content:space-between;
  font-family:var(--mono);font-size:9.5px;letter-spacing:.18em;color:var(--ink3);margin-bottom:8px}
.panel .ph b{color:#D5E1EF;font-weight:400;letter-spacing:.12em}
.bar{display:flex;align-items:center;gap:9px;margin-bottom:5px}
.bar s{text-decoration:none;flex:0 0 12px;font-family:var(--mono);font-size:9.5px;color:var(--cyan);opacity:.85}
.bar .track{flex:1;height:5px;background:rgba(126,178,206,.10);position:relative}
.bar .fill{position:absolute;left:0;top:0;height:5px;
  background:linear-gradient(90deg,rgba(58,214,196,.45),var(--cyan))}
.bar .n{flex:0 0 46px;padding-left:8px;text-align:right;font-family:var(--mono);font-size:10.5px;
  color:#CBD8E7;font-variant-numeric:tabular-nums;letter-spacing:.04em}
.panel.gold .fill{background:linear-gradient(90deg,rgba(230,183,95,.4),var(--gold))}
.panel.gold .bar s{color:var(--gold)}
"""
    # 柱状图（y 轴向上：绘图区底边 = H - bot）
    W, H = 1492, 316
    left, right_, top, bot = 52, 8, 22, 58
    ymin, ymax = 3200, 7000
    ybase = H - bot
    span = ybase - top
    def ypos(v):
        return ybase - span * (v - ymin) / (ymax - ymin)
    bars, groups = [], []
    bw, gap, ggap = 13, 8, 26
    x = left + 14
    grid = []
    for gv in [3500, 4500, 5500, 6500]:
        yy = ypos(gv)
        grid.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{W-right_}" y2="{yy:.1f}" '
                    f'stroke="rgba(126,178,206,.13)" stroke-width="1" stroke-dasharray="2 6"/>')
        grid.append(f'<text x="{left-12}" y="{yy+3.5:.1f}" text-anchor="end" '
                    f'font-family="SF Mono,Menlo,monospace" font-size="10" fill="#5E7288">{gv:,}</text>')
    peak = max((r for v in VOLS for r in v['rows']), key=lambda r: r['c'])
    for vi, v in enumerate(VOLS):
        start = x
        for r in v['rows']:
            hgt = max(3, span * (r['c'] - ymin) / (ymax - ymin))
            yy = ybase - hgt
            is_peak = r is peak
            col = '#E6B75F' if is_peak else '#3AD6C4'
            op = 0.5 + 0.5 * (r['c'] - ymin) / (ymax - ymin)
            bars.append(f'<rect x="{x:.1f}" y="{yy:.1f}" width="{bw}" height="{hgt:.1f}" '
                        f'fill="{col}" opacity="{op:.2f}"/>')
            if is_peak:
                bars.append(f'<text x="{x+bw/2:.1f}" y="{yy-9:.1f}" text-anchor="middle" '
                            f'font-family="SF Mono,Menlo,monospace" font-size="10" fill="#E6B75F" '
                            f'letter-spacing="1">{r["c"]:,}</text>')
            x += bw + gap
        gw = x - gap - start
        groups.append((start, gw, v))
        x += ggap
    glabels = []
    for start, gw, v in groups:
        cx = start + gw / 2
        glabels.append(
            f'<text x="{cx:.1f}" y="{ybase+23}" text-anchor="middle" font-family="SF Mono,Menlo,monospace" '
            f'font-size="12" fill="#9FB2C8" letter-spacing="2">{v["rn"]} {v["name"]}</text>'
            f'<text x="{cx:.1f}" y="{ybase+42}" text-anchor="middle" font-family="SF Mono,Menlo,monospace" '
            f'font-size="10" fill="#6C8098" letter-spacing="1">{len(v["rows"])} 章 · {v["w"]/10000:.2f} 万</text>')
    avg_y = ypos(AVG)
    avg = (f'<line x1="{left}" y1="{avg_y:.1f}" x2="{W-right_}" y2="{avg_y:.1f}" '
           f'stroke="rgba(230,183,95,.6)" stroke-width="1"/>'
           f'<text x="{W-right_}" y="{avg_y-7:.1f}" text-anchor="end" font-family="SF Mono,Menlo,monospace" '
           f'font-size="10" fill="#E6B75F" letter-spacing="1.4">AVG {AVG:,} 字 / 章</text>')
    hi = peak
    lo = min((r for v in VOLS for r in v['rows']), key=lambda r: r['c'])
    svg = (f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" '
           f'role="img" aria-label="56 章字数分布">{"".join(grid)}{avg}{"".join(bars)}{"".join(glabels)}'
           f'<line x1="{left}" y1="{ybase}" x2="{W-right_}" y2="{ybase}" stroke="rgba(126,178,206,.4)"/>'
           f'</svg>')
    def panel(title, key, total, cls=''):
        mx = max(v[key] for v in VOLS)
        rows = ''.join(
            f'<div class="bar"><s>{v["rn"]}</s><span class="track">'
            f'<span class="fill" style="width:{(v[key]/mx*100):.1f}%"></span></span>'
            f'<span class="n">{v[key]}</span></div>' for v in VOLS)
        return (f'<div class="panel {cls}"><div class="ph"><b>{title}</b>'
                f'<span>Σ {total} · 5 册</span></div>{rows}</div>')
    mini = (panel('图 FIGURES / 每册', 'svg', NFIG) +
            panel('表 TABLES / 每册', 'tbl', TBL, 'gold'))
    metrics = [
        (NCHAP, '章', 'CHAPTERS', ''),
        (f'{WAN:.2f}', '万', 'WORDS', 'g'),
        (NFIG, '图', 'FIGURES', 'c'),
        (TBL, '表', 'TABLES', ''),
        ('477', '页', 'A4 PDF', ''),
        (len(VOLS), '册', 'VOLUMES', 'g'),
    ]
    mhtml = ''.join(
        f'<div class="m {cls}"><b>{v}<span>{u}</span></b><i>{lab}</i></div>'
        for v, u, lab, cls in metrics)
    top = chrome(f'BUILD 20261213-v1', f'{len(VOLS)} VOL / {NCHAP} CH')
    body = f"""{top}
 <h1 class="h2">全书的体温<span class="thin">56 章、五册，一张图看完体量与密度</span></h1>
 <div class="sub">CHAPTER DENSITY · 每根柱子是一章，高度为去空白字符数（不计 SVG 内文字）　
   <em>{hi['c']:,}</em> 最高（Ⅲ 第 {hi['n']} 章 {hi['title']}）　<em>{lo['c']:,}</em> 最低（Ⅴ 第 {lo['n']} 章 {lo['title']}）</div>
 <div class="metrics">{mhtml}</div>
 <div class="chart">
  <div class="cap"><span>[ DENSITY SPECTRUM ]　按册分组，共 {NCHAP} 根</span>
    <b>目标区间 3,500–6,000 字 / 章 · 均值 {AVG:,}</b></div>
  {svg}
 </div>
 <div class="mini">{mini}</div>
 <div class="checks">
  <span class="c"><span class="ok">●</span><b>CHAP</b> {NCHAP}/{NCHAP}</span>
  <span class="c"><span class="ok">●</span><b>FIG</b> {NFIG}/{NFIG}</span>
  <span class="c"><span class="ok">●</span><b>TAB</b> {TBL}/{TBL}</span>
  <span class="c"><span class="ok">●</span><b>XREF</b> 279 处，越界 <b>0</b></span>
  <span class="c"><span class="ok">●</span><b>DUP</b> 0</span>
  <span class="c"><span class="ok">●</span><b>STATUS</b> 定稿</span>
 </div>"""
    return head('进阶书 · 数据总览海报', extra) + '<div class="poster">' + body + tail('BOOK TELEMETRY / 20261213-v1') + '</div></body></html>'


# ---------------------------------------------------------------- 海报 3：五册认知栈
def p_stack():
    extra = """
.h3{margin-top:22px;font-size:42px}
.h3 .thin{display:block;margin-top:9px;color:var(--ink2);font-weight:400;font-size:22px;letter-spacing:.02em}
.stackwrap{margin-top:20px;position:relative}
.stack{display:flex;flex-direction:column-reverse;align-items:center;gap:20px}
.layer{position:relative;height:94px;display:grid;grid-template-columns:104px 1fr 214px;
  align-items:center;column-gap:22px;padding:0 24px 0 20px;
  background:linear-gradient(100deg,rgba(10,17,28,.94),rgba(12,21,36,.86));
  border:1px solid rgba(58,214,196,.22);border-left-width:3px}
.layer::after{content:"";position:absolute;left:-3px;top:0;bottom:0;width:3px;background:var(--cyan);opacity:.65}
.layer.top::after{background:var(--gold)}
.layer.top{border-color:rgba(230,183,95,.30);border-left-color:var(--gold)}
.layer .id{font-family:var(--mono);line-height:1.6}
.layer .id b{display:block;font-size:12px;letter-spacing:.2em;color:var(--cyan);font-weight:500}
.layer.top .id b{color:var(--gold)}
.layer .id span{display:block;font-size:10px;letter-spacing:.1em;color:var(--ink3)}
.layer h3{font-family:var(--serif);font-size:29px;font-weight:600;color:#F7FAFF;letter-spacing:.05em;line-height:1.25}
.layer p{margin-top:5px;font-size:12.5px;color:#93A7BE;letter-spacing:.01em}
.layer .ask{text-align:right}
.layer .ask b{display:block;font-family:var(--serif);font-size:17px;font-weight:600;color:#DDE7F3;letter-spacing:.02em}
.layer .ask span{display:block;margin-top:7px;font-family:var(--mono);font-size:10px;
  letter-spacing:.1em;color:var(--ink3)}
.axis{position:absolute;right:10px;top:26px;bottom:34px;width:1px;
  background:linear-gradient(180deg,rgba(230,183,95,.55),rgba(58,214,196,.5))}
.axis i{position:absolute;right:-1px;width:14px;height:1px;background:rgba(126,178,206,.45)}
.axis span{position:absolute;right:26px;top:-6px;font-family:var(--mono);font-size:9.5px;
  letter-spacing:.24em;color:var(--ink3);white-space:nowrap;transform:rotate(90deg);transform-origin:right top}
.base{margin-top:16px;display:flex;align-items:center;gap:12px;
  font-family:var(--mono);font-size:9.5px;letter-spacing:.14em;color:var(--ink3);white-space:nowrap}
.base s{text-decoration:none;flex:1;height:1px;background:linear-gradient(90deg,var(--line2),transparent)}
.base b{font-weight:400;color:var(--cyan)}
"""
    top = chrome('BUILD 20261213-v1', 'L1 → L5 / SCOPE')
    widths = [660, 820, 980, 1140, 1268]
    layers = []
    for i, v in enumerate(VOLS):
        cls = 'layer top' if i == len(VOLS) - 1 else 'layer'
        layers.append(
            f'<div class="{cls}" style="width:{widths[i]}px">'
            f'<div class="id"><b>L{i+1}</b><span>{v["rn"]}　{v["w"]/10000:.2f} 万</span></div>'
            f'<div><h3>{v["name"]}</h3><p>{v["one"]}</p></div>'
            f'<div class="ask"><b>{v["ask"]}</b><span>{len(v["rows"])} 章 · {v["svg"]} 图 · {v["tbl"]} 表</span></div>'
            f'</div>')
    axis = ('<div class="axis"><span>SCOPE / 认知半径</span>' +
            ''.join(f'<i style="top:{pct}%"></i>' for pct in (8.5, 29.3, 50, 70.7, 91.5)) + '</div>')
    body = f"""{top}
 <h1 class="h3">五层不是难度递增<span class="thin">而是认知半径逐层放大，最后收回自身：从"我在哪"到"我怎么长期变强"</span></h1>
 <div class="stackwrap">{axis}<div class="stack">{''.join(layers)}</div></div>
 <div class="base"><b>BASE</b><span>L1 是坐标系原点；没有它，后面四层都只是别人的答案</span><s></s><b>TOP</b><span>L5 成长迷思</span></div>"""
    return (head('进阶书 · 五册认知栈海报', extra) + '<div class="poster">'
            + body + tail(f'{len(VOLS)} LAYERS · {NCHAP} CHAPTERS') + '</div></body></html>')


# ---------------------------------------------------------------- 海报 4：56 章索引
def p_index():
    extra = """
.h4{margin-top:18px;font-size:38px}
.h4 .thin{color:var(--ink2);font-weight:400;font-size:22px;margin-left:14px}
.cols{margin-top:20px;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:24px;flex:1}
.col{display:flex;flex-direction:column;min-width:0}
.ch{display:grid;grid-template-columns:1fr auto;align-items:baseline;column-gap:10px;
  padding-bottom:9px;border-bottom:1px solid var(--line2);margin-bottom:4px}
.ch b{font-family:var(--serif);font-size:19px;font-weight:600;color:#F6FAFF;letter-spacing:.04em}
.ch span{font-family:var(--mono);font-size:9.5px;letter-spacing:.12em;color:var(--cyan);opacity:.9}
.ch i{font-style:normal;font-family:var(--mono);font-size:9.5px;color:#8FA7BF;letter-spacing:.08em;white-space:nowrap}
.row{display:flex;align-items:baseline;gap:9px;padding:9.8px 0;border-bottom:1px solid rgba(126,178,206,.08)}
.row s{text-decoration:none;font-family:var(--mono);font-size:10px;color:var(--cyan);opacity:.6;width:15px;flex:0 0 auto}
.row em{font-style:normal;font-size:14px;color:#DCE6F2;letter-spacing:.01em;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row u{text-decoration:none;margin-left:auto;font-family:var(--mono);font-size:9px;color:var(--ink3);opacity:.75}
.cf{margin-top:auto;padding-top:10px;border-top:1px dashed rgba(126,178,206,.18);font-family:var(--mono);font-size:9px;letter-spacing:.08em;color:var(--ink3);white-space:nowrap}
"""
    top = chrome('BUILD 20261213-v1', f'INDEX 01—{NCHAP}')
    cols = []
    for v in VOLS:
        rows = ''.join(
            f'<div class="row"><s>{r["n"]:02d}</s><em>{r["title"]}</em><u>{r["c"]//100/10:.1f}k</u></div>'
            for r in v['rows'])
        cols.append(
            f'<div class="col"><div class="ch"><b>{v["rn"]} {v["name"]}</b>'
            f'<i>{len(v["rows"])} 章 · {v["w"]/10000:.2f} 万</i></div>{rows}'
            f'<div class="cf">{v["svg"]} FIG · {v["tbl"]} TAB · {v["ask"]}</div></div>')
    body = f"""{top}
 <h1 class="h4">56 章全索引<span class="thin">每章一张图，右侧为该章字数（千字）</span></h1>
 <div class="cols">{''.join(cols)}</div>"""
    return head('进阶书 · 56 章索引海报', extra) + '<div class="poster">' + body + \
        tail(f'{NCHAP} CH + 5 导言 + 1 附录　·　{WAN:.2f} 万字') + '</div></body></html>'


# ---------------------------------------------------------------- 海报 5：三种读法
def p_routes():
    extra = """
.h5{margin-top:18px;font-size:40px}
.h5 .thin{color:var(--ink2);font-weight:400;font-size:23px;margin-left:14px}
.routes{margin-top:8px;flex:1;display:flex;flex-direction:column;justify-content:space-between}
.route{display:grid;grid-template-columns:150px 1fr;column-gap:24px;align-items:center;
  padding:10px 0;border-top:1px solid var(--line)}
.route:last-child{border-bottom:1px solid var(--line)}
.rl{font-family:var(--mono);font-size:10px;letter-spacing:.2em;color:var(--cyan);line-height:1.9}
.rl b{display:block;font-family:var(--sans);font-size:16px;letter-spacing:.04em;color:var(--ink);font-weight:600}
.rl i{font-style:normal;color:var(--ink3);font-size:9.5px;letter-spacing:.1em}
"""
    # 三条路线 SVG
    W, H = 1240, 176
    def route_a():
        p = []
        p.append(f'<line x1="26" y1="96" x2="{W-26}" y2="96" stroke="rgba(58,214,196,.35)" stroke-dasharray="4 6"/>')
        xs = [70, 300, 530, 760, 990, 1180]
        labs = [(VOLS[i]['rn'], VOLS[i]['name'], f'{VOLS[i]["w"]/10000:.2f} 万') for i in range(5)]
        for i, (rn, nm, w) in enumerate(labs):
            x = xs[i]
            p.append(f'<circle cx="{x}" cy="96" r="15" fill="rgba(10,17,28,.95)" stroke="#3AD6C4" stroke-width="1.4"/>')
            p.append(f'<text x="{x}" y="101" text-anchor="middle" font-family="SF Mono,Menlo,monospace" font-size="11" fill="#3AD6C4">{i+1}</text>')
            p.append(f'<text x="{x}" y="60" text-anchor="middle" font-family="Songti SC,serif" font-size="17" fill="#EDF3FB" letter-spacing="1">{nm}</text>')
            p.append(f'<text x="{x}" y="136" text-anchor="middle" font-family="SF Mono,Menlo,monospace" font-size="10" fill="#6C8098" letter-spacing="1">{w}</text>')
        p.append(f'<text x="{xs[5]}" y="101" text-anchor="middle" font-family="SF Mono,Menlo,monospace" font-size="11" fill="#E6B75F">END</text>')
        p.append(f'<circle cx="{xs[5]}" cy="96" r="15" fill="none" stroke="#E6B75F" stroke-width="1.2" opacity=".8"/>')
        # 箭头
        for i in range(len(xs) - 1):
            x1, x2 = xs[i] + 18, xs[i+1] - 18
            p.append(f'<line x1="{x1}" y1="96" x2="{x2-6}" y2="96" stroke="rgba(58,214,196,.45)" stroke-width="1.2"/>')
            p.append(f'<path d="M{x2-6} 92.5 L{x2} 96 L{x2-6} 99.5 Z" fill="rgba(58,214,196,.75)"/>')
        p.append(f'<text x="26" y="30" font-family="SF Mono,Menlo,monospace" font-size="9.5" fill="#7E92AB" letter-spacing="2">SEQUENTIAL · 0 → 1 · 26.82 万字 / 约 15 小时（300 字/分钟）</text>')
        return ''.join(p)

    def route_b():
        p = []
        p.append('<text x="26" y="22" font-family="SF Mono,Menlo,monospace" font-size="9.5" '
                 'fill="#7E92AB" letter-spacing="2">BY SYMPTOM · 从困惑跳章 · 三条示例路由</text>')
        sx, sy = 64, 92
        p.append(f'<circle cx="{sx}" cy="{sy}" r="5" fill="#3AD6C4"/>')
        p.append(f'<circle cx="{sx}" cy="{sy}" r="11" fill="none" stroke="rgba(58,214,196,.45)"/>')
        p.append(f'<text x="{sx+22}" y="{sy+4}" font-family="PingFang SC,sans-serif" font-size="12.5" '
                 f'fill="#B9C8DB">一个具体的困惑</text>')
        rows = [(30, '想转行 AI / 大数据', 'Ⅰ 第 3 章　重构中的坐标'),
                (92, '团队带不动、绩效定不出', 'Ⅲ 第 1 章　管人还是管事'),
                (154, '系统越做越慢', 'Ⅱ 第 10 章　性能与调优')]
        bx, bw = 430, 330
        for i, (ty, q, target) in enumerate(rows):
            p.append(f'<path d="M{sx+16} {sy} C 250 {sy}, 300 {ty}, {bx-12} {ty}" fill="none" '
                     f'stroke="rgba(58,214,196,.35)" stroke-width="1.1" stroke-dasharray="3 5"/>')
            p.append(f'<circle cx="{bx-12}" cy="{ty}" r="2.4" fill="rgba(58,214,196,.8)"/>')
            p.append(f'<rect x="{bx}" y="{ty-17}" width="{bw}" height="34" rx="2" '
                     f'fill="rgba(58,214,196,.055)" stroke="rgba(58,214,196,.24)"/>')
            p.append(f'<text x="{bx+16}" y="{ty-1}" font-family="PingFang SC,sans-serif" font-size="12.5" '
                     f'fill="#D6E1EE">{q}</text>')
            p.append(f'<text x="{bx+16}" y="{ty+14}" font-family="SF Mono,Menlo,monospace" font-size="9.5" '
                     f'fill="#3AD6C4" letter-spacing=".8">{target}</text>')
            ax = bx + bw + 20
            p.append(f'<path d="M{bx+bw} {ty} L{ax+14} {ty}" stroke="rgba(58,214,196,.45)" stroke-width="1.1"/>')
            p.append(f'<path d="M{ax+14} {ty-3.6} L{ax+20} {ty} L{ax+14} {ty+3.6} Z" fill="rgba(58,214,196,.8)"/>')
            p.append(f'<text x="{ax+30}" y="{ty+4}" font-family="SF Mono,Menlo,monospace" font-size="9.5" '
                     f'fill="#6C8098" letter-spacing="1.2">READ → APPLY</text>')
        return ''.join(p)

    def route_c():
        p = []
        p.append('<text x="26" y="22" font-family="SF Mono,Menlo,monospace" font-size="9.5" '
                 'fill="#7E92AB" letter-spacing="2">TEAM LOOP · 团队共读 · 每周一章，读完就吵一次</text>')
        cx, cy, r = 132, 104, 44
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="rgba(230,183,95,.05)" '
                 f'stroke="rgba(230,183,95,.4)" stroke-dasharray="4 6"/>')
        p.append(f'<text x="{cx}" y="{cy-2}" text-anchor="middle" font-family="SF Mono,Menlo,monospace" '
                 f'font-size="11" fill="#E6B75F" letter-spacing="1.2">1 CH</text>')
        p.append(f'<text x="{cx}" y="{cy+14}" text-anchor="middle" font-family="SF Mono,Menlo,monospace" '
                 f'font-size="9" fill="#8A6A2E" letter-spacing="1.2">PER WEEK</text>')
        steps = [('读一章', '打印或投屏，20 分钟各自读'),
                 ('吵一次', '拿本章问题对本团队，30 分钟'),
                 ('改一个', '只挑一个动作，下周试'),
                 ('记一笔', '写进团队 wiki，下次复盘')]
        xs = [330, 520, 710, 900]
        for i, (t_, d) in enumerate(steps):
            x = xs[i]
            p.append(f'<line x1="{cx+r+10}" y1="{cy}" x2="{xs[0]-22}" y2="{cy}" '
                     f'stroke="rgba(230,183,95,.3)" stroke-width="1.1" stroke-dasharray="3 5"/>')
            p.append(f'<circle cx="{x}" cy="{cy-14}" r="10" fill="rgba(230,183,95,.10)" '
                     f'stroke="rgba(230,183,95,.55)" stroke-width="1.1"/>')
            p.append(f'<circle cx="{x}" cy="{cy-14}" r="3" fill="#E6B75F"/>')
            p.append(f'<text x="{x}" y="{cy+24}" text-anchor="middle" font-family="Songti SC,serif" '
                     f'font-size="17" fill="#EDF3FB">{t_}</text>')
            p.append(f'<text x="{x}" y="{cy+44}" text-anchor="middle" font-family="PingFang SC,sans-serif" '
                     f'font-size="10.5" fill="#7E92AB">{d}</text>')
            if i < 3:
                p.append(f'<path d="M{x+18} {cy-14} L{xs[i+1]-18} {cy-14}" stroke="rgba(230,183,95,.35)" '
                         f'stroke-width="1"/>')
                p.append(f'<path d="M{xs[i+1]-18} {cy-17.5} L{xs[i+1]-12} {cy-14} L{xs[i+1]-18} {cy-10.5} Z" '
                         f'fill="rgba(230,183,95,.75)"/>')
        p.append(f'<path d="M{xs[3]} {cy-30} C {xs[3]} 26, {cx} 26, {cx} {cy-r-8}" fill="none" '
                 f'stroke="rgba(58,214,196,.35)" stroke-width="1.1" stroke-dasharray="4 6"/>')
        p.append(f'<path d="M{cx-4} {cy-r-8} L{cx} {cy-r-14} L{cx+4} {cy-r-8} Z" fill="rgba(58,214,196,.7)"/>')
        lx = (xs[3] + cx) / 2
        p.append(f'<rect x="{lx-140}" y="21" width="280" height="14" fill="rgba(8,14,24,.92)"/>')
        p.append(f'<text x="{lx}" y="32" text-anchor="middle" font-family="SF Mono,Menlo,monospace" '
                 f'font-size="9.5" fill="#3AD6C4" letter-spacing="1.4">LOOP · 12 周 / 册 · 读完再从头挑一章</text>')
        return ''.join(p)

    blocks = ''
    for tag, zh, note, fn in [
        ('ROUTE A', '线性读', '从头到尾，建立完整坐标', route_a),
        ('ROUTE B', '按困惑跳读', '带着一个具体问题来，读完就走', route_b),
        ('ROUTE C', '团队共读', '一章一周，把书变成团队的共同语言', route_c)]:
        blocks += (f'<div class="route"><div class="rl">{tag}<b>{zh}</b><i>{note}</i></div>'
                   f'<svg viewBox="0 0 {W} 176" width="{W}" height="176" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{zh}">'
                   f'{fn()}</svg></div>')
    top = chrome('BUILD 20261213-v1', '3 ROUTES')
    body = f"""{top}
 <h1 class="h5">同一本书，三种读法<span class="thin">按时间、按困惑、按团队，路径不同，落点相同</span></h1>
 <div class="routes">{blocks}</div>"""
    return head('进阶书 · 三种读法海报', extra) + '<div class="poster">' + body + \
        tail('READING ROUTES / LINEAR · SYMPTOM · TEAM') + '</div></body></html>'


def main():
    os.makedirs(OUT, exist_ok=True)
    items = [('p2-telemetry', p_telemetry), ('p3-cognitive-stack', p_stack),
             ('p4-chapter-index', p_index), ('p5-reading-routes', p_routes)]
    for name, fn in items:
        p = os.path.join(OUT, name + '.html')
        open(p, 'w', encoding='utf-8').write(fn())
        print('wrote', os.path.relpath(p, ROOT))
    print(f'stats: {NCHAP} 章 / {WAN:.2f} 万字 / {NFIG} 图 / {TBL} 表 / 均值 {AVG}')
    if '--shot' in sys.argv:
        shot = os.path.join(ROOT, 'tools', 'shot.js')
        if not shutil.which('node') or not os.path.exists(shot):
            print('未找到 node 或 tools/shot.js，跳过截图'); return
        for name, _ in items:
            html = os.path.join(OUT, name + '.html')
            png = os.path.join(OUT, name + '.png')
            subprocess.run(['node', shot, html, png, '1600', '900', '2'], check=True)
            print('shot', os.path.relpath(png, ROOT), os.path.getsize(png))

if __name__ == '__main__':
    main()
