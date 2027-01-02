# 纪律与速查：LaTeX 数学书重排

## 文档类 `gtm96.cls` 速查（Springer GTM 原版式范例）

- 版心 / 字体 / 页眉页脚：Springer GTM 原版式（正文 Times 9.7pt / 行距 12.0pt）。
- 统一计数器：`\newcounter{gtmitem}[section]`，`\thegtmitem = \arabic{section}.\arabic{gtmitem}`。
- 定理样式：`gtmplain`（斜体正文）/ `gtmdefinition`（正体正文），head 形如 `2.7 Theorem.`
- 编号环境：`theorem` `proposition` `lemma` `corollary` `definition` `example` `remark` `claim`。
- 无编号版本：`remark*` `claim*`。
- 编号公式：`gtmeq` 环境（`\refstepcounter{gtmitem}` + `\tag`，**推进计数器**）。
- 习题：`exercises` 环境（enumitem），`\item` 引用写作 `Exercise~N`。
- 运算符宏：`\Real` `\Imag` `\diam` `\dist` `\res` `\cis` `\ann` `\ran` `\id` `\adj` `\eset`。
- 封面：`\makegtmcover`。

## 原书页码映射

固定偏移只适用于同一扫描中核实的连续区间。以 GTM 96 为例，交接的 416 页底本正文印刷页加 15，另用的 414 页第二版扫描正文印刷页加 14。记录扫描身份、印刷页、物理页和换算区间，前后置页按实定位。[来源核验与页码映射](content-audit.md#先核印本再定审阅范围)

## 文献区排印参数（易漏的细节）

原书**文献区比正文更小更密**：正文 9.7pt / 12.0pt；文献 9.2pt / **10.32pt**（≈0.947× 字号、0.86× 行距）。
`gtmbib` 设 `\fontsize{9.5}{10.3}\selectfont` 实测 9.46pt / 10.3pt，文献 6 页（与原书一致）。
若文献页数对不上，先查字号行距是否照搬了正文。

## 内容来源纪律

- **以原书 PDF 图像为准**，OCR 底稿只用于定位章节边界与条目清单。
- 公式、花体字母、 Claim 编号等一切易错处，必须 `get_pixmap(clip=...)` 渲染原书对应页目视确认。
- 原书自身编号不一致处（外部文献号、跨章旧编号、印刷越界）**保留纯文本，不擅自改写**。

## 打字机 / 油印本原书的下划线转译原则

1960–1980 年代的打字机或油印讲义（如 Benjamin *Lecture Notes*、Serre 讲义、早期 Springer LNM）因设备无法印出粗体、斜体或哥特体，常以下划线充当字形标记。设计现代 LaTeX 模板时，**按语义还原，而非机械照搬 `\uline`**：

- 节/附录/小节/`Remarks`/`Examples`/`Exercises` 等标题下划线 → `\bfseries`（细分子层级如 subsubsection 可用 `\itshape` 或 `\bfseries\normalsize`）；
- 定理陈述体与行内强调下划线 → `\itshape`（中文译稿改为直立楷体 `\normalfont\kaishu`）；
- 单字母数学符号下划线（如打字机下的 `g`, `i`, `m`, `r`, `n`） → 依据语义核对还原为 `\mathfrak{g}`, `\mathfrak{i}`, `\mathfrak{m}`, `\mathfrak{r}`, `\mathfrak{n}` 或粗体等原意字形；
- 若用户明确要求保留打字机风格下划线，才保留 `\uline`；并在 `STATE.md` / `style-spec.md` 中写明取舍。

## 工程流水分层

GTM96 的源头闭环：**只改 `tools/make_chNN_secM.py` 生成器 → 片段 → assemble → `chapters/chNN.tex`
→ `_test_chNN.tex` → `main.tex`（3-pass xelatex）**。绝不直接手改 `chapters/*.tex`，
否则下次 assemble 会被覆盖。改内容纪律优先于一切便捷修改。
