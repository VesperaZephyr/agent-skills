---
name: latex-book-retypeset
description: 高保真重排扫描版数学书为 LaTeX，或按原书逐句、逐式审阅现有重排稿。适用于 Springer GTM、中文及自定义页码专著，覆盖公式、习题、插图和 PDF 链接的核对与修订。翻译并重排时与 mathtranslation 配合，纯翻译项目使用 mathtranslation。
metadata:
  agent_created: true
---

# LaTeX 数学书重排（Re-typeset）工程技能

## Check upstream at project start

At the first use of this skill in each project, check the default branch of
[VesperaZephyr/agent-skills](https://github.com/VesperaZephyr/agent-skills) before
starting work. Compare this skill's directory and any companion resources used
by the task with the local copy. Use the latest published instructions and
scripts after reviewing the differences. Record the upstream commit for the
project. If GitHub is unavailable, state that the update check could not be
completed and proceed with the local copy.

## 目标与范围

把扫描版 / PDF 版数学专著**高保真重排**为可编译、可检索、可跳转的 LaTeX，并按原书审阅现成重排稿。
实战来源：
- **西文**：Conway GTM 11 与 GTM 96 两册全书逐句审阅，涵盖印次差异、漏排、公式及卷末链接落点。
- **中文**：徐森林、薛春华《数学分析（第一册）》全书重排（551 页、6 章 + 前言 + 参考文献、
  40 个章节源文件、23 幅原生 TikZ、0 错误 / 0 缺字符 / 0 未定义引用 / 0 Overfull / PDF 层 `??` 0）。
- **分章页码西文**：Serre《Abelian l-Adic Representations and Elliptic Curves》全书重排
  （203 页原书 → 129 页，前言 + 4 章 + 两套参考文献 + 索引，**分章页码** I-1/II-42/B-5/Index-3，
  0 错误 / 0 未定义 / 0 重复 label，手工编号陈述环境 + biblatex sortkey 锁定原书编号）。
- **单卷连续页码西文**：Samuel《Algebraic Theory of Numbers》全书重排（原书 110 页正文 → 104 页，
  小节裸编号 `Theorem 1`/`(1)`、参考文献 [1]–[9]、习题按章编号、索引 V.2 链接；
  371 label / 846 内部链接目标 / 922 PDF Link 注释 / 110 Q.E.D.，0 错误 / 0 死链 / 链接颜色实测 (0,0,178)）。

- 适用：**原书重排（不翻译）**。四条路线：① Springer GTM 类单计数器版式（`gtmitem` 共享计数器，
  编号 `\thesection.\arabic{gtmitem}`）；② 中文书自建 cls（xeCJK + Fandol，按章分文件 + 生成器落盘）；
  ③ 分章页码专著自建 cls（`\chapcode` + 重定义 `\thepage`，手工编号陈述环境）；
  ④ 单卷连续页码、小节裸编号专著自建 cls（按关键词分计数器 + 按节重启、只锁分部起点的 `\folio`）。
  图形按下文「普通数学插图」分流：可编辑重绘用原生 TikZ；保真复用可保留原书矢量 PDF。
- 翻译并重排：用 [mathtranslation](../mathtranslation/SKILL.md) 处理术语、译文保真与语言校订，同时执行本技能的重排与成品验收要求。若配套技能不可用，仍执行下表和终检。纯翻译由 mathtranslation 负责。

## 何时使用

- 用户说「重排某书」「把 PDF 排成 LaTeX」「补交叉引用」「修 overfull」「公式编号错位」「OCR 乱码」。
- 用户要求按原书逐句、逐式校勘现有重排稿，或审计全章、全书的内容保真度。
- 接手一个重排项目，需要先建立纪律红线再动手。
- 编译出现 `multiply defined` / `undefined references` / 编号错位 / 大量 overfull。

## 硬性纪律（红线，动手前确认）

| 项 | 要求 |
|---|---|
| 行尾 | 按工程的编码与行尾约定。Conway 工程的 `.tex/.cls/.py` 用 CRLF、UTF-8 无 BOM |
| 构建 | 需要修订或成品验收时走工程的实际构建入口，直到目录、编号、引用和索引收敛。XeLaTeX 示例见[构建与终检](references/verification.md) |
| 质量红线 | 0 编译错误、0 未定义引用、0 缺字符、新增章节 0 overfull |
| 内容来源 | **以原书 PDF 图像为准**，OCR 仅作检索索引 |
| 改内容 | 生成器工程改生成源并重新生成。直接维护 TeX 的工程改真实源文件 |
| 编号 | 先按原书选路线：GTM 用 `gtmitem` 共享计数器；手工编号专著或试卷可用原始显示号 + 隐藏锚点计数器。不得为连续性擅改原号 |
| 公式 | 未编号行间公式用裸 `\[\]` / `align*`，或 `equation\notag`；**严禁**给它们编号 |
| 交叉引用 | 建立稳定标签。书内可解析的章、节、陈述、公式、图表、习题和文献条目引用须可点击，保留原显示号。逐章盘点待回填项，合稿后核对剩余裸引用与最终 PDF 落点 |
| 中文标点 | 中文数学正文默认用英文半角标点，含标题、陈述、图表题注、习题、脚注及公式中的中文说明。按正常英文标点间距排版。用户或工程明确指定其他体例时按其约定验收 |
| 行间公式版式 | 按数学关系选择对齐点。多行等式链沿主要关系符对齐，分情况、并列公式和单式折行按结构排版。对照原页与最终 PDF，保留编号、标签与引用 |
| 图形 | 重绘优先原生 TikZ/PGFPlots；原书有可靠矢量图时可直接保留矢量 PDF。禁止把矢量图先转 PNG 再声称无损；原书本身的位图须记录原始限制 |

既有 Conway、徐森林项目仍遵循其项目规定：CRLF、UTF-8 无 BOM，生成器项目修改生成源；构建遍数和清理辅助文件依各项目现行构建纪律执行。不得把这些项目约定推广到所有工程。

## 原书页码映射

按实际扫描分段核对印刷页和 PDF 物理页。核实连续区间后才加固定偏移；章界、前置与卷末附页按实定位。

重排开工时同步建立稳定的来源映射台账：记录原书版次/勘误、源 PDF 哈希、书页与物理页偏移、
范围、构建入口，以及源内容单元到生成器/TeX 标签的对应关系；索引父子层级与原书页码也从此时
留档。默认按章节和内容类型盘点，用户要求逐句审阅或对象高风险时再细化到句子/单个公式，
避免为普通任务制造过细台账。每次构建后更新最终 PDF 页码映射；布局变化时只重做受影响单元的
页图与链接落点，不把旧版 PDF 的位置证据直接沿用。字段建议见
[开工来源映射流程](references/parallel-retypeset.md#重排开工时建立来源映射)。
可用共享脚本 `../mathtranslation/scripts/review_ledger.py` 生成覆盖表、内容单元表和版本状态报告；
它只检查台账与证据新旧，不替代源书对照。

## 现有重排稿逐句审阅

按原书逐句、逐式审阅时，读[内容审阅流程与 Conway 复盘](references/content-audit.md)。核印次与实际扫描范围，冻结校样，从原书查校样遗漏，再从校样回查增写和错配。全书任务分别核完两份文件的物理页覆盖，并核实目录在 PDF 中的实际落点。索引和符号表按下文「索引专项审阅与回归」确定审阅深度。交接示例作为已知线索纳入连续对读。

只审阅时交付覆盖台账、差异与图证。任务包含修订时，用工程真实入口修改和重建，按新校样复查受影响的正文、页码和链接。源文件身份、当前审阅范围及未决项逐一注明。

需要对外交付「原书 vs 重排」对照页图、进度汇报图或逐句审阅的定位图时，读[原书—重排对照材料](references/evidence-comparison.md)。扫描件无文字层时先做单调对页配对，再取图、裁同一处内容、按墨迹行带量出标注坐标；对照图只说明同位置同内容，不当作数学正确性的证据。

**手写原稿。** 遇到淡墨、插写、疑难上下标或跨页续句，读[手写原稿细读与双向校勘](references/handwritten-notes-retypeset.md#手写原稿细读与双向校勘)。先看整页确定归属，再用重叠条带逐行辨读，分别记录可见字形、候选读法和数学依据。

## 普通数学插图：保真、可读与逐图验收

本节适用于曲线、曲面、向量场、坐标网格、定向/边界、分面几何图等；
交换图继续执行下一节的逐边审计。使用两技能共用的
[插图修复流程](../mathtranslation/references/illustrations.md) 和
[全书原书—译稿对账流程](../mathtranslation/references/figure-audit.md)，不要机械套用某一本书的裁框或缩放比例。
使用 scripts/figure_page_pair_review.py 按图号生成整页对照：传入实际放置页清单
（id,pdf_page，物理页码从 1 开始），让浮动图、拆分续图也进入映射。它只建立
题注/页码导航，不判断图形正确。scripts/figure_size_review.py 依据逐图清单和
最终 PDF 输出实测尺寸、页面总览及可读性候选，并在 summary.json 记录输入哈希。
先看全部含图页，再用提示页缩小复核范围，最后打开完整页面和相邻页判断；信号可
重叠或误报，未提示页仍须覆盖。更新 PDF 或清单后重跑。字号、图高和矢量匹配只是
人工核查线索，不是合格判定。

绕排图不要凭单个简单页面推断稳定性。候选版式须用实际文档类、字体、图注和邻接正文试编，覆盖长段、行间公式、定理/证明、列表、节标题，以及自然和显式分页；检查完整页面与后续页的行宽、缩进、阅读顺序和浮动位置。编译无错不代表绕排可靠。

先独立盘点原书与实际构建链中的图，再建逐图台账，记录物理页/裁框、图号、
所有子图、标签、箭头/定向、源资产、最终 PDF 页与验证证据。相同数量或相同文件名
不能排除「错图替代了正确图」；核对相邻图，尤其同页多图及左右侧排图注。

优先保留原书可靠的矢量内容；需中文化、统一字体或修复几何时用原生 TikZ/PGFPlots
重绘。重绘前列出可见数学事实：坐标/曲线关系、向量端点、水平集条数与数值、
定向、边界符号、遮挡和投影。不得为美观改变这些事实。复杂曲面与场图不应退化成
含义相近的示意图。重新排布子图须保留阅读顺序、比例意义与连接关系。

400 DPI 渲染只是位图；真正矢量复用须保留 PDF 路径/字形/透明度，并复查输出。
绘图包给出的路径包围框可能含曲线控制点或受内部裁切约束，既不能盲目取并集，
也不能把它与裁框相交直接当成截断证据。自动裁图只生成候选；必须目视核对
完整原页、候选图、最终书页。对裁切的 PDF 图在 `\includegraphics` 中显式启用 `clip`，并检查越出 PDF 页面框的文字或路径没有漏进最终书页；单独渲染裁图时看不到溢出，不代表 TeX 插入后一定裁净。保留细箭头、远处标签、子图标号与适当安全边。

图幅由最终字号与页面空间决定，不设全书统一宽度下限/上限；宽度使用局部
`\linewidth`，保持纵横比。密集分图可放大或重排，不能靠裁掉边缘/标签来缩小。
全书交付须逐图有最终页对应关系；编译通过、256 个图号对应 256 个文件、
像素相似度高，都分别不能代替内容、覆盖率和目视验收。

图幅由最终标注大小、图题、同页正文与相邻图共同决定。图浮动页或局部页面明显留白时，
可以利用空间放大；页高或周边正文挤压使图显得过小时，可移至独立浮动页、调整前后文位置，
或在数学关系允许时重排独立面板并用续图承接，不要为塞进当前页而一味缩小。分面后须确认
每一面仍可独立理解，并保留面板顺序、共同尺度、连接箭头、图号、标签与引用。连成一体的图
不要为放大而截断，应考虑合适的大页面或忠实重绘，并比较新增页数、留白与清晰度。调整后
查看完整页及相邻页，确认图题、段落顺序、编号链接和分页。检查实际内容边界：PDF 盒子虽占满
版心，内部空白仍可能让主体显小；天然窄图也不应强行放大。尺寸工具的匹配和字号估计都可能
失败或受上下标、轮廓字与非主标签影响，只能提示人工复核；高度不含图题，也不判定位图清晰度。

## 交换图与箭头保真审校

节点—态射图、元素追踪、正合列和复形网格统一按
[交换图审计技能](../latex-array-diagram-audit/SKILL.md)执行；普通几何插图和公式矩阵仍分别分类。
该技能集中维护双清单、逐边规格、完整标签、头/尾/杆样式、放大取证及最终页验收。
一般图用`tikzcd`，经原图确认的矩形截取格图/透视示意可用原生TikZ，不强制套同一绘法。

连续或整书审阅读[覆盖与闭合流程](../latex-array-diagram-audit/references/review-workflow.md)，
执行命令见[共用工具](../latex-array-diagram-audit/references/reusable-tools.md)。
本工程若由生成器落盘，精确修复目标应为生成器，再assemble及构建；不把此约定推广到直接维护TeX的项目。
冻结成功PDF供只读审阅，主持者串行合稿/构建；重排后刷新物理页和裁框，旧结论需经明确页对衔接。

配套技能不可用时，仍从原书与重排稿分别列节点出现位置和边表，盘点真实构建链及宏，
核对端点、头/尾/杆、上下标和逻辑标签；保留零行列、省略区与续接。
实际打开原书整图和最终书页，记录哈希及具体未决；无法目视时参考
[无视觉核验](../latex-array-diagram-audit/references/no-vision-verification.md)或记录同等结构/几何证据，
不以编译或OCR文字代替视觉验收。

图审中发现同族缺陷时，按原书逐例复核，不能将同名箭头一概批量修改；碰撞修复和提案复核的具体方法见[连续图审细节](../latex-array-diagram-audit/references/continuous-review.md#同族缺陷与碰撞修复)。自动修改须保留项目既有编码、BOM与行尾；例如 Python 处理 CRLF 时注意通用换行转换。全书标点体例和作者待定疑点单独登记，不在局部图审中擅自统一。

## 关键坑位速查

完整表见 `references/pitfalls.md`。最高频：

- **PDF 双层文本陷阱**：原书内嵌 `HiddenHorzOCR` 隐藏文字层，`get_text()` 混排吐乱码
 （`Jf`=ℋ、`&i(`=ℬ）。公式必须 `get_pixmap` 渲染目视确认。
- **编号公式共享计数器**：编号行间公式用 `gtmeq`（推进计数器）；左侧空白的号用 `equation\notag`
  （不推进）。裸 `equation` 会掉进 equation 计数器渲染成章号。
- **Claim 按章编号**：第一/二章 `claim*` 无号，第三/四/九章 `claim` 带号。
- **不要凭语义加环境标签**：原书大量裸段落，误包 `remark` 会吃掉编号、顶高后续全部条目。
- **交叉引用 A–E**（详见 `references/crossref.md`）：`\item` 前 `\gtmtarget` 错位、习题块两种写法、
  正则 `\\S` 误伤、批量补空格二次替换 + 陈旧 .aux 假错误、补零章号 / 空 `\ref{}`。
- **裸编号书链接化**：裸 sec.item 引用是主体例时，audit_text_refs 只报关键词引用——
  用 label 键清单驱动的链接器（键未命中不替换）；尾随断言放行句号；
  tikz 几何语句整段屏蔽；交付前跑 audit_label_numbers.py 核对 label 名与渲染号
  （抓漏排/跳号未实现/计数器漂移，详见 crossref.md §8）。
- **`\pagestyle{empty}` 泄漏（全书页眉页码丢失）**：扉页文件设 `\pagestyle{empty}` 却从不恢复，
  致**全书所有续页无页眉无页码**。`\thispagestyle` 只影响首页，须在章/前置/文献/索引各头宏里
  显式 `\pagestyle{fancy}` 恢复（详见下文「分章页码专著专项」）。

## 分章页码专著专项（`\chapcode` 版式）

Serre 类原书**每章页码独立起算**且带章前缀（I-1…I-30、II-1…II-42、B-1…B-8、Index-1…Index-3），
自建 cls 比 GTM 共享计数器路线多一整类坑，完整版见 `references/chapcode-retypeset.md`。最高频五条：

| 症状 | 正解 |
|---|---|
| 全书续页无页眉无页码 | `front/titlepages.tex` 的 `\pagestyle{empty}` 泄漏；在每个头宏（`\chapterhead`/`\fmhead`/bib/index）内显式 `\pagestyle{...}` 恢复，**不能只靠 `\thispagestyle`**（只管首页） |
| 页码格式被 `\pagenumbering` 重置 | kernel `\pagenumbering{roman}` 重定义 `\thepage`；须把「打印格式」与「计数」分离，每次 `\pagenumbering` 后重建 `\thepage`/`\theHpage`（后者 = 打印页码，使锚点与页码一致） |
| 前置 folio 反复跳页 / 打印两次 | `\fmhead[folio#]` 只在目标 folio **>** 当前值时才 bump（只进不退），避免向前跳页 |
| 陈述编号与原书不符 | 原书**手工编号**（有号/无号混排、常重新起数）：用「手工编号参数 + 隐藏锚点计数器」，`\begin{stmt}{LEMMA}{3}`，无号则第二参空 |
| biblatex 编号打乱原书顺序 | 自定义排序模板 + 每条 `sortkey` 字段，把 `refnumber` 锁死原书 [1]–[88] |
| 分 category 打印**恰好丢每条 category 的末条** | `\addtocategory` 的**收尾 `}` 另起一行** → TeX 把换行读成空格，末键变 `xxx␠`，biblatex 记进 `.aux` 后匹配不到条目。修：末键行尾加 `%` 吞换行。**先查 `.aux` 的 `\abx@aux@category{...}` 有无尾空格**（`defernumbers=true` 修不了） |
| 目录页码是死链 | hyperref 部分页不生成 `page.<folio>` 目标；改用 `\hyperref[<条目自己的 label>]`（章 `chap:I`/节 `sec:I.2`/文献 `bib:main`），`\@ifundefined{r@…}` 兜底回退 `\hyperlink{page.<folio>}` |

分章页码书的**页眉四类约定**（照原书逐类核对，`references/chapcode-retypeset.md` 有完整表）：
正文各章（偶页书名/奇页章短题）、前置部分（节名取代书名）、正/补充参考文献、索引（两侧仅外侧裸页码）。

## 小节裸编号专著专项（Samuel 类）

单卷、连续阿拉伯页码、陈述**按关键词分计数器并按节重启印裸号**、公式按节重启印 `(1)`、
参考文献 `[n]`、习题按章编号的书，完整版见 `references/samuel-style-retypeset.md`。最高频九条：

| 症状 | 正解 |
|---|---|
| 有名字的陈述后编号错位（Proposition 3 印成 2） | statement 包装器必须**无条件** `\refstepcounter`，可选参数只负责打印名字 |
| 逐页对不上扫描页 | 不要逐页强排；只在章/Supplement/Exercises/Bib/Index 起点调 `\folio{n}`（只进不退） |
| 页眉要显示本节在页内的节号区间 | `\pagefirstsec` + `\afterpage` 记上一页第一节；verso `folio｜章名｜§§ c.a–c.b`，recto 反向 |
| 外部文献章号被误链（`[1], Algèbre, Chapter VI`、`Chapter V of [9]`） | 按 `[n]` 与 `Chapter` 的近邻、`of [n]`、`\emph{Algèbre}` 三条规则排除，先保护 `\divhead{Chapter X}` |
| 参考文献 `[n]` 点不动 | `\item[\textbf{[n]}] \phantomsection\label{bib:n}`；正文 `\hyperref[bib:n]{[n]}`（显示文本锁死） |
| 习题引用链不上 | `\exitem` 内 `\refstepcounter{exno}` + `\label{exer:章.n}`；每章 `\exchap{X}` 重置；Review Problems 用 `R1/R2/R3` 防与末章重号 |
| 列表条目 `(1)(2)` 无锚点 | `\item\label{prop:c.s.i}`；正文仍写 `\hyperref[...]{(1)}`，因 enumerate 的 `\ref` 不带括号 |
| 裸引用审计满屏假阳性 | 必须**整段**屏蔽 `\hyperref[...]{...}`（花括号配平）；`\[...\]` 屏蔽要 `re.S` |
| `.aux` 报 label 不存在 / 颜色源码与 PDF 不符 | `\newlabel` 用配平解析（条目值形如 `{{(1)}}`）；颜色用 300 dpi 采样 Link 矩形断言 `(0,0,178)` |

构建：cls 用了 `fontspec` 时 `pdflatex` 必失败（`fontspec requires XeTeX or LuaTeX`），
用 `lualatex`/`xelatex`；`latexmk` 残留 fdb 仍可能拉 pdflatex，必要时直接调用。

## 中文书（xeCJK）专项

中文数学书重排有一整类西文书遇不到的坑，完整版见 `references/cjk-retypeset.md`。最高频五条：

| 症状 | 正解 |
|---|---|
| TikZ `\draw/\fill/\path[domain=…] plot (…)` 解析失败 | 改 `plot[smooth] coordinates{…}`，坐标由 `scripts/gen_tikz_curve.py` 在 Python 里算好注入 |
| `Missing character: … (U+6685) in font FandolSong` | Fandol 全字族缺生僻字；cls 加 `\newCJKfontfamily\zmbhan{SimSun}` 回退族，正文 `祖{\zmbhan 暅}` |
| 纯 CJK 行 2–3pt Overfull，`\hspace{0pt plus 3pt}` 无效、`plus 1fil` 出巨隙 | `\tracingparagraphs` 先诊断；正解是局部 `\begingroup\xeCJKsetup{CJKglue={\hskip 0pt plus 1pt}}…\endgroup` 均匀松排 |
| 密集刻度标签重叠（`2n` / `2n+1` / `2n+2`） | 照原书用「错落下沉」或「斜引线」两种布局，勿硬挤一行 |
| 全书出现 `\extref{6.3.2}` 纯文本引用 | 目标章节落盘后**回填**为 `定理~\ref{thm:6.3.2}`，且**只改生成器源头**再重新落盘 |

中文书另有三条易误判为缺陷的「正常现象」：
`xelatex fatal: memory exhausted`（瞬时内存压力，重跑即过）、
正文末尾空白页（`\makebibliography` 内 `\cleardoublepage`，与原书奇偶一致即预期版式）、
底料 OCR 跨页截断漏题（须对照影印页逐题点数）。

## OCR 数学字体与行内/行间字形专项（Deligne 复盘）

OCR 转写的普通数学变量在行内与行间一律恢复数学斜体；描述性下标、命名算子和语义字母表
按原书保留正体。完整流程见 `references/math-font-retypeset.md`。

| 症状 | 正解 |
|---|---|
| 同一变量被写成 `\mathrm{X}` / `\text{X}` / `\mathbf{X}` / `\hbox{X}` | 在行内、行间共用的 OCR 转换入口还原为数学斜体；描述性下标与命名算子不动 |
| `\mathbb` / `\mathcal` / `\mathfrak` / 多字母 `\operatorname` 被误当缺陷 | 属语义字母表与命名算子，列为 PROTECTED，不批量改 |
| `\mathop{\mathrm{c}\ell}`、篇号 `(\mathrm{V}.x.y)` 等原书正体 | 逐处裁决并写入工程允许清单，禁止全书一刀切替换 |
| 批量替换后声称单字母包装“清零” | 用 `scripts/audit_math_fonts.py <源> --allow <清单> --strict` 做回归，并比较错误/缺字/引用/overfull/链接数 |
| 成品字形只凭目视、没有证据 | 每篇分别取行内与行间样本，用 `scripts/sample_math_glyphs.py` 渲染局部图并绑定成品哈希与物理页，逐样本核斜体、上下标与算子间距 |

## 交叉引用补全（七轮递进）

正文硬编码引用（Theorem X.Y / (2.3) / Exercise N / Section N）→ 超链接 `\ref/\eqref` 的完整策略，
见 `references/crossref.md`：先规范化 label 命名（`kind:c.s.i`）、补 `sec:`/`exercise:` label，
再跨章 → 章内括号 → 章内裸编号逐轮转换，每轮编译验证。

单卷裸编号书另有三类 `crossref.md` 未覆盖的对象：**参考文献 [n]**（锚在条目行、正文用
`\hyperref[bib:n]{[n]}`）、**按章习题号**（`exer:c.n`，Review Problems 另用 R 前缀）、
**陈述内列表条目 (1)(2)**（`\item\label{...}`）。另有两类必须保留纯文本：外部著作自身的
Chapter 号、原书笔误（如 “§4, Proposition 2” 而该节只有 Proposition 1——保留印刷字，
链接指向真实目标并记入 `STATE.md`）。详见 `references/samuel-style-retypeset.md`。

## 配套审计技能（已安装，按需调用）

- `latex-eq-numbering-audit` — 编号公式与原书逐项核对
- `latex-display-layout-audit` — 行间公式版式（over-wrap / 假对齐）
- `latex-footnote-fidelity-audit` — 脚注是否全部落地
- `latex-ocr-math-defect-audit` — OCR 静默毁坏的数学
- [交换图审计技能](../latex-array-diagram-audit/SKILL.md) — 旧式图候选盘点、逐边方向/钩/双头核验、样式覆盖检查与无视觉证据流程
- `latex-bookmark-anchor-audit` — PDF 书签锚点
- `mathtranslation` — xelatex/biber 编译与视觉验证（references/build-verify.md）

### 行间公式与段落连续性

- **首次重排：**同一段的引导句、行间公式及续句之间只换源码行，删去 OCR 或转录产生的空行。列表项以公式开头时，列表标记与公式也直接相接。确为新段时按底本保留段界。
- **审阅：**运行 python <技能目录>/scripts/audit_display_paragraphs.py <TeX 文件或目录>。按原书核对每个候选，优先看列表项、连续公式和跨页续句。工具只报告位置，章内自定义显示环境及同一行内的定界符需另查。生成器项目在生成源修正。
- **验收：**确认候选已修复或有保留段界的依据。查看最终 PDF 中公式前间距、同段续句缩进、列表标记与公式的距离，以及跨页接续。分页变动后复核目录、书签和索引跳转。

## 验收门槛

成品构建验收见[构建与终检](references/verification.md)，检查错误、缺字符、重复标签、未定义引用、死链及项目约定的编码。习题按原书逐题核对内容与编号，登记原印跳号。逐句审阅另验原图对读和链接语义。

完整重排、翻译并重排及整书成品终审都须执行[正文引用、标点与行间公式终检](references/verification.md#body-review)。
开工时定标签、中文标点体例和多行公式排法，分章时记录未决，合稿后按最终构建产物关闭三项。
逐章覆盖与未决项必须可追溯。构建通过后仍须完成这三项审阅；证据不足时报告未验范围。

中文书额外三项（用 `scripts/verify_cjk_book.py main.pdf --log main.log --bib-page N` 一次跑完）：
PDF 文本层 `??` 0 处、`Missing character` 0 处、回填后的引用在 PDF 中确实解析为编号（而非原文）。

分章页码书额外一项：用 `scripts/dump_page_heads.py main.pdf` 逐页 dump 顶/底文本带，
断言**每一续页**都有页眉与页码、**每一首页**无页眉而底部居中裸页码，且页码格式（I-2 / B-5 / Index-3 / 罗马数字）正确。
目录页码超链接另用 `--check-toc-links` 断言 `page.*` 命名目标全部解析。

单卷裸编号书额外两项：`scripts/audit_internal_links.py` 断言全部 `\ref/\eqref/\pageref/\hyperref`
目标 0 缺失（不要只查 `\ref`）；`scripts/check_link_color.py main.pdf --expect 0,0,178` 用像素采样
断言链接颜色（源码里的 `colorlinks` 不算证据）。裸引用扫描用 `scripts/audit_bare_xrefs.py`，
残留项必须逐条判定是「列表标号/外部文献」而不是引用。

OCR 数学转写书额外两项：`scripts/audit_math_fonts.py <源> --allow <允许清单> --strict`
确认无未裁决的单字母正体包装（已核实的正体例外登记在允许清单，不批量清除）；
每篇以 `scripts/sample_math_glyphs.py` 分别取行内与行间样本，台账绑定成品哈希与物理页，
逐样本目视核数学斜体、上下标、算子间距与正体例外。详见 `references/math-font-retypeset.md`。

## 关键脚本

- `scripts/figure_page_pair_review.py`：按图号建立原书与重排 PDF 的整页配对，支持实际放置页清单；只提供页面导航，不验证图形内容。
- `scripts/pair_page_by_text.py`：扫描件无文字层时用逐页 OCR 文本对重排页做单调对齐配对（12-gram + 数字加权 + 前缀最大值 DP），输出 `pairs.json`；低分项须人工复核。
- `scripts/make_compare_crops.py`：按归一化框裁出同一内容块并降采样，打印墨迹行带表与可直接粘贴的高亮 CSS 坐标。
- `scripts/figure_size_review.py`：测量最终 PDF 图形尺寸、生成含图页总览和人工复核候选；不输出通过判定。
- `scripts/audit_text_refs.py`：扫描 `.tex` 列出尚未 `\ref` 化的硬编码引用（开工清单，不改文件）。
- `scripts/audit_label_numbers.py`：label 名编号 ↔ 渲染号一致性核对（抓漏排/跳号未实现/计数器漂移）。
- `scripts/rebuild_exercise_labels.py`：安全重建 `exercise:c.s.i`（默认 dry-run，正确处理同行
  `\gtmtarget` 与手工习题块）。
- `scripts/gen_tikz_curve.py`：xeCJK cls 下 `plot[domain=…]` 不可用，用它把参数 / 笛卡尔 / 极坐标
  曲线算成 `plot[smooth] coordinates{…}` 字面量（`--wrap` 直接输出完整 `\draw`）。
- `scripts/verify_cjk_book.py`：全书终检器（`??` 残留 / 书签条数 / 回填引用落点 / 参考文献条目 /
  缺字符），任一硬门槛不过即 exit=1；交付前必跑。
- `scripts/dump_page_heads.py`：分章页码书页眉/页码终检器。逐页 dump 顶/底文本带，报告每页的
  running head 与 folio；`--check-toc-links` 另断言目录 `page.*` 命名目标全部解析。
- `scripts/audit_internal_links.py`：把 `\ref/\eqref/\pageref/\hyperref[...]` 全部对 `main.aux`
  核验（`\newlabel` 花括号配平；自动跳过 `work/bak/render/build` 备份目录），有缺失即 exit=1。
- `scripts/audit_bare_xrefs.py`：先整段屏蔽已链接文本、数学、`\item[...]`/`\pdfbookmark[...]`
  等可选参数，再枚举裸 `Theorem 3` / `(4)` / `[3]` / `exercise 8`，输出 STMT/PAREN/FORM/BIB/EXERC 计数。
- `scripts/check_link_color.py`：渲染 PDF、对每个 Link 矩形做非白像素直方图，断言链接文字颜色；
  `--expect 0,0,178` 对应 `blue!70!black`，防 `\hypersetup` 后写覆盖。
- `scripts/unify_punct_halfwidth.py`：全角→半角标点统一（`--report` 先统计、`--apply` 落盘留备份）；
  默认跳过 verbatim 与 % 注释（`--punctuate-comments` 连注释），映射表可 `--map k=v` 扩充。
  放在合并后、图审前的独立收编遍。千图大章的分片矩阵/缺陷族扫描/字形杆碰撞检测
  见交换图审计技能的 reusable-tools.md。
- `scripts/audit_math_fonts.py`：列出单字母正体/文字盒包装候选（默认 REVIEW/ALLOW，
  `--show-protected` 列出语义字母表），支持允许清单与 `--strict`；只读，不改源文件。
- `scripts/sample_math_glyphs.py`：按 TSV 在最终 PDF 上裁行内/行间字形样本，
  生成逐样本 PNG、按篇拼图与绑定成品哈希的台账；只生成证据，不判定正确性。

## Resources

- `../mathtranslation/references/illustrations.md` — 两技能共用的普通数学插图保真、裁切、尺寸、绕排与页面验收流程
- `../mathtranslation/references/figure-audit.md` — 全书原书—译稿逐图对账流程
- `scripts/figure_page_pair_review.py` — 按图号建立整页配对，支持实际放置页映射
- `scripts/figure_size_review.py` — 最终 PDF 尺寸测量与人工复核候选
- `scripts/pair_page_by_text.py` — 扫描件 ↔ 重排页单调配对（OCR 文本 12-gram，低分需复核）
- `scripts/make_compare_crops.py` — 对照图裁切 + 行带坐标 + 高亮 CSS
- `references/discipline.md` — 文档类 / 计数器速查、页码映射、文献区排印参数
- `references/pitfalls.md` — 西文书全部坑位（OCR / 编号公式 / Claim / 环境标签 / overfull / 交叉引用 A–E）
- `references/cjk-retypeset.md` — **中文书专项**（TikZ 曲线 / 缺字回退 / CJKglue 松排 / 标签重叠 / extref 回填 / memory exhausted / biber 书目 / 单一落盘出口）
- `references/math-font-retypeset.md` — **OCR 数学字体专项**（行内/行间统一转换入口 / 语义正体保护 / 命令边界与允许清单 / 编译回归 / 成品字形证据台账）
- `references/chapcode-retypeset.md` — **分章页码专著专项**（`\chapcode` 页码机制 / `\pagestyle{empty}` 泄漏 / 四类页眉约定 / 手工编号陈述 / biblatex sortkey 锁定 / 目录页码超链接）
- `references/samuel-style-retypeset.md` — **单卷裸编号专著专项**（按关键词/按节重启编号、`\folio` 只锁分部起点、页眉节号区间、外部文献章号排除、`bib:n` 与 `exer:` 锚点、列表条目引用、`.aux` 配平解析、链接颜色像素验收）
- `references/handwritten-notes-retypeset.md` — **手写笔记重排专项**（扫描 PDF 误报加密 / 手写交换图 OCR 压碎须逐图重画 / 手写 OCR 字符级误识 / 物理页偏移实测 / 手工编号陈述锚点 / 可选参数位置 / plain 页眉 / 记号统一表）
- `references/evidence-comparison.md` — **原书—重排对照材料**（无文字层扫描件的对页配对 / 同一内容裁切 / 墨迹行带量标注坐标 / 对照图的诚实边界）
- `references/crossref.md` — 交叉引用七轮补全策略 + 习题重建算法 + 保留纯文本清单
- `references/verification.md` — 构建命令、验收清单、CRLF/BOM 检查
- `scripts/audit_text_refs.py` — 硬编码引用扫描器
- `scripts/rebuild_exercise_labels.py` — 习题 label 安全重建器
- `scripts/gen_tikz_curve.py` — 参数/笛卡尔/极坐标曲线 → `plot[smooth] coordinates{…}` 片段
- `scripts/verify_cjk_book.py` — 全书终检（PDF 层 `??` / 书签 / 回填引用落点 / 参考文献条目 / 缺字符）
- `scripts/dump_page_heads.py` — 分章页码书页眉/页码 + 目录页码超链接终检器
- `scripts/audit_internal_links.py` — 全部内部链接目标（`\ref/\eqref/\pageref/\hyperref`）对 aux 核验
- `scripts/audit_bare_xrefs.py` — 屏蔽已链接文本后的裸引用枚举（STMT/PAREN/FORM/BIB/EXERC）
- `scripts/check_link_color.py` — PDF Link 矩形像素采样，断言链接颜色（默认 `0,0,178`）
- `scripts/unify_punct_halfwidth.py` — 全角→半角标点统一（report/apply 两态，默认豁免注释与 verbatim）

## 中文回忆版试卷合集

多校多年试卷、各卷独立题号与分值、重排同时审题时，读取 [回忆版试卷专项](references/recalled-exams.md)。必须分开识别错误与原题错误，检查被 OCR 丢弃的页眉页脚是否藏着题号；未完成逐题证明时不将首轮初筛写作全题已证正确。

## 有界并行与页级 OCR 来源

全书任务需要缩小单个代理上下文时，参阅[有界子代理、OCR页级来源与索引映射](references/parallel-retypeset.md)。包含文件所有权、代理中断交接、修订表查重、数学字体与陈述范围、PDF 哈希绑定验收，以及 Ahlfors 底稿中跨页段落搬移、分卷局部页号重启、一块多图、索引语义分组终审、疑点定案、脚注跨页复核和编辑性校勘留痕的已验证方法。

## 索引专项审阅与回归

**重排时同步准备。** 开工时建一次原书索引清单，按被引正文分配给相应章节。转录定义、讨论、习题和脚注时顺手核对已定位条目、写入索引标记，并用同一原书键登记正文锚点。章末用索引对账工具找漏项与未决项，跨章参见在合稿时核对。稳定构建后回填实际页码与链接。详见[重排时准备索引](references/parallel-retypeset.md#index-during-retypeset)。

**先定审阅深度。** 普通整书审阅默认完成索引结构、缺项候选、页码与链接的全量批查，并抽查正文语义。优先核对漏项、错页、同词异义和一批词条集中跳到章首等异常。抽查兼顾主索引和符号索引、卷首罗马页码、分章页码、页码区间、脚注、定义粗体及 `see/see also`。发现成组缺陷时扩查该类。用户明确要求索引逐条核对、完整复原或逐条验证落点时，才按每一引页核实正文语义。术语或局部版式改动只复核关联词条及受影响的目标。

**先批查，再翻疑点。** 复用已有来源映射、正文审阅证据和当前校样。原书索引只建一次清单，按「索引类别＋完整父子路径＋原引页、区间或参见目标」登记；统一处理 OCR 异名、跨栏续项和确证重复，保留原页证据。用同一轮构建产物批量比较原书清单、源码标记、`.idx/.ind` 和 PDF 的可见页码与链接，生成漏项、错位和歧义清单。先批量定位正文候选，再对原书页图处理疑难；字面命中只作线索。相同源页或讨论区间可共用一次对读，每条记录仍须有各自的结论。已核语义在内容和标记未变时复用，重新分页后刷新受影响的页码和实际链接。

**按同一张表收尾。** 所有批次更新同一清单，交接只派尚无结论的条目。按唯一记录计算待核量，禁止相加历史批次数；审阅、修订和成品验证分别记状态。普通审阅完成批查、抽查和本轮异常归类后即收尾，报告已覆盖的深度和未逐项验语义的范围。专项以清单逐条有结论为完成条件，缺证据的条目标未决。索引批查安排在首轮，正文审阅不等待索引疑项逐条收尾。

全面索引审阅和修复读取[共用索引审阅流程](../mathtranslation/references/index-audit.md)。可用其 `scripts/index_records.py` 检查结构冲突和同轮合并索引记录的收敛，用 `audit_related_indexes.py` 找术语关联项。合并已确认的修订，在实际源文件或生成器中一次预检应用，按项目入口重建。用最终 PDF 批查条目和链接，对改动及异常落点做定向复核。条目数、源码命中或链接存在均不能证明语义覆盖。


### 可复用的索引对账工具

专项终审采用[共用总账及成品取证流程](../mathtranslation/references/index-review-ledger.md#final-evidence)。按最后一版 PDF 独立登记可见索引，分别记录正文语义、显示字重、实际链接及版面。分章或重复页标签须同时核对所属分部和物理目标页。原书的引页可能在重排后合并，改名或分拆的入口须按正文语境逐项确认。普通整书审阅仍按上文确定深度。

- `python <技能目录>/scripts/compare_index_ledgers.py source.tsv target.tsv` 输出 UTF-8 TSV。两个输入均用 `index`、`path`、`locator` 三列记录索引类别、完整父子路径及原引页、区间或参见目标。先依据原书统一层级和别名。目标表用同一原书键回填，重排页码、TeX 位置及 PDF 落点写入可选的 `evidence` 列。已有人工结论可写在目标表的 `semantic_status` 列。
- 先处理 `source_only` 与 `target_only` 候选，再结合证据查看 `paired` 中的疑点。重复键报出文件和行号，统一归并后再运行。`paired` 仅表示同键配对。脚本依赖已建立的原书映射，无法从 OCR 或重排页码自行推断对应关系，也不判定语义或链接正确性。
- 从当前构建提取索引记录时，复用 [共用索引审阅流程](../mathtranslation/references/index-audit.md) 中的 `index_records.py` 检查结构冲突和收敛，复用 `audit_related_indexes.py` 查术语关联项。重建后更新目标证据再对账。

窄版心及左置公式编号的专著可参考 [窄版心排版实例](references/narrow-ams-retypeset.md)，其中尺寸和编号仅为案例。需要 XeLaTeX 与 Biber 四步构建时，可在项目目录运行 `python <skill>/scripts/audit_log_4pass.py main.tex`；构建入口、警告容许范围及最终 PDF 验收仍依项目确定。`--allow-overfull` 只报告而不将 overfull hbox 视为失败。
### 索引链接批查命令

重排项目可直接使用 [共享索引链接工具](../mathtranslation/references/index-review-ledger.md#索引链接批查工具)，以最终 PDF 和独立成品总账为输入。分章页码或标签重复时按输出的目标物理页和章节复核。
