---
name: mathtranslation
description: Translate mathematical books, papers, notes, and existing LaTeX projects into rigorous Chinese LaTeX, review/repair an existing translation, compile and visually verify the result (xelatex + biber + texindy, Windows/WorkBuddy), convert hard-coded references into clickable cross-references, and migrate a translation from the old mathtranslation template onto mathtranslation.cls v3.3. Use when source fidelity, mathematical correctness, terminology consistency, cross-references, citations, compilation, and PDF-level proofreading matter. Do not use for ordinary non-mathematical translation.
---

# MathTranslation

一个统一的数学书中文 LaTeX 翻译 / 审校技能。它把四类密切相关的工作流合并到
一个技能里：

1. **翻译与审校** —— 把数学书籍 / 论文 / 讲义 / 已有 LaTeX 项目译为中文 LaTeX，
   或对照原书复核、修复现有译稿（主干流程，见下）。
2. **编译与可视化验证** —— 在本机（Windows / WorkBuddy）用
   `xelatex + biber + texindy` 编译，并从渲染后的 PDF 层面证明结果真的正确，
   而非仅仅"没报错"。见 [references/build-verify.md](references/build-verify.md)
   与 `scripts/build_and_check.py`。
3. **硬编码引用转可点击交叉引用** —— 把 `定理 3.4` / `(2.3)` / `见 3.25` /
   索引页码等纯文本引用转成 `\ref` / `\eqref` / `\hyperpage` 链接。见
   [references/hardref.md](references/hardref.md) 与 `scripts/convert_hardrefs.py`、
   `scripts/convert_bare_refs.py`。
4. **模板迁移到 mathtranslation.cls v3.3** —— 把旧的 ctexart 单文件模板迁移到
   基于 ctexbook 的 `mathtranslation.cls` v3.3（ctexbook 体系自 v3.1 引入，当前 v3.3），并做回归审计。见
   [references/cls-v33-upgrade.md](references/cls-v33-upgrade.md)。

四条流程共享同一套纪律：**以原书 PDF 为内容权威、不擅自改写、编号从渲染 PDF
实抽、0 错误 / 0 未定义 / 0 缺字符 / 0 新增 overfull 为红线**。翻译工程的
交叉引用补全经验（编号公式共享计数器、按章 Claim、overfull 修复等）沉淀在
独立的重排技能 `latex-book-retypeset` 中，本技能聚焦"中文翻译模板体系"。

## Check upstream at project start

At the first use of this skill in each project, check the default branch of
[VesperaZephyr/agent-skills](https://github.com/VesperaZephyr/agent-skills) before
starting work. Compare this skill's directory and any companion resources used
by the task with the local copy. Use the latest published instructions and
scripts after reviewing the differences. Record the upstream commit for the
project. If GitHub is unavailable, state that the update check could not be
completed and proceed with the local copy.

## Establish The Source Of Truth

核查原书缺项和疑似误植时，查看完整原页及相邻页，保存局部字形、原印与译稿对照和订正依据。重编后从交付 PDF 重新定位修订页。使用共享的[原页取证流程](../latex-book-retypeset/references/page-evidence-review.md)和[取证工具](../latex-book-retypeset/scripts/render_page_evidence.py)。

1. Inventory the supplied PDF, TeX sources, bibliography, figures, fonts,
   templates, and any existing translated files before editing.
2. Treat the published source PDF as the authority for visible mathematical
   content and structure. Use source TeX to recover markup and reduce
   transcription errors, but do not follow it when it conflicts with the
   published PDF.
3. If the source PDF is unavailable, state that limitation and use the best
   available source without pretending that page-level comparison was done.
4. Never silently repair a suspected error in the source. Preserve it by
   default and clearly record the issue; apply a correction only when the user
   requests it or reliable evidence resolves it.
5. Separate content authority from presentation authority. The source PDF
   governs mathematical content; when the user chooses the MathTranslations
   template, `mathtranslations-translation-template.tex` governs typesetting
   conventions.

## Prepare The Project

- For this user’s LWW / AJbook template projects, show the compilation date on the cover using a date that updates at compilation (for example, `\today`).

- Preserve an existing project's document class, packages, file layout, labels,
  citation keys, macros, and build system unless a change is necessary or the
  user explicitly chooses the MathTranslations template.
- For a new project, consult the current MathTranslations guide before choosing
  a template or terminology source. Prefer the latest stable resources linked
  from <https://mathtranslations.org/guide/> over bundled stale copies.
- When a `mathtranslations-translation-template.zip` or
  `mathtranslations-translation-template.tex` is supplied, inspect that exact
  version instead of relying on memory. Archives under the older name
  `MathTranslations-Template.zip` are earlier releases of the same template.
  Read [references/mathtranslations-template.md](references/mathtranslations-template.md)
  before adapting it.
- The current MathTranslations template for books is the `mathtranslation.cls`
  class (ctexbook-based). If the user supplies or prefers it, use its public
  interface (`\makecover`, `\frontmatter`, `\makecontents`, `\makebibliography`,
  `\printterminology`) and build via `tools/build.sh full` (xelatex ×2 → biber →
  xelatex ×2). biblatex is loaded by the class from `BibStyle`/`BibFile`
  options, so only call `\addbibresource` — never `\usepackage{biblatex}`. The
  older single-file `mathtranslations-translation-template.tex` (ctexart) is
  bundled under `assets/` as a legacy reference only.
- If the user selects the MathTranslations template but supplies no template
  files, copy `assets/mathtranslations-translation-template.tex` and
  `assets/logo.pdf` into the project for the legacy variant, or the maintained
  `mathtranslation.cls` + `logo.pdf` for the current variant. Keep the bundled
  masters unchanged; edit the project copies.
- If the user supplies a newer template, prefer that version after comparing
  its contract with the bundled baseline and recording any meaningful changes.
- Build a small project glossary before translating substantial text. Reuse
  established Chinese mathematical terms; keep named objects and symbols
  stable across chapters.
- Read [references/workflow.md](references/workflow.md) when starting a new
  translation, importing a long source, or deciding how to stage the work.

## Confirmed Chinese terminology

Use the user's adopted terminology defaults in
[references/confirmed-terminology.md](references/confirmed-terminology.md).
Search that reference for the relevant English or Chinese term before building
the project glossary; read its context and source-entry column. Read
[references/terminology-exceptions.md](references/terminology-exceptions.md)
for unresolved terms and naming boundaries. The bundled snapshot is
self-contained; do not require a separate workspace glossary to be accessible.
Current explicit user instructions override these defaults.

- In Chinese mathematical prose, write **Abel 群**, **Abel 范畴**, and
  **Abel 簇**, not Abelian 群 or 阿贝尔群. Keep the original English forms
  **abelian group**, **abelian category**, and **abelian variety** in the
  English column, English quotations, and bibliographic titles.
- For the listed fixed terms, use the surname forms: Lie 群／Lie 代数,
  Galois 群, Noether 环, Boole 代数, Euclid 空间, Riemann 度量,
  Banach 空间, Hilbert 空间, Lebesgue 积分, and Fourier 变换.
  This is a term-specific project convention, not a blind replacement of
  all eponymous words or all Chinese personal names.
- A person's translated name (for example 尼尔斯·亨里克·阿贝尔) belongs
  to biographical/name contexts; it does not change Abel 群. Do not strip
  suffixes from original English terms or alter the English argument of
  `\newterm{abelian-group}{Abel 群}{abelian group}`.
- Treat included mappings as terminology choices for their stated sense,
  not permission to change definitions. Terms held in the exceptions
  reference have no forced default. Preserve source context and raise the
  specific unresolved choice instead of silently promoting a doubtful
  translation into the confirmed table.

## Independent translation and review

For substantial translation or independent review, read
[references/independent-review.md](references/independent-review.md).
When translation and independent review are both in scope, use separate
translator and reviewer subagents with fresh contexts when available (for
example `fork_turns="none"`); for an existing translation, assign reviewers
without inventing a translator role. Do not pass translator reasoning or
self-review to the reviewer. The reviewer inventories the source before opening
the frozen translation. Give workers disjoint output paths; the coordinator
owns shared glossary, labels, integration and final builds. Without clean-context
tools, report staged self-review rather than claiming independent review.
Preserve necessary mathematical dependencies in each handoff.

For an existing book, reconcile completed review reports and the actual
remaining scope before dispatching work. Reuse verified prior coverage at its
recorded level (for example, proof review or exercise-by-exercise review);
identify a concrete gap before repeating it. Select task sizes by density and
dependencies, not a fixed page quota. When independent reviewers are available,
let a reviewer complete source inventory and frozen-target comparison in one
assignment, preserving the source-first boundary and an independently
recorded challenge pass. Batch confirmed, nonconflicting edits before the next
build checkpoint; the final PDF still requires the full build and visual checks.
See [references/forensic-review.md](references/forensic-review.md) for the
coverage and evidence requirements and efficient checkpoint rules.

For an existing translation's final pass, use separate read-only peer checks
for concrete gaps in mathematical closure, cross-reference/page locators, or
typography when warranted. Give each reviewer the exact project path, PDF
filename/version, scope, and no-edit boundary. The coordinator integrates findings
and verifies the exact final artifact; see [complementary final-pass reviewers](references/independent-review.md#complementary-final-pass-reviewers).

For a comprehensive index review, freeze the source and baseline PDFs and register
the complete source inventory with stable IDs before assigning disjoint reviewer
shards. Merge evidence in one ledger, batch repairs, then check source coverage
and independently verify the final index in both directions. Compilation, link
targets, and review coverage have separate completion criteria. See the
[index review ledger workflow](references/index-review-ledger.md) and
`scripts/index_review_ledger.py`.

For the final pass, use the [evidence checklist](references/index-review-ledger.md#final-evidence) to review candidate mappings, definition weights, and actual PDF destinations before closing the ledger.

## French mathematical sources

For French mathematical lectures, papers, or books, read
[references/french-mathematics.md](references/french-mathematics.md) before
substantial translation. Check French logical constructions and context-specific
terminology against the adopted Chinese defaults. Inventory front matter and
cross-page boundaries from the source; distinguish an author’s résumé or
préface from a newly written translator’s preface. For multi-volume projects,
reconcile terms by mathematical sense and preserve any unresolved source issue
as such. Use
[references/french-calibration.json](references/french-calibration.json) for
source-located practice and error analysis; reviewed examples are not evidence
of model weight training or performance on unseen sources.

## Translate

- Translate mathematical meaning rather than sentence shape. Use natural,
  concise Chinese while preserving definitions, hypotheses, quantifiers,
  logical dependencies, notation, equation content, theorem status, and the
  force of words such as "if", "only if", "unique", and "respectively".
- Keep math in LaTeX. Reuse the source's macros and environments when they are
  sound. Do not convert formulas into prose, screenshots, or Unicode lookalikes.
- Preserve theorem-like environments, equation structure, bibliography links,
  footnotes, figures, tables, and section hierarchy.
- Recreate commutative diagrams, morphism diagrams, category diagrams,
  pullback or pushout squares, and other arrow-and-node mathematical diagrams
  with the `tikz-cd` package and `tikzcd` environment. Do not replace them with
  screenshots or raster images. Preserve every node, label, arrow direction,
  arrow style, and commutative relationship from the source.
- For sustained diagram review or repair batches, also read
  [continuous review and repair regression](../latex-array-diagram-audit/references/continuous-review.md).
  Distinguish repeated occurrences of the same object, element chases and object-level
  diagrams, zero endpoints and continuation marks, and source figures replaced by
  equivalent formulas. Preserve logical labels such as uniqueness and a proposed
  lift's question mark. Freeze the PDF for parallel readers, integrate edits serially,
  and close each repair against its final rendered page; inherited-context regression
  checks are not independent blind review. If the companion reference is unavailable,
  retain these checks in the local diagram ledger rather than claiming full coverage.
- Before drawing or independently reviewing diagrams, read
  [references/diagram-practice.md](references/diagram-practice.md) for source-first
  edge specifications and calibration cases. These are practice/regression tasks,
  not model weight training. Never transfer a calibration answer to an unseen figure.
- For diagram creation or review, when installed, follow the full
  [diagram audit skill](../latex-array-diagram-audit/SKILL.md), including its
  [no-vision verification procedure](../latex-array-diagram-audit/references/no-vision-verification.md).
  If that skill or its script is unavailable, use the local diagram-practice
  procedure and manually inventory the actual build chain; report the method
  and limitations rather than skipping the check or inventing a script path.
  When available, inventory every source in the actual build chain with
  the diagram-audit skill's `scripts/inventory_diagrams.py`; include `array/aligned/matrix/CD/xymatrix`,
  custom macros, footnotes and appendices as well as `tikzcd`. Classify each
  candidate as a diagram, formula/table, macro to expand, or unresolved; an
  environment name or candidate count alone is not proof that it was reviewed.
  Prefer `tikzcd` for arrow-and-node diagrams, but do not mechanically rewrite
  formula matrices or ordinary tables. Establish source and translation node grids
  and edge lists independently. For each edge verify geometric source/target,
  arrowhead end, injection-hook end, double head/equal/no-head style, label side,
  empty nodes/zero rows, and local plus global style overrides. `r/l/u/d` describe
  position, not mathematical direction; `hook'` changes hook side, not edge
  direction. A `\hookrightarrow` glyph in a label or a `hook` option later
  overridden by `rightarrow` does not render an injection hook.
  If image display fails, first check the image path and viewer once; a tool error
  does not establish that the model lacks vision. Then use source-grid/edge-list
  analysis and PDF text/vector evidence, report structural, geometric and direct
  visual checks separately, and leave unresolved details explicitly unverified.
  Never certify visual fidelity from compilation or OCR text alone.
- For ordinary mathematical illustrations, read
  [references/illustrations.md](references/illustrations.md) before choosing assets
  or doing a book-wide repair. Diagnose identity, mathematical completeness,
  crop, representation, label readability, and final-page placement separately.
  Build independent source and compiled-translation inventories and a per-figure
  ledger; equal counts do not establish correct correspondence.
- For source-derived screenshots or scans in mathematical illustrations, also read
  [references/screenshot-audit.md](references/screenshot-audit.md): inspect the
  source page, original asset, and final page separately, including every crop edge,
  dense marks, effective size, and version-bound evidence.
- For a book-wide source-vs-translation figure audit (逐幅�