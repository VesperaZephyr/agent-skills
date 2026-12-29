# LaTeX And Mathematical Fidelity

Read this reference when editing TeX, recovering content from OCR, resolving
notation, or repairing a translated project.

## Preserve Semantic Structure

- Keep definitions, lemmas, propositions, theorems, corollaries, remarks,
  examples, exercises, proofs, and solutions in their corresponding semantic
  environments.
- Preserve the distinction between assumptions and conclusions.
- Check every negation, quantifier, comparison sign, set operation, index,
  bound, and condition.
- Keep equation grouping and alignment when it communicates derivation or
  equivalence.
- Do not normalize notation merely because another notation is more familiar.
- Use `enumerate` for ordered lists; never type the numbering manually.

When the source seems mathematically wrong, record the exact location and the
evidence. Preservation and correction are separate editorial choices.

## Prefer Project-Native LaTeX

- Reuse existing commands, theorem styles, bibliography tools, and reference
  packages.
- Define a new macro only when it removes meaningful repetition or encodes a
  stable semantic choice.
- Avoid global package or class changes for a local translation issue.
- Keep generated files out of source directories when the project already has
  a build directory convention.

When the user explicitly selects the MathTranslations template, treat its
supplied TeX as the project-native style. Do not replace its terminology,
theorem, long-proof, exercise-answer, section, or hyperlink systems with a
generic alternative merely for convenience.

## References And Numbering

Every numbered object that is mentioned elsewhere should have a stable label.
Use the reference command already established by the project, such as `\ref`,
`\eqref`, `\autoref`, or `\cref`.

Never translate a source phrase into hard-coded output such as:

```tex
由定理 2.3 可知
```

Prefer:

```tex
由定理~\ref{thm:main}可知
```

Do not rename existing labels without updating all callers. Keep labels unique
across included files.

## Citations

- Preserve citation keys when importing source TeX.
- Check that every cited key exists in a bibliography source or `\bibitem`.
- Preserve page, theorem, chapter, and equation locators.
- Do not infer a publication year, author spelling, DOI, or title from memory.
- Distinguish a citation in the mathematical source from a translator's note.

## Chinese Typesetting

- Use English half-width `, . ; : ! ? ( ) [ ]` in translated Chinese
  prose and generated Chinese headings, captions, notes, exercises and
  index/terminology entries. Use TeX quote markers where appropriate.
  Use normal text spaces after separators and sentence punctuation where
  the sentence continues. Handle closing brackets, quotes, line ends,
  abbreviations and decimals according to context.
- Keep spaces, nonbreaking spaces, and line breaks intentional around references,
  names, units, and inline mathematics.
- Avoid raw Unicode mathematical lookalikes when a LaTeX command is intended.
- Keep proper names, acronyms, and transliterations consistent with the project
  glossary.
- Follow the project's existing convention for theorem names, quotation marks,
  emphasis, and parenthetical English.

Use this house style for translations regardless of the selected template.
Check both authored text and punctuation emitted by the project's macros
(e.g. theorem heads and glossary parentheses). Preserve literal quotations,
source titles required verbatim and retained artwork as applicable. Treat
LaTeX syntax, URLs and mathematical operators by their own rules.

**Upright punctuation inside Chinese theorem statements (never use `\itshape`):**
In `xeCJK` / `ctex` templates, never use `amsthm`'s default `\theoremstyle{plain}`
or `\itshape` to switch theorem/proposition/lemma/corollary bodies to KaiTi or
FangSong. Under `\itshape`, CJK characters fall back to upright `ItalicFont`
(KaiTi), while ASCII half-width punctuation (`:` `;` `,` `.` `!` `?` `(` `)`)
and Latin text (`(1)`, `Abel`, `Gauss`) are still rendered by the **italic**
Latin font, creating visibly slanted colons and parentheses next to upright
Chinese glyphs. Always define Chinese theorem styles with an upright CJK-only
font switch (e.g. `\normalfont\kaishu`, `\normalfont\fangsong`, or a custom
`\newCJKfontfamily\theoremfont` without `\itshape`). If slanted punctuation is
spotted in a proof PDF, fix the theorem style in the class/preamble—never patch
chapter `.tex` files with scattered `\textup{:}` wrappers.

Before delivery, scan all compiled sources and the final PDF text for full-width
punctuation. The `mathtranslations` profile of `scripts/audit_latex.py` reports
source candidates. For other classes, use a character search or
`latex-book-retypeset/scripts/unify_punct_halfwidth.py --report` on the project
sources. Review hits in context, record intentional exceptions and inspect the
final pages for punctuation spacing and line breaks. If text extraction omits
the relevant glyphs, inspect the rendered pages directly. Corrections to
generated text belong in the project's template or generator.

<a id="line-start-and-line-end-punctuation-prohibition"></a>
### Line-Start And Line-End Punctuation Prohibition (PDF Verification)

Because `xeCJK` enforces CJK kinsoku primarily on full-width punctuation, half-width
closing punctuation following inline math, cross-references, emphasis macros, or
parenthetical glosses can silently wrap onto the start of the next rendered line.
Scanning `.tex` source line starts cannot catch automatic PDF line breaks.

- **Prohibited positions**: `, . ; : ! ? ) ] } ’ ” ， 。 ； ： ！ ？ ） 】 、 》 」 』`
  must not appear isolated at the start of a prose line; `( [ { ‘ “ （ 【 《 「 『`
  must not sit isolated at the end of a prose line. **Keep half-width punctuation**—never
  convert to full-width merely to satisfy line-break prohibition.
- **High-risk boundaries**: inline-math closing `$`, `\ref`/`\eqref`/`\cref`,
  `\textbf`/`\emph`, bilingual parentheticals `中文术语(English)`, footnotes, and
  multi-column indexes.
- **PDF-level check**: run `python scripts/audit_line_punctuation.py FINAL.pdf --out line_punct.tsv`
  (clusters spans on shared baselines and separates multi-column layouts by gap).
  Inspect candidates against rendered pages; treat TOC dot leaders, legitimate
  display-math symbols, scans, and replicated English indexes as judged exceptions,
  and never treat text-extraction fragments as independent typeset lines.
- **Repair order**: fix the project template or semantic macro first; where needed
  after inline math, apply a narrow local no-break wrapper (e.g., `\nobreak` /
  unbreakable tie) without globally altering math punctuation, formula spacing,
  or triggering margin overflows.
- **Re-verify after final edits**: after the last font or terminology change, rebuild
  to stability and re-run `audit_line_punctuation.py` on the final PDF (do not carry
  over stale page numbers from an earlier build). Sign off only with 0 unresolved
  prose violations, 0 new overfulls, 0 missing glyphs, and intact links/indexes.

## Display review ledger

Run the ordinary audit for every template. Enable the MathTranslations profile
only for its own template. Compile with the project's recorder enabled and use
paths from the project root. Replace SCRIPTS with this skill's scripts directory.

~~~sh
python SCRIPTS/audit_latex.py . --strict --entry main.tex --fls main.fls
python SCRIPTS/display_review.py main.tex --fls main.fls --pdf main.pdf layout.tsv
python SCRIPTS/display_review.py main.tex --fls main.fls --pdf main.pdf layout.tsv --check
~~~

The second command creates a new TSV and refuses to overwrite existing work.
The third is for sign-off after review. Keep the first five columns unchanged.
Record original page, final physical PDF page, layout, principal relation and
annotation columns (use n/a when absent). Mark visual checked only after comparing
both pages. Set status verified or exception with a specific reason for each
exception. Rebuild after edits, refresh the ledger under a new name, reconcile
old decisions and recheck page shifts, anchors, index and labels. A changed PDF
hash or changed group invalidates prior sign-off. The check verifies records,
not visual evidence. Strict warnings remain visible even for documented exceptions.

Adjacent blocks are one candidate with a boundary count. Do not merge unrelated
objects or renumber displays. Check relation-leading displays, missing alignment
tabs, false indentation columns and detached parallel labels against the source.
For Milne 27.6 compare all four main equals signs and the starts of all four
reasons separately. Ignore equals signs inside sums. Preserve vertical
correspondences and check their endpoints. Separately inventory similar glyphs
with distinct meaning, such as ordinary and canonical isomorphisms.

The scanner covers literal bracket, equation, align, gather, multline and
gtmeq-style displays within each file. Manually supplement macro-generated,
cross-file, nested and custom displays. Do not infer completeness from zero hits.

<a id="display-alignment"></a>

## Display Alignment And Acceptance

- Group related rows into one display. Align the principal relation in each
  continued derivation (`&=`, `&\le`, `&\iff`, etc.). Break the chain at a
  natural relation or operation so the continuing terms remain easy to follow.
  Keep separate derivations independent.
- Use `align*` for an unnumbered derivation, `equation` with `split` or
  `aligned` for a group with one original number, and `align` with explicit
  per-row numbering control for a group with several original numbers.
  Use `cases` for piecewise structure, `gather` for independent centered rows,
  `multline` for a single long expression without a shared alignment point,
  and `\[...\]` for a standalone unnumbered display. Keep original labels,
  displayed numbers, reference targets and mathematical punctuation.
- Compare each multi-line display in the reviewed range with the source page
  and the final rendered PDF. Check that the intended relation signs share a
  column, continuation indentation follows the derivation, tags sit with
  their intended rows or group, and math and annotations fit the page.
  Inspect page breaks and surrounding prose spacing. Record the checked range
  and any unresolved formula location. Automated environment and overflow
  checks only identify candidates; direct PDF inspection establishes layout.

The MathTranslations profile uses Song for prose and examples, Kai for first-introduction
terms, Fang for most theorem-like bodies, and CMU Serif for English. Preserve
those roles unless the supplied template version says otherwise.

## Display Paragraph Spacing

A blank source line ends a TeX paragraph; it is not merely visual source
formatting. When prose introduces a display in the same paragraph, put the
opening `\[`, `$$` (only if inherited from the project), or display environment
on the next line with no intervening blank line or `\par`. For example:

```tex
由定义可得
\begin{align*}
  f(x) &= x^2.
\end{align*}
```

Review blank lines before `\[`, `equation`, `align`, `gather`, `multline`,
and their starred forms as candidates, including comment-only intervening
lines. Do not remove them blindly: a formula may begin a genuinely new
paragraph, a list item, theorem, proof, or other structural unit. Ignore
verbatim content, macro definitions and commented-out examples; inspect the
actual compiled inputs and local context. Preserve intentional paragraph
breaks and numbering, labels, punctuation, and surrounding structure.

Inspect the complete sentence around each display, not just the immediately
preceding line. An accidental paragraph break may occur before a short lead-in
such as “是集合”, leaving it indented on its own line before the formula.
Likewise, check the text after the display: remove a blank line there only
when it incorrectly starts a new paragraph within the same sentence or
paragraph. In examples and theorem statements check the surrounding environment
as well as ordinary body text. Treat a series of visually similar cases across
different pages as a reason to audit all compiled sources, rather than fixing
only the first observed page. Record which candidates were checked and inspect
representative prose, theorem and example pages in the final PDF.

For ordered lists, check the gap between the \item line and its display, including items that start with a formula. Scan the compiled TeX sources with python ../latex-book-retypeset/scripts/audit_display_paragraphs.py <TeX files or project directory> (resolve the script path relative to the mathtranslation skill directory). The script lists candidates for manual review. When unavailable, inspect display boundaries in the compiled sources manually. Check custom displays and inline delimiters separately.

After changes, build using the project pipeline and inspect affected final
pages, including display-before/after spacing and following paragraph indent.
Large gaps can also come from display skips, list/theorem spacing, page
stretching, floats, or explicit spacing; diagnose those separately rather than
assuming every gap proves a source blank line. A PDF alone cannot establish
the exact source cause, and candidate counts or a successful build do not
replace visual inspection.

## Multiline Formulas And Compactness Discipline

When multiple displayed formulas or equations appear in immediate sequence, **never stack independent single-equation environments** (such as consecutive `\[ ... \]` blocks or consecutive `gtmeq` blocks).
- **The Pitfall**: Independent display environments each introduce their own `\abovedisplayskip` and `\belowdisplayskip`, resulting in glaring blank lines and vertically fragmented equations that destroy mathematical coherence.
- **The Solution**: Merge consecutive displays into a single unified environment (`gather`, `align`, or `gathered`).
- **Unified Numbering Integration**: When the project uses a unified item counter (e.g. `gtmitem` in Springer GTM styles):
  ```latex
  % CORRECT: Compact multi-line display with per-line integrated tag
  \begin{gather}
    \Phi_n' \le \Phi_{n+1}' \gtmtag\label{eq:10.3.13} \\
    \varphi_n \le \Phi_n \le \Phi_n' \gtmtag\label{eq:10.3.14} \\
    \Phi_n' \in \mathscr{P}(f,G). \gtmtag\label{eq:10.3.15}
  \end{gather}
  ```
  This preserves the unified counter sequence while maintaining tight, professional vertical rhythm.

## Overfull \hbox Five-Tier Resolution Strategy

Eliminating horizontal overflow is a non-negotiable quality gate in book retypesetting. Tackle overflows using this battle-tested hierarchy of effective interventions:

1. **Strategic Line Splitting**: Break long summation expansions or chained equalities/inequalities before binary operators (`+`, `-`) or relation symbols (`=`, `\le`). In `align`, place continuation lines with proper indentation.
2. **`aligned` Subgrouping**: When a three-term relation chain (`A \le B \le C`) exceeds text width inside an `align` or `gtmeq` row, wrap the relation in an inner `\begin{aligned} ... \end{aligned}` split across two lines. `gtmeq` natively accommodates `aligned` without amsmath conflicts.
3. **Fidelity-Preserving `\linebreak`**: When inline math (such as $\limsup$ / $\liminf$ with complex indices) overflows tightly set Times Roman columns, render the original book page at 260+ DPI, inspect the original author's breaking point, and insert `\linebreak` or `\allowbreak` at the exact same semantic boundary.
4. **Delimiter Slimming**: Extraneous `\left` and `\right` enlarge bounding boxes and introduce unwanted padding, often triggering 0.5–2.5 pt overflows. Replace automatic delimiters with fixed sizing (`\bigl( \bigr)`, `\Bigl[ \Bigr]`) or plain ASCII parentheses where sizing is unnecessary.
5. **Compact Formatting (`\tfrac` / Sizing)**: In fractional exponents or secondary subscripts, use `\tfrac` instead of `\frac`, or compact index groupings with negative kerning (`\!`).

## Special Math Glyphs & High-Resolution Verification

- **Complex Conjugate & Accent Fidelity**: Low-resolution scans (150 DPI) and OCR engines (PaddleOCR/MinerU) silently misattribute overbars (`\bar{}` or `\overline{}`), hats, and tildes — e.g. drawing an overbar across an entire fraction instead of just the numerator, or confusing $\bar{z}_k$ with $\overline{z_k z_{k+1}}$.
  *Rule*: Always extract candidate regions via PyMuPDF at **$\ge 800$ DPI (up to 1200 DPI)** with a clipping rectangle that reserves at least 4–6 pt of ascender headroom above the baseline.
- **Author-Specific Notational Invariants**: Respect the original text's explicit notational choices:
  * Empty set as open square: `\eset` (`\square`), not $\emptyset$.
  * Trigonometric shortcut: `\cis \theta = \cos \theta + i \sin \theta`.
  * Weierstrass elliptic function: `\wp(z)`, not $\mathcal{P}$.
  * Specific operators: define via `\DeclareMathOperator{\ann}{ann}` rather than italic prose.

## OCR And Transcription

Treat OCR as a draft, not evidence. Check common confusions including:

- `0`, `O`, `o`, and `\circ`;
- `1`, `l`, `I`, and `|`;
- `v`, `\nu`, `u`, and `\upsilon`;
- minus signs, hyphens, and long dashes;
- superscripts, subscripts, primes, bars, hats, and tildes;
- opening and closing delimiters;
- `\in`, `\ni`, `\subset`, and `\subseteq`;
- equation numbers mistaken for equation content.

For a formula recovered from an image, compare the compiled result visually
with the source before accepting it.

## Figures, Tables, And Assets

Check that every `\includegraphics` target resolves with the project's extension
and search-path rules. Do not redraw or replace mathematical diagrams unless
the user requests it or the source asset cannot legally or technically be used.
When the MathTranslations template is selected, follow its figure priority
([illustrations.md](illustrations.md), [figure-capture.md](figure-capture.md)):
preserve clean source vectors as cropped PDF (a 400-DPI PNG is a raster
preview, not lossless vector reuse), redraw geometric figures or translated
labels with native TikZ/PGFPlots, and rebuild arrow-and-node diagrams with
`tikz-cd`. When recreating a diagram,
compare geometry, labels, orientation, and semantic relationships, not just
visual style.

For arrow-and-node mathematical diagrams, use:

```tex
\[
\begin{tikzcd}
A \arrow[r, "f"] \arrow[d, "g"'] & B \arrow[d, "h"] \\
C \arrow[r, "k"']                & D
\end{tikzcd}
\]
```

This requirement covers commutative diagrams, category diagrams, morphism
diagrams, pullback and pushout squares, and similar structures. Preserve:

- node order and relative placement;
- every arrow's source and target;
- labels and their side of the arrow;
- hooks, two-headed arrows, isomorphism marks, dashed arrows, bends, and
  parallel arrows;
- stated or visually implied commutativity.

Do not substitute a screenshot, OCR image, Mermaid diagram, or generic table
for a diagram that `tikz-cd` can express. Use ordinary TikZ or a source image
only when `tikz-cd` would lose essential geometry or visual meaning.

### Figure Typesetting, Sizing, And Layout Discipline

1. **Floating Environment and Centering**:
   - For conventional numbered floating figures use the structure below. Preserve uncaptioned or inline source figures without adding a caption or stepping a counter.
     ```latex
     \begin{figure}[htbp]
       \centering
       \includegraphics[width=0.60\textwidth]{images/fig/fig-X-Y.png}
       \caption{图题说明文字.}\label{fig:X-Y}
     \end{figure}
     ```
   - **Never use `\begin{center} ... \end{center}` inside `figure`**: it introduces unwanted top and bottom vertical whitespace that disrupts document rhythm. Always declare `\centering`.

2. **Proportional Sizing Hierarchy**:
   - Prefer relative `\linewidth` / `\textwidth` chosen from final label readability, aspect ratio, and available page height (source PDF coordinates and native TikZ geometry may still use physical units; do not enforce a rigid universal 0.40–0.80 range). Typical starting points:
   - **Compact / Detail / Coordinate System**: ~`0.40\linewidth`–`0.48\linewidth`.
   - **Standard Geometric / Manifold / Single-step derivation**: ~`0.55\linewidth`–`0.65\linewidth`.
   - **Composite Multi-panel / Global comparison diagram**: ~`0.72\linewidth`–`0.95\linewidth` (enlarge or reflow if labels become too small).
   - Preserve aspect ratio (omit explicit `height`, or pass `keepaspectratio` when bounding both width and height).

3. **Captions and Cross-References**:
   - **Strict Sequence**: `\caption{...}\label{fig:...}`. Placing `\label` before `\caption` causes `\ref` to bind to the outer section counter instead of the figure counter.
   - **No Manual Numbering**: Never type `\caption{图 3.1: ...}` or `\caption{Figure 3.1: ...}`. LaTeX automatically inserts the numbering prefix; manual additions result in corrupted duplicates like `图 3.1 图 3.1: ...`.
   - **Prose Referencing**: Reference all figures dynamically via `图~\ref{fig:X-Y}` or `(见图~\ref{fig:X-Y})`. Never hard-code plain text numbers.

4. **Handling Text-Wrapped Figures (The `wrapfigure` Dilemma in Chinese Retypesetting)**:
   - *The Danger*: In original English textbooks, small diagrams are often embedded alongside text using text-wrapping. In Chinese LaTeX (xeCJK / ctexbook), `wrapfigure` triggers catastrophic layout defects:
     * Hard clash with display math: display math (`\[ \]`, `align`, `gather`) inside or adjacent to `wrapfigure` produces line overlaps or crashes paragraph wrapping.
     * CJK hyphenation breakdown: `\parshape` forces unnatural word spacing and massive `Underfull \hbox` in Chinese paragraphs.
     * Indent pollution: wrapping leaks into theorem, proof, and enumerate environments.
   - *The Rule*: Decide case by case from the published page and Chinese context (`SKILL.md`). Avoid `wrapfigure` near display math, lists, theorem environments, or page breaks — in those contexts, promote the figure to a standalone centered floating figure (`\begin{figure}[htbp] \centering ... \end{figure}`) or use a non-floating side-by-side `minipage` grid with `\captionof{figure}{...}`:
     ```latex
     \noindent
     \begin{minipage}[c]{0.48\textwidth}
       \centering
       \includegraphics[width=\linewidth]{images/fig/fig-X-Y.png}
       \captionof{figure}{示意图说明.}\label{fig:X-Y}
     \end{minipage}\hfill
     \begin{minipage}[c]{0.48\textwidth}
       推导文字与伴随公式...
     \end{minipage}
     \vspace{1em}
     ```

## Proof Environments And Semantic Boundaries

- **Proof Nesting Prohibition**: When proving a theorem whose proof contains the self-contained proof of an auxiliary lemma, **never nest standard `\begin{proof} ... \end{proof}` blocks**.
  *Symptom*: LaTeX's proof environment closes internal theorem stack hooks; nesting `\end{proof}` prematurely triggers `! LaTeX Error: \begin{document} ended by \end{proof}.`
  *Fix*: Format the inner proof as an inline block with explicit tombstone:
  ```latex
  \noindent\textbf{引理~\ref{lem:inner} 的证明.} ... $\blacksquare$
  ```
- **Named Theorems (`[Title]`)**: Pass theorem titles as the optional third parameter (`\begin{theorem}[Cantor's Theorem]\label{thm:...}`). Never wrap theorem names in fragile macros or `\texorpdfstring` which may break capitalization headers.

## Structural Navigation & Hyperlink Architecture

1. **Color-Coded Hyperlink Hierarchy**:
   To maximize navigational clarity in mathematical texts, distinguish internal cross-references from external literature citations:
   ```latex
   \RequirePackage[
     colorlinks=true,
     linkcolor=blue,     % Theorem, equation, chapter, and page links in crisp blue
     citecolor=red,      % Bibliography citations in distinct red
     urlcolor=blue,
     pdfencoding=auto,
     psdextra,
     bookmarksnumbered=true
   ]{hyperref}
   ```
2. **Table of Contents (TOC) Roman Numeral Margin Defense**:
   In multi-chapter treatises using Roman numerals (e.g. Chapter VIII, Chapter XII), standard LaTeX allocates only `1.5em` for the chapter number box in the TOC. This causes Roman numbers to visibly collide with and overwrite chapter titles.
   *Fix*: Expand the chapter number box width in the class or preamble:
   ```latex
   \def\@chapapp@numwidth{2.6em} % Expand from 1.5em to 2.6em
   ```
   *Macro Scope Hygiene*: If modifying internal kernel macros with `@`, never execute bare `\makeatother` in preamble includes that might be read during macro expansion; use local `\begingroup \global... \endgroup` or keep edits confined strictly within `.cls`/`.sty` packages.
3. **Index & Symbols Hyperlink Anchoring & Cover Anchor Trap**:
   - **Clickable Folios**: Index entries and List of Symbols entries should map page numbers via `\hyperpage{P}` or `\pageref` to provide instant clickable jumps to the target page.
   - **Cover Anchor Trap**: When cover pages (`\makecover` or `\makegtmcover`) are typeset before `\frontmatter` / `\mainmatter`, `hyperref` automatically binds the destination `page.1` to the physical cover page! As a result, clicking index references to page 1 will incorrectly jump to the front cover rather than Chapter 1.
   - *Fix*: Disable pageanchors during cover generation:
     ```latex
     \newcommand{\makegtmcover}{%
       \hypersetup{pageanchor=false}%
       \begin{titlepage} ... \end{titlepage}%
       \cleardoublepage
       \hypersetup{pageanchor=true}%
     }
     ```

## Compilation Discipline

Use the project's build command. A successful single engine invocation may not
resolve bibliography, index, glossary, or cross-reference data, so run the full
build sequence.

For the `mathtranslation.cls` template, the canonical build is
`bash tools/build.sh full` (xelatex ×2 → biber → xelatex ×2): the first
xelatex pass records labels and terminology entries, biber resolves the
bibliography, and the later passes resolve page numbers, links, the table of
contents, and the terminology table. **After any change to the class or
`main.tex`, delete the auxiliary files (`main.aux`, `main.toc`, `main.out`,
`main.bbl`, `main.bcf`, `main.run.xml`) and rebuild clean** — a stale `.toc`
from another template version can crash the first pass with an undefined
control sequence such as `\InAppendixToctrue`.

Inspect logs for:

- LaTeX errors and undefined control sequences;
- undefined or multiply defined references and citations;
- missing files and fonts;
- overfull or underfull boxes that affect readability;
- rerun requests;
- bibliography, index, and glossary failures.

Compilation proves syntactic and toolchain consistency. It does not prove that
the translation or mathematics is correct, and a clean build can still ship
wrong displayed numbers — verify the rendered numbering (定理 X.Y, 定义 X.M.K,
图 X.Y) by extracting text from the PDF.

<a id="width-probe"></a>
## 用 TeX 实测冗余断行

仅在可信项目副本运行。以下命令在副本根目录执行，SCRIPTS 指技能脚本目录。探针会使用原导言区，须按项目替换引擎。工作目录保留字体、类和宏文件。

~~~sh
python SCRIPTS/probe_display_widths.py main.tex --fls main.fls --out probe.tex
xelatex -no-pdf -halt-on-error -interaction=nonstopmode probe.tex
python SCRIPTS/probe_display_widths.py main.tex --fls main.fls --log probe.log --out widths.csv
~~~

脚本只建议合行，不改正文。按主关系划分步骤，区分顶层换行与 substack 内的换行。比较最长左列加候选右列和当地可用宽度。0.96 是筛查阈值。显式比例 parbox 可估算；列表、分栏、盒内嵌套、局部字号、标签和自定义环境须另查实际宽度。跳过多列、带编号和复杂嵌套时不能据此宣称无问题。宏或字体变化后重新生成探针和日志。

先看原版。将属于同一个乘积的因子、同一求和项及其上下限连在一起。不要让一串 qquad 代替结构，也不要横向缩放或缩小字号来通过检测。若整行过长，保留原书的主分界，另测每个分段。换行处核对二元运算符间距、左右括号、外微分的符号、下标和注释。逐组比较实际 PDF，检查盒宽、页边、行号和分页。Fortney 原书 PDF 106–107 页的洗牌推导有四个逻辑行；122 页的长求和需要在第二个求和项前保留断行。
