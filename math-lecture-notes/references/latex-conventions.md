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
- **术语首次出现**：使用 `\emph{中文术语} (English term)` 或 `\emph{中文术语}(English term)`，全篇保持一致。
- **复用项目宏**：动笔前检查 `mycommand.sty` 与主 `.tex`，直接复用已有宏（如 `\CC`, `\PP`, `\R`, `\Z`, `\N`, `\Hol`, `\Mer`, `\Deck`, `\mult`, `\Res`, `\id`, `\Span`, `\Image`, `\Ker`），避免手写 `\mathbb{C}` 或 `\operatorname{...}` 造成风格分裂。
- **不换行空格 `~`**：引用标签与文献前使用 `~`，如 `定理~\ref{thm:rs-monodromy}`、`Forster~\cite[§8]{Forster1981}`，防止行首出现孤立编号。
- **列表环境**：多条性质优先使用 `\begin{enumerate}[(1)]` 或 `compactenum`。

---

## 3. 常见 LaTeX 编译坑点（必避）

### 3.1 `ntheorem` 下严禁使用 `\qedhere`
`AJbook.cls` 加载的是 `ntheorem`（带 `thmmarks` 选项）而非 `amsthm`。`\qedhere` 在 `ntheorem` 下是**未定义控制序列**，会直接导致编译报错 `! Undefined control sequence`。
- **正确做法**：直接正常结束 `\end{proof}`，`ntheorem` 会自动放置证毕方框 `\openbox`。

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
