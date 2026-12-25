# LaTeX 与排版规范（AJbook / XeLaTeX）

本规范总结中文高阶数学讲义在 `AJbook.cls` + `XeLaTeX` + `biber` 体系下的标点、宏使用、环境规范与常见编译坑点。

---

## 1. 标点规范（全篇英文半角）

1. **正文统一英文标点**：使用 `,` `.` `:` `;` `(...)`，标点后按习惯留一个半角空格（句末换行或右括号前除外）。
2. **仅并列中文短语用顿号**：例如 `基本群、万有覆盖与覆盖变换群`、`定义、定理与推论`。**严禁在两个数学公式之间使用顿号**（如 `$\overline{X} = \Chat$、$B = \{0, \infty\}$` 应写为 `$\overline{X} = \Chat$ 与 $B = \{0, \infty\}$` 或 `$\overline{X} = \Chat, B = \{0, \infty\}$`）。
3. **书名号与引号**：中文书名可用 `《复分析笔记》`，强调术语优先用 `\emph{...}` 而非滥用引号。
4. **严禁混用**：全篇不得残留全角中文句号 `。`、逗号 `，`、冒号 `：`、分号 `；` 或全角括号 `（）`。

---

## 2. 数学记号与术语格式

- **定义等号**：统一使用 `\coloneqq`（由 `mathtools` 提供），不混用普通 `=` 作定义。
- **中文与数学公式间距**：中文字符与行内公式 `$...$` 之间统一保留一个半角空格（如 `设 $X \in L^1(P)$ 为随机变量`），避免出现 `设$X\in L^1(P)$为` 这类拥挤拼贴感。
- **行内公式内部空格对齐项目风格**：若同章前文在二元关系与映射箭头两侧保留源码空格（如 `$p \colon E \to X$`、`$g = [\gamma] \in G$`），续写小节应保持一致，便于人工审校与 diff 比对。
- **单行公式环境**：单行无对齐需求且无编号的居中公式一律使用 `\[ ... \]`，不滥用 `\begin{align*} ... \end{align*}`（`align*` 仅用于真正含 `&` 对齐的多行公式）。
- **行间公式前后不留空行**：`\[` 之前与 `\]` 之后（句子未结束时）不得插入空行。空行在 TeX 中会被视作新段落，导致行间公式上方出现过大的多余白带。
- **具体范畴统一用 `\mathsf{...}`**：具名具体范畴一律使用无衬线体（如 `\mathsf{Set}`, `\mathsf{Mod}_R`, `\mathsf{Ab}`, `\mathsf{Grp}`, `\mathsf{Ring}`, `\mathsf{Top}`, `\mathsf{Vect}_K`, `\mathsf{Arr}(\mathcal{C})`, `\mathsf{Comp}(\mathcal{A})`, `\mathsf{Sh}(X)`, `\mathsf{Alg}_R`），**严禁**使用 `\operatorname{Arr}`, `\operatorname{Comp}`, `\mathbf{Ab}` 或 `\mathcal{M}_R` 混排；抽象/可变范畴名则用花体 `\mathcal{A}, \mathcal{C}, \mathcal{D}`。
- **算子记号全书统一（择一锁定，不强制唯一流派）**：像核、像、余核、余像等存在多种通行写法的算子（如 `\ker`/`\Ker`、`\im`/`\Im`/`\Image`、`\coker`/`\Coker`/`\operatorname{cok}`、`\coim`/`\Coim`），不同分支和教材各有习惯（例如复分析中 `\Im` 通常留作虚部，而同调代数常统一首字母大写 `Ker`, `Im`, `Coker`, `Coim`；另需留意 `mycommand.sty` 等模板宏的实际渲染大小写，必要时在主文档覆写）。写作时选定一套即可，但须**全书及封面保持一致**，避免同一文档内大小写或缩写混排（如混用 `\coker`、`\operatorname{cok}` 与 `\Coker`）。
- **克制使用 `\subsection`**：`\subsection` 仅用于划分**有实质规模的逻辑主题**（一般每节不超过 5–6 个），不得给单个定义、单个例题或某一步证明单独开小标题；细粒度定位应交给定理/定义/例题环境的方括号标题 `[...]`。
- **术语首次出现**：使用 `\emph{中文术语} (English term)` 或 `\emph{中文术语}(English term)`，全篇保持一致。
- **复用项目宏**：动笔前检查 `mycommand.sty` 与主 `.tex`，直接复用已有宏（如 `\CC`, `\PP`, `\R`, `\Z`, `\N`, `\Hol`, `\Mer`, `\Deck`, `\mult`, `\Res`, `\id`, `\Span`, `\Image`, `\Ker`），避免手写 `\mathbb{C}` 或 `\operatorname{...}` 造成风格分裂。
- **不换行空格 `~`**：引用标签与文献前使用 `~`，如 `定理~\ref{thm:rs-monodromy}`、`Forster~\cite[§8]{Forster1981}`，防止行首出现孤立编号。
- **列表环境**：多条性质优先使用 `\begin{enumerate}[(1)]` 或 `compactenum`。

---

## 3. 常见 LaTeX 编译坑点（必避）

### 3.1 `ntheorem` 下严禁使用 `\qedhere` 或手写证毕符号
`AJbook.cls` 加载的是 `ntheorem`（带 `thmmarks` 选项）而非 `amsthm`。`\qedhere` 在 `ntheorem` 下是**未定义控制序列**，会直接导致编译报错 `! Undefined control sequence`；手写 `$\square$`、`\blacksquare`、`\qed` 则会与 `ntheorem` 自动添加的 `\openbox` 重复或样式冲突。
- **正确做法**：直接正常结束 `\end{proof}`，不手写任何证毕方框，`ntheorem` 会自动放置统一的 `\openbox`。

### 3.1b `ntheorem` 环境下严禁首行直跟块级环境或行间公式
在 `ntheorem` 下，若 `\begin{definition|theorem|proposition|lemma|corollary|example|remark|proof}[标题]`（及 `\label{...}`）之后**紧跟** `\begin{center}`、`tabular`、`tikzcd`、`tikzpicture`、`enumerate`、`itemize` 或 `\[`，标题会被错误地与右侧表格/图表**垂直居中对齐**，在左侧造成大片空白（严重版面灾难）。
- **正确做法**：在环境开头先写一句简短的引导语（如 `低维单纯单形及其维数见下表:`、`考虑如下交换图:`、`设 $f\colon M\to M'$ 为 $R$-模同态, 则:`），再起表格、图表、列表或 `\[`。

### 3.2 章节标题中的数学公式必须用 `\texorpdfstring`
在 `\chapter{...}`、`\section{...}`、`\subsection{...}` 中直接写 `$1$-形式` 或 `$\PP^1$` 会触发 `hyperref` 警告：`Token not allowed in a PDF string (Unicode)`，导致 PDF 书签乱码。
- **正确做法**：
  ```latex
  \subsection{余切空间与 \texorpdfstring{$1$}{1}-形式}
  \section{Riemann 球面 \texorpdfstring{$\PP^1$}{P1} 上的函数}
  ```

### 3.3 交叉引用与标签命名规范
为每个可引用环境统一前缀，便于维护与自动校验（优先善用 `definition-proposition`、`definition-theorem`、`definition-corollary` 复合环境使结构紧凑）：
- `def:` / `defprop:` / `def-thm:` / `defcor:`（定义 / 定义--命题 / 定义--定理 / 定义--推论）
- `lem:`（引理）
- `prop:`（命题）
- `thm:`（定理）
- `cor:`（推论）
- `ex:` / `exam:`（例 / 反例）
- `rem:`（注记）
- `exer:`（练习）
- `eq:`（带编号公式）

### 3.4 图表与交换图
- 泛性质、映射提升、同构对应优先使用 `tikzcd`；
- 几何构型使用 `tikzpicture`，控制 `scale` 与字体 `every node/.style={font=\small}` 以避免超出页宽；
- 若某例题或图块不希望被孤立拆页，可配合 `\Needspace{...}`（若主文件已载入 `needspace`）。

---

## 4. 标准编译链

对于使用 `biblatex` + `biber` 与 `XeLaTeX` 的项目，标准完整编译链为：

```bash
xelatex -interaction=nonstopmode main.tex
biber main
xelatex -interaction=nonstopmode main.tex
xelatex -interaction=nonstopmode main.tex
```

可直接通过内置脚本 `python scripts/build_and_verify.py main.tex` 一键执行并自动解析 `.log`。
