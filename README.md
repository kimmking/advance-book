# 《程序员的进阶书》书稿工作区

五册本。**五册全部成稿（56 章 + 5 篇导言 + 1 附录，26.82 万字）**，已通读校对、已导出 A4 印刷稿。

Markdown 是唯一内容源，HTML 由脚本生成，PDF 由 HTML 打印导出。

**在线**：<https://kimmking.cn/advance-book/>（五册阅读稿 + PDF 下载 + 封面墙）
**作者 / 版本**：kimmking　·　`20261213-v1`（写在各册封面、页脚，以及 PDF 元数据 `subject`；改版时只改 `tools/build.py` 顶部的 `VERSION` 常量）

**全书入口**：[全书 HTML（屏幕版，五册合一）](output/全书合订本.html) · [全书 PDF（A4，477 页含封面，正文 476 页连续页码，三级书签）](output/pdf/全书合订本.pdf)

## 当前状态

| 册 | 书名 | 章数 | 状态 | 字数 | 稿件 |
|---|---|---|---|---|---|
| 一 | 行业定位：认清社会、行业、职业与自我 | 12 + 附录 | 定稿 | 53,097 | `manuscript/v1/` |
| 二 | 工程难题：软件为什么难做，怎样才算做好 | 12 | 定稿 | 60,078 | `manuscript/v2/` |
| 三 | 团队困境：从写代码到带团队 | 12 | 定稿 | 62,886 | `manuscript/v3/` |
| 四 | 设计悖论：架构决策与系统演进 | 10 | 定稿 | 50,028 | `manuscript/v4/` |
| 五 | 成长迷思：学习、影响力与长期主义 | 10 | 定稿 | 42,061 | `manuscript/v5/` |

全书规划 56 章、约 27.5 万字，已成稿 26.82 万字（97.5%）；63 张内联手绘 SVG、96 张表。进度、逐章字数与校对记录见 `docs/07-章节统计.md`。

## 交付物

| 格式 | 位置 | 说明 |
|---|---|---|
| 单册 PDF | [一](output/pdf/v1-行业定位.pdf) · [二](output/pdf/v2-工程难题.pdf) · [三](output/pdf/v3-团队困境.pdf) · [四](output/pdf/v4-设计悖论.pdf) · [五](output/pdf/v5-成长迷思.pdf) | A4，93 / 102 / 116 / 89 / 79 页（封面 1 + 正文 92 / 101 / 115 / 88 / 78）；文字封面页（含作者）+ 章级目录（带页码）+ 正文；页眉册名、页脚居中页码；每册带章级书签 |
| **合订本 PDF** | [output/pdf/全书合订本.pdf](output/pdf/全书合订本.pdf) | 477 页（封面 1 + 正文 476），正文连续页码；总目录 + 五张册扉页；书签三级（书 → 册 → 章，62 章） |
| 封面 | [design/covers/](design/covers/) · [封面墙](output/covers.html) | 两套：`design/covers/` 是深色主题图（1240×1754，供网页/海报用，不进 PDF）；`output/covers/text-*.html` 是 A4 文字封面，单独打印成 PDF 第 1 页 |
| 站点首页 | [output/site.html](output/site.html) | 部署到 `/advance-book/` 的 `index.html`：数字条、封面墙、五册入口 |
| 单册 HTML | [一](output/v1-行业定位.html) · [二](output/v2-工程难题.html) · [三](output/v3-团队困境.html) · [四](output/v4-设计悖论.html) · [五](output/v5-成长迷思.html) | 屏幕阅读版：左侧固定目录（当前章高亮、小节随章展开）+ 文字型封面 + **明暗双主题切换**（跟随系统 / 本地记忆）；浏览器 `Cmd+P` 亦可打印 |
| **合订本 HTML** | [output/全书合订本.html](output/全书合订本.html) | 屏幕阅读版合订本 |
| 构建索引 | [output/index.html](output/index.html) | 五册入口 + 封面墙 + 印刷稿入口（内部用，不上线） |
| 海报 · 主视觉 | [design/book-poster.png](design/book-poster.png) · [HTML 源文件](design/book-poster.html) | 16:9，3200×1800；深色高对比 + 科技感；左栏脉络与金句，右栏五册结构 |
| 海报 · 数据组（4 张） | [design/posters/](design/posters/)（PNG + HTML 源） | 同为 16:9 / 3200×1800：① 数据总览（56 章密度谱 + 图表密度）② 五册认知栈（L1–L5 层宽递增）③ 56 章全索引（五列）④ 三种读法（线性 / 跳读 / 共读）。数字由 `tools/posters.py` 现场复算 |

## 目录

```
docs/
  00-全书总体设计.md            五册逻辑、三条母题、统一体例、字数规划、已确认的 7 项决策
  v1-行业定位-详细设计.md        12 章逐章设计、结构决策记录、与第二册的交接
  v2-工程难题-详细设计.md        12 章逐章设计、原待确认三项的处理结果
  v3-团队困境-详细设计.md        12 章逐章设计、四项待确认的处理结果
  v4-设计悖论-详细设计.md        10 章逐章设计、写作取舍记录
  v5-成长迷思-详细设计.md        10 章逐章设计、全书收口的三条约束
  06-素材映射表.md              原始素材 → 章节的完整映射、重复内容处理、缺料清单
  07-章节统计.md                全书进度、逐章字数/图/表、一致性自查、缺口与待办、
                                通读与排版导出记录（第 13 节）
manuscript/
  v1/  第一册正文（00 导言 + 12 章 + 13 附录）
  v2/  第二册正文（00 导言 + 12 章）
  v3/  第三册正文（00 导言 + 12 章）
  v4/  第四册正文（00 导言 + 10 章）
  v5/  第五册正文（00 导言 + 10 章）
tools/
  build.py          md → 单页 HTML（仅标准库，无外部依赖）；带印刷样式与目录页码回填
  export_pdf.js     HTML → A4 PDF（Chrome CDP 的 Page.printToPDF，带页眉页脚）
  toc_pages.py      从 PDF 反查每章起始页，生成目录页码映射（两遍导出用）
  cover.py          六张深色封面图（HTML）：五册 + 合订本，1240×1754；--render 出网图
  merge_cover.py    文字封面 PDF 合到正文首页，产出 output/pdf/ 下的最终稿
  outline.py        把章级大纲写成 PDF 书签（读 .outline-*.json，自动补封面页偏移）
  site.py           站点首页 output/site.html（数字全部现场复算）
  posters.py        四张海报：读 manuscript 现场算数 → HTML，--shot 出 2x PNG
  shot.js           任意 HTML → 精确尺寸 PNG（CDP，指定视口与 clip）
  check_refs.py     287 处"第 N 章"引用逐条定位到目标章，列出待人工判断的条目
  audit_book.py     结构体检：章号/骨架/小节编号/图表计数/跨册重复句/册名写法
  qa_pdf.py         PDF 版面体检：越界、图被切、标题孤行、目录页码是否指向章标题
design/
  covers/           六张封面 HTML 源文件（v1..v5、all）
  book-poster.html  16:9 海报源文件
  posters/          四张 16:9 科技风海报（HTML 源 + PNG，3200×1800）
output/
  v1-行业定位.html … v5-成长迷思.html   自动生成，勿手改
  全书合订本.html
  site.html                     站点首页（部署时改名 index.html）
  index.html                    构建索引（内部用）
  covers.html                   封面墙
  covers/                       封面网图（*.jpg，1240 与 620 两档）+ 单页原稿
  pdf/                          最终印刷稿 + qa-report.md
  pdf/.body/                    正文（无封面），toc_pages / qa_pdf 读这里
  pdf/.covers/                  封面单页 PDF
dist/advance-book/              部署包（与 output 对应，rsync 到服务器）
```

## 构建与导出

```bash
python3 tools/cover.py --render        # 六张封面 HTML + 网图（output/covers/）
python3 tools/build.py                 # 五册 + 索引 + 合订本（HTML，自动带上封面图版）
node tools/export_pdf.js               # 正文 → output/pdf/.body/，封面 → output/pdf/.covers/
python3 tools/toc_pages.py             # 反查章起始页 → 回填目录页码
```

**导出 PDF 要跑两遍**（`build → export → toc_pages → build → export`）：第一遍拿到真实页码，回填目录后再出第二遍。页码收敛后第二遍的映射与第一遍一致，可反复执行。

**最后两步**：

```bash
python3 tools/merge_cover.py --force   # 文字封面页合到正文首页 → output/pdf/*.pdf
python3 tools/outline.py               # 写 PDF 书签（必须在合并之后：要补封面那 1 页偏移）
python3 tools/site.py                  # 站点首页 output/site.html
```

正文与封面分开放（`.body/` / `.covers/`）是有意的：`toc_pages.py` 从正文反查页码，得到的数字与页脚「· N ·」一致；封面页不计入页码，读者按页脚翻页就能对上目录。`qa_pdf.py` 同样只体检正文。

封面为什么单独打印：Chrome 的 `displayHeaderFooter` 是整份 PDF 生效的，没法"只在第 1 页不印页眉页脚"。所以封面做成独立的 A4 页面（`output/covers/text-<册>.html`，`displayHeaderFooter:false`）单独打印，再由 `merge_cover.py` 插到最前面——代价是物理页比页脚页码大 1，书签（`outline.py`）要补这个偏移。

## 封面与站点

**封面**：同一套栅格——顶部双色带与册号、中部一枚几何图示、下部书名与定位句、底部系列信息与五册进度点。主色沿 `青 → 蓝 → 紫 → 金 → 绿` 推进，合订本回到青金双色。

| 册 | 主色 | 图示 | 含义 |
|---|---|---|---|
| 一 | `#3AD6C4` 青 | 四向坐标 | 社会 / 行业 / 职业 / 自我四轴交于一点 |
| 二 | `#5B9BF3` 蓝 | 分层剖面 | 标准—产出—需求三层叠加 |
| 三 | `#A78BFA` 紫 | 梯队三角 | 总监 / 组长 / 一线三层 |
| 四 | `#E6B75F` 金 | 取舍支点 | 两条对角线交叉处即代价所在 |
| 五 | `#7BD389` 绿 | 复利曲线 | 前五年几乎不动，后五年陡起 |
| 全 | 青 + 金 | 五级台阶 | 位置 → 工程 → 组织 → 决策 → 成长 |

**站点**：`https://kimmking.cn/advance-book/`，物理目录 `/root/public/advance-book/`，nginx 在 `kimmking.cn` 的 server 块内加了一条 `location /advance-book/ { root /root/public; }`（与 `/report/`、`/ai/` 同一模式）。发布：

```bash
rm -rf dist/advance-book && mkdir -p dist/advance-book/{pdf,covers}
cp output/site.html dist/advance-book/index.html
cp output/covers.html dist/advance-book/
cp output/v*.html "output/全书合订本.html" dist/advance-book/
cp output/pdf/*.pdf dist/advance-book/pdf/
cp output/covers/*.jpg output/covers/*.html dist/advance-book/covers/
rsync -az dist/advance-book/ kkex:/root/public/advance-book/
ssh kkex 'chown -R root:root /root/public/advance-book && chmod -R a+rX /root/public/advance-book'
```

## 排版规则

写在 `tools/build.py` 的 `@media print` 里，屏幕版不受影响。

- A4；页边距 20 / 16 / 22mm；页眉左"程序员的进阶书"、右册名；页脚居中页码。
- 封面、目录各自独立成页；每章起新页；`h2/h3` 不与下文分离；正文 `orphans/widows ≥ 2`。
- 图：内联 SVG 整块不拆页，限高 196mm。
- 表：10 行以内整表不拆页（`table.keep`）；超过 10 行允许跨页，但行不拆（`tr`），表头跨页重出（`thead`）。
- 目录：屏幕版是左侧 sticky 目录（当前章高亮、其下小节展开），印刷版单列到章、带点线与页码；小节在印刷时强制隐藏（`aside.toc .ch.on .subs` 特异性高于 `.subs`，要给两处都写 `display:none`）。
- 版式骨架：`cover → aside.toc → article` 三个并列块。屏幕用 grid 把目录放到左栏（跨两行）、封面与正文放右栏；打印时 `display:block` 让它们按 DOM 顺序自然成页——顺序写对，打印就不用 `order`/`display:contents` 这类会干扰分页的技巧。
- 打印字号**显式写死 12pt**：早先靠窄屏媒体查询意外命中把 `body` 顶成 16px（=12pt），一旦把媒体查询改成 `@media screen` 就会回落到 10.8pt、全书少 3–4 页。

## 写作约定（摘要）

完整版见 `docs/00-全书总体设计.md` 第 6 节。

- 每章固定骨架：章前引 → 现象 → 框架 → 案例 → 方法 → 本章要点 → 思考与练习。
- 短段、加粗立论、口语化举例、少形容词；章末要点要能背下来。
- 图一律内联手绘 SVG，不引外链图片；脱离颜色也能读懂；每章至少一张。
- 代码总量控制在全书 1% 以内，只留说明性片段。
- 数字必须可复算、可溯源；假设演算必须标"假设"与基线，不用假精确。
- 案例尺度：仅保留作者已确认的两处亲历机构（淘宝、某城商行）用真名；其余机构一律泛化，同事与第三方案例一律化名。
- 同一案例全书只用一次，其余交叉引用（见 `docs/06` 第 3 节）。同一题目在两册各讲一次时，两处都要写明对方那一册只讲哪一半（例：二册 10.6 与四册第 6 章的"数据与逻辑同置"）。

## 交付前检查清单

- [x] 各册章号连续，目录与实际文件一致（12 / 12 / 12 / 10 / 10）
- [x] 交叉引用不越界（287 处"第 N 章"，其中跨册引用 45 处；越界引用均带"第二册/第三册"前缀并指向真实章号）
- [x] 同一指标在不同册不出现两个值（字数、图表数已统一到 `docs/07`，逐章复算一致）
- [x] 每个案例只出现在一处，交叉引用指向正确章号
- [x] 63 张图逐张渲染目检，越界/重叠/对比度问题已修
- [x] 素材映射表覆盖五册与第二轮扫描（`docs/06` 第 1、2、6 节）
- [x] 案例处理与一致性校对（2026-12-13）：机构名统一泛化口径，私有路径与内部项目名不出现；字数与图表数已复算
- [x] **全书统一通读**（2026-12-13）：287 处章引用逐条落到目标章核对；改 6 处指向错误的引用、5 处册名写法、3 处同一模型/同一分级的叫法不一致；补 2 处"同一案例两册各讲一半"的互指。清单见 `docs/07` 第 13.2 节
- [x] **封面**（2026-12-13）：五册 + 合订本六张 A4 封面，矢量页作各册 PDF 首页；站点另有封面墙 `output/covers.html`
- [x] **部署**（2026-12-13）：<https://kimmking.cn/advance-book/> 已上线，五册 HTML 与 PDF 全部可访问
- [x] **版式改版**（2026-12-13）：HTML 改为「左目录 + 文字型封面」，去掉了页首封面图；打印侧目录/封面顺序与页码映射重算后 0 问题
- [x] **作者 / 书签 / 主题**（2026-12-13）：封面与页脚署名 kimmking；PDF 封面换成文字版（无页眉页脚）、六份均带书签（合订本三级 68 条）；HTML 加明暗双主题，默认跟随系统、可手动切换并记忆
- [x] **导出 PDF 并检查排版**（2026-12-13）：六份 PDF 逐页量包围盒，0 处越界 / 图被切 / 标题孤行；目录独立成页且页码指向章标题；跨页长表表头重出、行不破。结果见 `output/pdf/qa-report.md`

## 已知取舍

- 合订本页脚页码是连续的（1–477，不含封面页）；单册 PDF 各自从 1 起——五册本按册独立编页，合订本只是便于整本通读的打包件。
- 封面页不印页码，也不进目录；因此 PDF 阅读器的页序号比页脚页码大 1，这是有意为之；书签已按物理页修正。
- 版本号 `20261213-v1` 是手工常量（`tools/build.py`），不是自动日期：出正式版时按 `YYYYMMDD-vN` 手动递增，`site.py` 与 `merge_cover.py` 都从那里读，避免三处不一致。
- 深色模式下内联 SVG 图版保持浅色卡片（图里自带 `#fbf8f1` 底矩形）：手绘图的墨色是固定的深灰/赭石，反色会直接毁掉可读性。
- 印刷版目录只到章。要查小节，用 HTML 版或合订本的 `总目录`（同样只到章）。
- 第一册附录 6 张表、第四册第 6 章代价清单等长表跨页时，表头会重出，但会在页尾留白——这是"行不拆"的代价，不调。
