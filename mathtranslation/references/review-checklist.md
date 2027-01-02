# Review Checklist

Use three distinct passes. Combining them encourages the reviewer to notice
fluent Chinese while missing a mathematical or structural defect.

Before the passes, establish the designated source edition and a per-section
coverage ledger. Record source/translation spans and counts for numbered
statements, exercises, displayed formulas, footnotes and diagrams. Check the
source for units absent in the translation as well as defects in existing units;
searching only translated TeX cannot find a wholly omitted exercise or figure.
Keep discrepancies and their resolutions in the ledger. Equal counts are a
triage signal, not proof of one-to-one correspondence.
For a claimed complete sentence/diagram review, use the concrete inventory,
reverse-pass and completion rules in [forensic-review.md](forensic-review.md).
This checklist alone is not evidence that the passes occurred.

## Pass 1: Chinese And Terminology

- [ ] The Chinese is natural, concise, and suitable for mathematical writing;
      checked against [math-prose-pitfalls.md](math-prose-pitfalls.md) to eliminate
      recurring calques (`identify` → 等同于而非「识别为」, `write` → 记/令/写作而非「我们写」,
      `vanish` → 为零/消失(vanish to order d 可译「以 d 阶为零」)而非「湮没」, `send to` → 映到而非「送到」,
      `up to` → 在……意义下/相差……而非「直到」, `preserve/respect`, `observe` → 注意到,
      `Indeed`, quantifier/article fidelity, and algebraic `form` 型/形式 consistency).
- [ ] No source sentence, heading, caption, footnote, or list item is omitted.
- [ ] Each caption is compared with its source for omissions and added claims;
  generated chapter files and their authoritative generators are synchronized.
- [ ] Every source paragraph, proof step and exercise has a corresponding
      translation unit or a recorded, justified exception; no extra hypothesis,
      conclusion or proof step was silently introduced.
- [ ] Sentence correspondences are recorded within paragraphs; source-only
      and translation-only units were both examined, and a challenge pass was
      performed without accepting the first pass's verdict as evidence.
- [ ] Check terms against the [bilingual glossary and project conventions](terminology-guide.md). Record ambiguous senses by ID, review alternate forms in the index and body, and document unresolved cases. **Before proposing any terminology rename inside a part review**, query `scripts/terminology.py` AND count book-wide occurrences across all chapters so isolated reviewers never invert an established term.
- [ ] Front-matter claims (`note.tex` / translator note: numbering counters, theorem font, punctuation style, `\newterm` visibility, index design) match the actual `.cls` implementation and rendered PDF.
- [ ] Unnumbered back-matter openings (`thebibliography`, terminology index, subject index) clear the previous chapter's running head (`\thispagestyle` / `\markboth`).
- [ ] Bibliography italic/roman styling matches the **actual source pages** (e.g., AMS GSM style italicizes journal/paper titles while keeping monograph/book titles roman); never assume all titles share one style.
- [ ] In both terminology and subject indexes, verify `\hyperlink{page.N}{N}` destinations resolve to the matching printed page label, and visually inspect the longest index entry for leader-dot/space separation before its page number.
- [ ] Eponymous mathematical terms follow the universal rule in
      [confirmed terminology](confirmed-terminology.md): all non-Chinese
      mathematicians' surnames stay untranslated in base Latin form (e.g.,
      `Hilbert 空间`, `Banach 空间`, `Riesz 表示定理`, `Grothendieck 群`,
      `Hodge 猜想`, `Abel 群`, `Noether 环`, `Cauchy 序列`, never
      `希尔伯特空间` / `巴拿赫空间` / `阿贝尔群` / `Abelian 群`); Chinese
      mathematicians keep Chinese characters (`陈类`, `周群`), original English
      arguments (`abelian group`) and biographical personal names remain distinct.
- [ ] Terms in [exceptions](terminology-exceptions.md) are resolved from the
      definition or recorded as open choices, not enforced as confirmed defaults.
- [ ] Pronouns and omitted subjects remain unambiguous.
- [ ] Logical connectors retain their force.
- [ ] Proper names, transliterations, acronyms, and capitalization are stable.
- [ ] Translated Chinese prose and project-generated punctuation use English
  half-width characters. Compiled sources and final PDF were scanned, hits
  resolved or documented, and rendered spacing and line breaks checked.
- [ ] Inside Chinese theorem/proposition/lemma/corollary statements, half-width
  punctuation (`:` `;` `,` `.` `!` `?` `(` `)`) and Latin labels/surnames render
  **upright** (theorem body uses `\normalfont\kaishu` / `\theoremfont`, never
  `\theoremstyle{plain}` or `\itshape`).
- [ ] Chinese double quotes use the TeX ligatures (two grave accents opening,
      two straight apostrophes closing), not Unicode curly quotes.
- [ ] Across **all** templates (including source-style and custom templates),
      first formal term introductions use `中文术语(English term)` (Chinese may be
      bolded, English upright; subsequent mentions Chinese-only) driven from a
      single bilingual record that also generates the terminology index (unique
      stable keys / `\newterm` where used; no missing English gloss, no duplicate
      first-intro for the same sense, no headings/teasers/TOC treated as definitions,
      definition-page links verified, and source-replicated English index preserved).
- [ ] Translator additions are visibly distinguished from source content.

## Pass 2: Mathematics And Structure

- [ ] Every definition preserves the defined object and its scope.
- [ ] Every hypothesis, conclusion, quantifier, negation, and uniqueness claim
  matches the source.
- [ ] Formula symbols, indices, limits, signs, delimiters, and equation order
  match the source PDF.
- [ ] Theorem-like environment types and proof boundaries are preserved.
- [ ] Section hierarchy, lists, examples, exercises, figures, and tables are
  complete and in the correct order.
- [ ] Source and translation exercise identifiers and special marks match;
      second-printing additions are checked explicitly.
- [ ] Arrow diagrams use `tikzcd` or native TikZ for complex geometry;
  nodes, labels, directions, arrow styles, and commutativity match the source.
- [ ] The diagram inventory covers every actually compiled source, including
  legacy `array/aligned/matrix/CD/xymatrix`, custom macros, footnotes and appendices;
  each candidate is classified (a clean `tikzcd` search is not a completeness check).
- [ ] Every source diagram, including one absent from the translation, has a
      mapped target or an unresolved finding; source and target edge lists were
      built independently and checked on rendered pages.
- [ ] Original and translated edge lists were independently established. Each
  head, injection hook, double head, equal/no-head edge and label side is matched;
  global/local style overrides and explicit from/to endpoints were checked.
- [ ] Other figures follow the vector-first priority ([illustrations.md](illustrations.md),
  [figure-capture.md](figure-capture.md)): clean source vectors preserved as
  cropped PDF (never downgraded to 400-DPI raster PNG merely to standardize the
  pipeline), native TikZ/PGFPlots for redraws and editable translated labels.
- [ ] Figure environments follow the sizing and placement discipline in `SKILL.md`: standard floats `\begin{figure}[htbp] \centering ... \end{figure}`; no `\begin{center}` inside `figure`; prefer relative `\linewidth` / `\textwidth` chosen from final label legibility, aspect ratio, and available page height (do not force a universal 0.40–0.80 range).
- [ ] Small/wrapped figures are handled case by case (`wrapfigure` avoided around displays, lists, theorem environments, or page breaks; promoted to centered figures or side-by-side `minipage` blocks where stability requires it).
- [ ] Figure captions and cross-references are sound: `\caption{...}\label{fig:...}` sequence preserved; no manual numbering prefix (e.g. no `图 3.1:`) inside `\caption`; 100% of defined figures are referenced in prose via `\ref`.
- [ ] Display paragraph spacing reviewed in the compiled sources and final PDF. Check same-paragraph continuations, list marker to formula gaps, and page breaks. Resolve every candidate in scope or record why the paragraph boundary is intentional. If pagination changes, verify affected TOC, bookmark and index targets. See [display paragraph spacing](latex-quality.md#display-paragraph-spacing).

- [ ] Each multi-line display in scope was checked against the source and the
  final PDF. Related rows share a display, principal relation signs align
  where intended, and continuation indentation, spacing, page breaks and
  visible tags fit the mathematical structure. Record coverage and unresolved
  locations under [display alignment](latex-quality.md#display-alignment-and-acceptance).
- [ ] Numbered equation drift prevented: only formulas explicitly tagged with numbers in the original book use numbering environments; unnumbered displays use an unnumbered environment; alphabetical suffix equations (e.g. 1.19a) use sub-tags without incrementing base counters.
- [ ] Proof boundaries are sound: auxiliary proofs inside a main theorem proof do NOT nest `\begin{proof} ... \end{proof}`, but use `\noindent\textbf{引理~\ref{lem:...} 的证明.} ... $\blacksquare$` (or the project's Chinese inline-proof heading).
- [ ] High-DPI micro-glyph verification performed: complex conjugation overbars (`\bar{}` vs `\overline{}`), accents, prime symbols, and fine subscripts checked via $\ge 800$ DPI crops with ascender headroom.
- [ ] [Reference coverage](hardref-completeness.md#translation-coverage) includes source-to-Chinese comparison, indirect mentions, parallel items, zero-hit files, fresh evidence and final PDF target checks.
- [ ] [Matrix and panel review](diagram-practice.md#matrix-and-panel-review) covers source entries and products, separate edge and label checks, Chinese reflow and visual evidence for all affected pages.
- [ ] Labels are unique and all references resolve to the intended objects.
- [ ] If printed folios differ from PDF or source page numbers, every `\pageref`
      used in scope was checked against the PDF target page label and actual link.
- [ ] If links are colored, the PDF color was checked separately from whether each
      link lands on its intended heading/object.
- [ ] Citation keys and locators match the source.
- [ ] Suspected source errors are recorded instead of silently altered.
- [ ] Errata versus the designated printing were checked on the page image and
      resolved under the project's edition rule, with discrepancies recorded.

## Pass 3: Build And Visual Comparison

- [ ] For [source-style projects](source-style.md), compare the final PDF against the recorded original openings, facing pages, typography (**including measured Part/Chapter/Section/Subsection heading sizes and ratios to body text**), numbering resets, equation side and back matter. Verify repeated visible numbers reach distinct intended destinations. Document sampling scope, Chinese reflow and deviations.

- [ ] The full project build succeeds from a clean or documented state
  (`bash tools/build.sh full` for the `mathtranslation.cls` workflow: xelatex ×2
  → biber → xelatex ×2). Auxiliary files were cleared after any template or
  `main.tex` change.
- [ ] Bibliography, index, glossary, and cross-references are resolved; no
  undefined references/citations, no `LaTeX Error`, no missing figures, no rerun
  warnings in the log.
- [ ] The audit script reports no unexplained errors or warnings
  (`--strict`, adding `--profile mathtranslations` only for MathTranslations).
- [ ] Displayed numbering was verified by extracting text from the compiled PDF:
  definitions, statements, figures and equations match the source numbering at resets and exceptions.
- [ ] The generated PDF has been compared with the source PDF page by page or
  section by section.
- [ ] Display equations, tables, figures, captions, footnotes, and page breaks
  are readable and not clipped.
- [ ] Every `tikzcd` and native `tikzpicture` diagram compiles without overlap,
      clipping, missing labels, or arrows pointing to the wrong node; visual
      occlusion and draw order (`z-order`) are checked on the final rendered
      pages (labels clear of lines/axes, `fill=white` halos painted after the
      occluded strokes and before text, no `drawn_over_halo` /
      `occluded_by_fill`, no floating arcs, dead halos, or duplicate dots
      behind arrowheads, and cell-border alignment in grid/stairstep diagrams);
      hooks/double heads are checked in the final page as well as isolated
      examples.
- [ ] If image viewing fails, the path/viewer was checked and the failure was not
  treated as proof of a text-only model. Source topology, PDF path/glyph evidence
  and direct visual inspection are reported separately; missing extracted arrowhead
  strokes are not treated as proof that no arrowhead exists. Unresolved
  direction/hook details prevent an unqualified diagram-fidelity verdict.
- [ ] Fonts contain all required Chinese and mathematical glyphs.
- [ ] Overfull boxes, bad breaks, widows, and orphans have been reviewed where
  they materially affect reading.
- [ ] Final PDF line-start / line-end punctuation prohibition verified after the
  last font or terminology edit (`python scripts/audit_line_punctuation.py FINAL.pdf`):
  0 unresolved prose violations (no isolated closing punctuation at line start or
  opening punctuation at line end; half-width punctuation preserved).
- [ ] Links and bookmarks point to the correct **objects**, not merely existing
      destinations. Printed text preserves chapter/section prefixes (such as
      `I.4.2`), and PDF landing pages/coordinates show the intended heading or
      numbered item. Colliding anchors and AUX/PDF page disagreements are
      investigated rather than silently accepted.
- [ ] Table of Contents (TOC) Roman chapter numeral boxes are wide enough (e.g. 2.6em) to prevent overlapping chapter titles.
- [ ] Cover anchor trap eliminated: `\makecover` / `\makegtmcover` disables `pageanchor` during titlepage rendering so `page.1` anchors directly to Chapter 1, not the cover.
- [ ] Index and List of Symbols folios are clickable via `\hyperpage{P}` or `\pageref` and validated via automated link audit script against destination pages.
- [ ] For comprehensive index review, [index-audit.md](index-audit.md) was followed:
  source hierarchy and both subject/symbol coverage were reconciled; duplicate
  display paths, inconsistent sort keys, person/concept confusion and placeholder
  markers were adjudicated. Each changed entry has a source location and final
  page/target status; count changes and unresolved scope are recorded.
- [ ] Bulk index edits passed all match-count and boundary checks before writing;
  backups and non-index prose comparisons support that no chapter text was lost.
- [ ] `biblatex` is loaded only by the class — `main.tex` does not contain a
  manual `\usepackage{biblatex}` (would cause an option clash).
- [ ] MathTranslations long-proof links and environments are paired.
- [ ] MathTranslations exercises and answer prefixes preserve source order and
  navigate to the intended counterparts.
- [ ] Cover metadata no longer contains sample title, author, translator,
      model, edition, or date values, and the `\Translator 翻译及重排` credit
      line sits directly below the publisher line.
- [ ] `\makecover`, `\makecontents`, `\makebibliography`, and `\printterminology`
      are each called exactly as required; `\printterminology` is the final
      document content.

## Completion Note

Record:

- scope reviewed;
- source edition and files used;
- compilation command and result;
- date or version of external terminology resources consulted;
- unresolved ambiguities and known visual differences;
- any intentional departure from the source.
- coverage ledger totals, finding dispositions, and which final-PDF destination
  checks were actually performed; distinguish reviewed, repaired and validated.

## Multiline sign-off

- [ ] Reconcile the [display ledger](latex-quality.md#display-review-ledger) with compiled inputs and manually covered displays. No unresolved groups remain. Record justified exceptions, source and final PDF checks, and build results separately.
- [ ] Check notation distinctions against the original independently of alignment.
