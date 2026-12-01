# OCR 数学字体与行内/行间字形专项（Deligne 复盘）

来源：《Hodge Cycles, Motives, and Shimura Varieties》（LNM 900）重排稿的改进意见。
适用 OCR 转写西文数学专著，尤其是同一变量在扫描/识别结果中被多种正体包装反复改写的项目。
**普通数学变量在行内与行间一律恢复数学斜体**；描述性下标、命名算子、语义字母表按原书保留正体。

## 1. 统一转换入口

- 行内 `$...$` 与行间 `\[...\]` / `align` 必须走同一个 OCR 数学转换入口。不要分别对正文和显示式做一次性替换，否则同一变量会在两类位置残留不同包装。
- 入口处理字体包装时，先按语义分类再决定改法：
  - 普通变量：`\mathrm{X}` / `\text{X}` / `\textnormal{X}` / `\mathbf{X}` / `\mathsf{X}` / `\hbox{X}` 中的单字母 → 直接还原为 `X`（斜体由数学模式给出）。
  - 有语义的黑板粗体 `\mathbb{}`、花体 `\mathcal{}` / `\mathscr{}`、Fraktur `\mathfrak{}`、命名算子 `\operatorname{Home}`、文字下标 `\mathrm{DR}` → **原样保护**。
  - 描述性缩写（如 `DR`、`ad`、`cm`）保留正体；描述性文字下标不要把其中字母逐个斜体化。
- 落入正文模式的变量也按原页语境回写数学模式；纯文本中的著作名、作者名、章号不在此列。
- 依据原书页图判断，不依据 OCR 的字体标签判断。OCR 可能把同一变量输出为正体、粗正体、无衬线正体或文字盒。

## 2. 命令边界与允许清单

- 包装边界必须逐处看：`\mathop{\mathrm{c}\ell}\nolimits(Z)` 中只有 `c` 正体、`\ell` 斜体，属于已核实的类映射名称；把它改成 `c\ell` 反而失真。篇号 `(V.x.y)` 中的 `\mathrm{V}` 也是正体例外。
- 用 `scripts/audit_math_fonts.py` 列出单字母正体/文字盒候选。它只列清单，不改文件；`--show-protected` 另行列出语义字母表，便于核对保护范围。
- 逐条裁决候选：确属 OCR 变体的在转换入口修复；确属原书正体的写入工程允许清单（TSV：`文件<TAB>行号<TAB>配置`），并在旁注写明理由。
- 回归时运行 `python <skill>/scripts/audit_math_fonts.py <源文件...> --allow <清单> --strict`，未登记候选返回 1。允许清单随工程保存，不把全书替换成“零正体”。

## 3. 编译与内容回归

- 批量替换前后用同一构建入口各编一次，比较错误、缺字、未定义引用、重复标签、overfull 和 PDF 链接数。不得为消除字体候选而删正文、公式或引用。
- 检查受影响行的命令边界：`\mathrm{c}\ell` 与 `\mathrm{c\ell}`、`\text{}` 内的多字母词、`\operatorname{}` 的参数，以及脚注/图表题注中的变量。
- 重建后刷新页码、书签与链接证据；旧 PDF 的字形截图不能当作新构建的证据。

## 4. 成品 PDF 的字形检查（行内 / 行间分别取样本）

每篇至少取一个行内样本和一个行间样本，记录：篇号、样本类型、成品物理页、配置、抽取字形、成品 PDF 哈希、证据图片路径。Deligne 工程用 `review/evidence/final/typography.tsv` 记录 13 处单字母裁决与六篇两类公式样本，可作为台账格式参考。

```bash
python <skill>/scripts/sample_math_glyphs.py build/main.pdf samples.tsv --out review/evidence/final/typography
```

`samples.tsv` 为制表符分隔，列：`article`、`type`（`inline`/`display`）、`pdf_physical_page`、
可选 `rect`（`x0,y0,x1,y1`，PDF 点，左上角原点）与 `note`。脚本输出单样本 PNG、
按篇生成的两栏拼图，以及绑定成品哈希与物理页的 `typography-samples.tsv`。
它只生成证据，不判定字形正确与否。

逐样本目视核对：

- 拉丁字母与希腊字母的数学斜体字形（含 bold italic 与 `italic` 的差异）；
- 上下标位置与大小，特别是多重上下标和描述性正体下标并存处；
- 算子间距与 `\operatorname` / `\mathop` 的极限位置；
- 正体例外是否仍是原书要求的正体；
- 抽取文本与目视是否一致（Unicode 数学斜体字符与正体字符不能只看视觉混过）。

未能取得原页或成品页证据时，把该项记为未核，不以“编译通过”代替字形验收。
