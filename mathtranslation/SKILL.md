---
name: mathtranslation
description: Translate mathematical books, papers, notes, and existing LaTeX projects into rigorous Chinese LaTeX, review/repair an existing translation, compile and visually verify the result (xelatex + biber + texindy, Windows/WorkBuddy), convert hard-coded references into clickable cross-references, and migrate a translation from the old mathtranslation template onto mathtranslation.cls v3.3. Use when source fidelity, mathematical correctness, terminology consistency, cross-references, citations, compilation, and PDF-level proofreading matter. Do not use for ordinary non-mathematical translation.
---

# MathTranslation

A unified skill for translating, reviewing, compiling, and maintaining rigorous Chinese LaTeX editions of mathematical books, papers, and lecture notes. It integrates four tightly coupled workflows:

1. **Translate & review** — translate mathematical sources into publication-grade Chinese LaTeX, or audit and repair an existing translation against the published original (core workflow).
2. **Build & visually verify** — compile locally (Windows / WorkBuddy) with `xelatex + biber + texindy` and prove correctness on the rendered PDF, not merely by exit code. See [references/build-verify.md](references/build-verify.md) and `scripts/build_and_check.py`.
3. **Convert hard-coded references** — replace plain-text references (`定理 3.4`, `(2.3)`, `见 3.25`, index page numbers) with clickable `\ref` / `\eqref` / `\hyperpage` links. See [references/hardref.md](references/hardref.md) and [references/hardref-completeness.md](references/hardref-completeness.md).
4. **Migrate to `mathtranslation.cls` v3.3** — safely upgrade legacy single-file `ctexart` translations to the `ctexbook`-based `mathtranslation.cls` v3.3 with regression auditing. See [references/cls-v33-upgrade.md](references/cls-v33-upgrade.md).

**Non-negotiable invariants across all workflows:**
- The published source PDF is the sole authority for mathematical content and visible numbering.
- Never silently rewrite mathematics, invent omitted proof steps, or silently "fix" suspected source errors.
- On terminology school conflicts, **Banana Space (`bananaspace.org`) takes precedence**; use the bundled audited baseline.
- Compilation red line: **0 errors / 0 undefined references / 0 missing characters / 0 new overfull boxes**.
- Always verify rendered numbering and link destinations directly from the final compiled PDF.

General scan-retypesetting patterns (shared equation counters, per-chapter claims, overfull repair) live in the companion skill `latex-book-retypeset`; this skill focuses on Chinese mathematical translation and the `mathtranslation.cls` template ecosystem.

---

## Fast Task Routing

Before acting, read the references and scripts for your specific task instead of relying on memory:

| Task | Required references | Scripts / assets |
|---|---|---|
| New project / chapter staging | [workflow.md](references/workflow.md), [mathtranslations-template.md](references/mathtranslations-template.md) | `assets/template-v3.3/` (primary), `assets/mathtranslations-translation-template.tex` (legacy reference) |
| Terminology & anti-calque prose | [confirmed-terminology.md](references/confirmed-terminology.md), [terminology-exceptions.md](references/terminology-exceptions.md), [math-prose-pitfalls.md](references/math-prose-pitfalls.md) | `scripts/audit_latex.py` (includes math-prose calque checks) |
| French mathematical sources | [french-mathematics.md](references/french-mathematics.md), [french-calibration.json](references/french-calibration.json) | — |
| Independent review & forensic audit | [independent-review.md](references/independent-review.md), [forensic-review.md](references/forensic-review.md), [fidelity-patterns.md](references/fidelity-patterns.md), [overbar-review.md](references/overbar-review.md) | `scripts/review_ledger.py`, `scripts/import_review_units.py` ([batch-review-import.md](references/batch-review-import.md)), `scripts/inventory_overbars.py` |
| Source omissions / suspected typos | [page-evidence-review.md](../latex-book-retypeset/references/page-evidence-review.md) | `../latex-book-retypeset/scripts/render_page_evidence.py` |
| Commutative / arrow-and-node diagrams | [diagram-practice.md](references/diagram-practice.md); companion [latex-array-diagram-audit](../latex-array-diagram-audit/SKILL.md) ([no-vision-verification.md](../latex-array-diagram-audit/references/no-vision-verification.md), [continuous-review.md](../latex-array-diagram-audit/references/continuous-review.md), [reusable-tools.md](../latex-array-diagram-audit/references/reusable-tools.md)) | Companion `inventory_diagrams.py`, `apply_exact_repairs.py`, `compare_pdf_pages.py` |
| Mathematical illustrations & figure audits | [illustrations.md](references/illustrations.md), [figure-capture.md](references/figure-capture.md), [screenshot-audit.md](references/screenshot-audit.md), [figure-audit.md](references/figure-audit.md) | `scripts/capture_pdf_region.py`, `scripts/figure_page_pair_review.py`, `scripts/figure_size_review.py` |
| TeX style, display spacing & alignment | [latex-quality.md](references/latex-quality.md) (`#display-paragraph-spacing`, `#display-alignment-and-acceptance`, `#chinese-typesetting`) | `scripts/audit_latex.py --profile mathtranslations --strict` |
| 5-step build & visual verification | [build-verify.md](references/build-verify.md) | `scripts/build_and_check.py` |
| Bare-ref inventory & link conversion | [hardref.md](references/hardref.md), [hardref-completeness.md](references/hardref-completeness.md) | `scripts/audit_bare_references.py`, `scripts/convert_hardrefs.py`, `scripts/convert_bare_refs.py` |
| Book-wide terminology & index audits | [terminology-review.md](references/terminology-review.md), [index-audit.md](references/index-audit.md), [index-review-ledger.md](references/index-review-ledger.md) | `scripts/audit_related_indexes.py`, `scripts/index_review_ledger.py`, `scripts/index_records.py`, `scripts/audit_index_pdf_links.py` |
| Legacy template -> `cls` v3.3 upgrade | [cls-v33-upgrade.md](references/cls-v33-upgrade.md) | `assets/template-v3.3/mathtranslation.cls` |
| Pre-delivery final sign-off | [review-checklist.md](references/review-checklist.md) | `scripts/audit_latex.py`, `scripts/build_and_check.py` |

---

## 1. Startup Check, Source of Truth & Project Setup

### Upstream check
On first use of this skill in each project, check the default branch of [VesperaZephyr/agent-skills](https://github.com/VesperaZephyr/agent-skills), review differences against the local skill directory and needed companion resources, and record the upstream commit. If GitHub is unreachable, note that the check could not run and proceed with the local copy.

### Content authority vs. presentation authority
1. **Inventory first**: inspect the supplied source PDF, TeX files, bibliography, figures, fonts, templates, and any existing translation before editing.
2. **Published source PDF governs content**: use source TeX only to recover markup, labels, and macros; when TeX disagrees with the published PDF, follow the PDF. If the source PDF is unavailable, state that limitation explicitly and never claim page-level verification.
3. **Never silently fix suspected source errors**: preserve them by default and log the issue; apply a correction only on explicit user request or reliable errata/page evidence. For omissions or suspected misprints, inspect the full source page and neighbors and save visual evidence using [page-evidence-review.md](../latex-book-retypeset/references/page-evidence-review.md) and `../latex-book-retypeset/scripts/render_page_evidence.py`.
4. **Separate presentation authority**: when the user selects the MathTranslations template, the project's `mathtranslation.cls` (currently v3.3) governs layout, fonts, semantic environments, hyperlinks, and terminology-index mechanics, while the source PDF still governs mathematical content and displayed numbering.

### Template & project setup
- **Existing projects**: preserve the project's document class, packages, directory layout, labels, citation keys, macros, and build system unless a change is needed or the user explicitly requests the MathTranslations template.
- **Primary book template (`mathtranslation.cls` v3.3)**: bundled complete under `assets/template-v3.3/` (`mathtranslation.cls`, `main.tex`, `preface.tex`, `chapters/chapter01.tex`, `appendices/answers.tex`, `references.bib`, `graphics/logo.pdf`, `tools/build.sh`). Use its public interface (`\makecover`/`\maketitle`, `\frontmatter`, `\makecontents`, `\mainmatter`, `\appendix`, `\makebibliography`, `\printterminology`) and build via `tools/build.sh full` (xelatex x2 -> biber -> xelatex x2). The class loads `biblatex` from `BibStyle`/`BibFile` options, so call `\addbibresource` only — **never `\usepackage{biblatex}`**. v3.3 adds `ShowCompileDate=true` (`\CompileDate`, defaulting to `\today`) and automatic trailing-display QED placement for `proof`/`example`/`remark`.
- **Legacy reference template**: `assets/mathtranslations-translation-template.tex` (single-file `ctexart`) and `assets/logo.pdf` are bundled as historical reference only; copy them only if the legacy variant is explicitly requested. **Never modify files under `assets/`** (unit tests enforce exact SHA-256 hashes on the legacy `.tex` and `logo.pdf`); edit project copies only.
- **User-supplied templates**: if the user provides a newer `mathtranslation.cls` or `mathtranslations-translation-template.zip` (formerly `MathTranslations-Template.zip`), inspect that exact file, diff its contract against the bundled baseline, and follow the user's version.
- **Compilation date on covers**: for LWW / AJbook projects, display a build-time date (e.g., `\today`) on the cover; for `mathtranslation.cls` v3.3 projects, enable `ShowCompileDate=true`.
- **Glossary first**: build a compact project glossary before translating substantial text; keep named objects and notation stable across chapters. Stage new projects with [references/workflow.md](references/workflow.md).

---

## 2. Terminology Policy & Mathematical Prose Quality

### Terminology authority & conflict resolution
The bundled [references/confirmed-terminology.md](references/confirmed-terminology.md) (3,141 audited mathematical entries + separate personal-name table, synced and verified 2026-12-07) and [references/terminology-exceptions.md](references/terminology-exceptions.md) (93 unresolved entries and naming boundaries) form a self-contained baseline; do not assume an external workspace glossary exists.

Resolve conflicts in this strict order:
1. **Explicit user instructions** in the current session override all defaults.
2. **Banana Space (`bananaspace.org`) takes precedence** on translation-school conflicts over external lists such as `mathtranslations.org` (e.g., `topos` -> `意象`, `operad` -> `算畴`, `anima` -> `生象`, `perverse sheaf` -> `错致层`, `proper morphism` -> `紧合态射`, `ringed space` -> `环化空间`, `enriched category` -> `充实范畴`, `suspension` -> `纬悬`, `loop space` -> `环路空间`, `nerve` -> `脉`, `opposite category` -> `反范畴`, `Chern class` -> `陈类`, `double category` -> `双范畴`, `bicategory` -> `弱 $2$-范畴`). Override only objective mathematical errors, typos, or miscategorizations. **Never blindly overwrite the bundled Banana-Space-first baseline with raw external terminology exports**; use online databases only to look up absent terms.
3. **Algebraic `form` dual convention (`型` / `形式`)**: in algebraic contexts (`bilinear form`, `quadratic form`, `hermitian form`, `trace form`, etc.), both `型` and `形式` are standard Chinese renderings (e.g., `双线性型` / `双线性形式`) and are noted as candidates in the table. Pick one convention and keep it consistent across the entire book. Differential forms and modular forms remain `形式`.
4. **Universal eponymous-term rule (do not translate foreign mathematicians' names)**: for **all** mathematical proper nouns named after non-Chinese mathematicians — spaces, groups, rings, theorems, lemmas, conjectures, manifolds, operators, etc. (e.g., `Hilbert 空间`, `Banach 空间`, `Riesz 表示定理`, `Grothendieck 群`, `Hodge 猜想`, `Abel 群`, `Abel 范畴`, `Abel 簇`, `Lie 群／Lie 代数`, `Galois 群`, `Noether 环`, `Artin 环`, `Boole 代数`, `Euclid 空间`, `Riemann 度量`, `Hermite 矩阵`, `Hausdorff 空间`, `Cauchy 序列`, `Gauss 曲率`, `Poincaré 引理`, `Lebesgue 积分`, `Fourier 变换`, `Nakayama 引理`, `Iwasawa 分解`) — **keep the original Latin surname untranslated** in base/surname form (dropping adjectival suffixes such as `-ian`/`-ean`, e.g., `abelian` -> `Abel`, `Noetherian` -> `Noether`, `Euclidean` -> `Euclid`, `Riemannian` -> `Riemann`, `Hermitian` -> `Hermite`, `Boolean` -> `Boole`). Never write transliterated forms such as `希尔伯特空间`, `巴拿赫空间`, `里斯表示定理`, `格罗滕迪克群`, `霍奇猜想`, `阿贝尔群`, `李群`, or `Abelian 群`.
   - *Exceptions*: (a) **Chinese mathematicians** retain Chinese characters (`陈类`, `周群`, `曾定理`, `华罗庚引理`, `Calabi–丘流形`); (b) **biographical / historical prose** referring to the person rather than a mathematical object (e.g., `尼尔斯·亨里克·阿贝尔`) may use the translated personal name (`Personal Names` section of `confirmed-terminology.md`); (c) **lexicalized non-surname Chinese math idioms** stay as-is (`交换化` for abelianization, `勾股定理`, `孙子定理`, `辗转相除法`, `两点分布`); (d) **original English text** (English columns, quotations, bibliographic titles, and `\newterm{abelian-group}{Abel 群}{abelian group}`) keeps exact original English spelling (never strip `-ian`).
5. **Sense-level matching**: match each entry by its stated mathematical sense. Terms in `terminology-exceptions.md` have no forced default — surface the unresolved choice in context instead of silently promoting a doubtful guess.

### Anti-calque mathematical prose rules (mandatory before translating or Pass 1 review)
Read [references/math-prose-pitfalls.md](references/math-prose-pitfalls.md) before drafting or reviewing prose. Translate mathematical meaning rather than English sentence shells, and eliminate these recurring cross-model calques:

- **`identify A with B`** -> `将 $A$ 与 $B$ 等同 / 视作 / 看作` (**never `识别为`**; `canonical identification` -> `典范等同`).
- **`write ...` (introducing notation/expressions)** -> `记 / 令 / 写作 / 写下 / 记为` (**never `我们写 $f = u + iv$`**).
- **`vanish`** -> context-sensitive: `为零 / 恒为零 / 消没` at a point/set or in cohomology; **`vanish at infinity` (e.g., Folland §4.5 $C_0(X)$) is not literally `为 0` — use `在无穷远处消失 / 在无穷远处消没`**; **ban `湮没`** (heavy machine-translation feel).
- **`send x to y` / `take ... to ...`** -> `将 $x$ 映到 $y$ / 映为 $y$` (**never `送到 / 带到`**).
- **`preserve` / `respect`** -> `保持 / 与……相容` (**never `保存 / 保护 / 尊重`**).
- **`up to ...`** -> `在……意义下(唯一) / 相差……` (**never `直到一个同构 / 最多差一个`**).
- **`Indeed` / `Recall` / `Observe` / `Note that` / `Say` / `Fix` / `Let`** -> `事实上 / 回顾 / 注意到 / 譬如(不妨设) / 固定 / 设` (avoid stiff `确实 / 观察到 / 说`).
- **Logic, quantifiers, and articles**: strictly preserve the force of `if`, `only if`, `unique`, `respectively`, `some`, `any`, `each`, `arbitrary`; prune redundant English-style `一个` and stacked `的` chains.
- **French mathematical sources**: read [references/french-mathematics.md](references/french-mathematics.md) before substantial work (French logical constructions, author's `résumé`/`préface` vs. translator's preface, multi-volume terminology reconciliation). Use [references/french-calibration.json](references/french-calibration.json) for source-located error calibration (reviewed examples are not evidence of model weight training).

---

## 3. Independent Translation & Evidence-Driven Review

- **Fresh-context isolation**: when both translation and independent review are in scope, separate translator and reviewer into clean-context subagents (e.g., `fork_turns="none"`) per [references/independent-review.md](references/independent-review.md); for an existing translation, dispatch reviewers only without inventing a translator role. Never feed translator reasoning or self-review to the reviewer; the reviewer inventories the source first before opening the frozen translation. Assign disjoint output paths; the coordinator owns shared glossary, labels, integration, and final builds. Without context-isolation tools, report staged self-review honestly rather than claiming independent review.
- **Reconciling prior work & batching**: before dispatching reviewers on an existing book, reconcile prior review reports against actual remaining scope, reuse verified coverage at its recorded level, and size assignments by mathematical density and dependencies rather than fixed page quotas. Batch confirmed nonconflicting edits before rebuilding; final delivery still requires the full build and visual checks. See [references/forensic-review.md](references/forensic-review.md), `scripts/review_ledger.py`, and [references/batch-review-import.md](references/batch-review-import.md) (`scripts/import_review_units.py`).
- **Complementary final-pass reviewers**: on an existing translation's final pass, assign separate read-only peer checks when concrete gaps warrant it (mathematical closure, cross-reference/page locators, or typography), giving each reviewer the exact project path, PDF filename/version, scope, and no-edit boundary; the coordinator integrates findings and verifies the exact final artifact. See [complementary final-pass reviewers](references/independent-review.md#complementary-final-pass-reviewers).
- **Specialized fidelity checks**:
  - Closure / zero-extension / overbar notation: [references/overbar-review.md](references/overbar-review.md) + `scripts/inventory_overbars.py` (locates explicit TeX commands only; cannot detect missing symbols or certify meaning).
  - Structural, caption, notation, OCR, and residual-language scans: [references/fidelity-patterns.md](references/fidelity-patterns.md).
  - Comprehensive index review: freeze source and baseline PDFs, register the complete source inventory with stable IDs before sharded review, merge evidence in one ledger, batch repairs, and verify the final index bidirectionally. See [references/index-review-ledger.md](references/index-review-ledger.md) (run `#final-evidence` before closing; run `#索引链接批查工具` for PDF link checks), [references/index-audit.md](references/index-audit.md), `scripts/index_review_ledger.py`, `scripts/index_records.py`, and `scripts/audit_index_pdf_links.py`.

---

## 4. LaTeX Typesetting, Math, Diagrams & Figures

Read [references/latex-quality.md](references/latex-quality.md) whenever editing TeX, resolving OCR ambiguities, or repairing references.

### Math, prose & template discipline
- **Keep math in native LaTeX**: reuse sound source macros/environments; never replace formulas with prose, screenshots, or Unicode lookalikes. Preserve theorem-like environments, equation structure, bibliography links, footnotes, figures, tables, and section hierarchy; never invent missing proof steps, citations, labels, or references.
- **Display paragraph spacing**: when a display continues the preceding prose paragraph, start it immediately after the prose with **no blank line and no `\par`**; keep same-paragraph text after the display on the next source line; place a list-opening display directly after `\item`. Preserve genuine paragraph breaks and verify rendered spacing per [display-paragraph-spacing](references/latex-quality.md#display-paragraph-spacing).
- **Multi-line display grouping & alignment**: choose environments by mathematical structure (`equation`/`\[...\]` for single displays, `align` with `&=` on main relation signs for derivations, `gather` for independent centered rows); preserve printed equation numbers and anchors. Verify on the final PDF per [display-alignment-and-acceptance](references/latex-quality.md#display-alignment-and-acceptance).
- **Lists, quotes & punctuation**:
  - Use `enumerate` for every ordered list; never hard-code `1.` / `(1)`.
  - Write Chinese double quotes with TeX ligatures (`` `` `` opening, `''` closing); never use Unicode curly quotes.
  - Use **English half-width punctuation** throughout Chinese prose, headings, theorem heads, captions, list text, footnotes, `\text{}` inside math, and template output. Verify sources and final PDF per [chinese-typesetting](references/latex-quality.md#chinese-typesetting).
- **MathTranslations template specifics**: keep the publisher line and the slightly larger `\Translator\ 翻译及重排` credit line directly beneath it on the cover; introduce each indexed concept once with `\newterm{stable-key}{中文术语}{English term}`, write the Chinese term normally thereafter, and keep a single `\printterminology` as the final document call; never hard-code theorem, equation, section, figure, table, or page numbers in prose.

### Commutative & arrow-and-node diagrams (`tikz-cd`)
- Rebuild every commutative, morphism, category, pullback/pushout, or arrow-and-node diagram in `tikz-cd` (`tikzcd` environment). **Never substitute screenshots or raster images.**
- Read [references/diagram-practice.md](references/diagram-practice.md) before authoring or reviewing diagrams. When installed, follow the full companion skill [latex-array-diagram-audit](../latex-array-diagram-audit/SKILL.md), including [no-vision-verification.md](../latex-array-diagram-audit/references/no-vision-verification.md), batch regression [continuous-review.md](../latex-array-diagram-audit/references/continuous-review.md), and exact-repair / page-comparison tools [reusable-tools.md](../latex-array-diagram-audit/references/reusable-tools.md) (`apply_exact_repairs.py`, `compare_pdf_pages.py`). If unavailable, follow `diagram-practice.md` locally, manually inventory the compiled build chain, and report the method and limitations.
- **Mandatory diagram checks**: inventory the full compiled chain including `array`/`aligned`/`matrix`/`CD`/`xymatrix`, custom macros, footnotes, and appendices (never rely on `tikzcd`-only search); classify every candidate (diagram / formula-table / macro / unresolved) and do not mechanically rewrite ordinary matrices; build independent source and translation node grids and edge lists; verify geometric endpoints, arrowheads, injection hooks (`hook'` flips hook side, not arrow direction; a `\hookrightarrow` glyph in a label or a later `rightarrow` override does not draw a hook), double heads, equal/no-head styles, label sides, empty/zero rows, and logical annotations (uniqueness, proposed-lift `?`). If image viewing fails, check the path/viewer once, then report structural, geometric, and direct-visual checks separately and leave unviewed details explicitly unverified — **never certify visual fidelity from compilation or OCR text alone**.

### Mathematical illustrations & vector-PDF priority
- **Representation priority (vector PDF first)**: when the source PDF contains clean vector art suitable for reuse, **preserve it as a cropped vector PDF**. Use native **TikZ / PGFPlots** for redraws and editable translated labels. **A 400-DPI PNG is rasterized, not lossless vector preservation** — never downgrade a sound vector asset to a raster screenshot merely to standardize a pipeline. Decide between vector reuse, redraw, and panel reflow by actual printed label legibility and mathematical fidelity.
- **Capture & audit workflows**:
  - Asset selection & per-figure diagnosis: [references/illustrations.md](references/illustrations.md) (diagnose identity, mathematical completeness, crop, representation, label readability, and final-page placement separately).
  - Source screenshots / scans: [references/screenshot-audit.md](references/screenshot-audit.md).
  - Concrete PDF cropping & TikZ redraws: [references/figure-capture.md](references/figure-capture.md) + `scripts/capture_pdf_region.py` (exports cropped PDF + PNG preview + provenance; **file creation is not visual verification** — open previews in a viewer and track export vs. review status separately).
  - Book-wide figure audit: [references/figure-audit.md](references/figure-audit.md) + `scripts/figure_page_pair_review.py` (full-page source/final pairs) + `scripts/figure_size_review.py` (final vector placement measurements and review candidates; does not assign pass/fail). Re-verify every high-impact claim in TikZ source (`(a)--(b)` always points to `b`), apply repairs via persisted script files (**never inline shell heredocs containing backslashes**, where `\f` becomes formfeed), then rebuild and re-render to confirm.
- **Figure typesetting & placement**:
  - Always use `\begin{figure}[htbp] \centering ... \caption{...}\label{fig:...} \end{figure}` (never `\begin{center}` inside `figure`); place `\caption` before `\label`; never hard-code manual prefixes (`图 3.1:`) inside `\caption`; reference in prose via `图~\ref{fig:X-Y}`.
  - Prefer width relative to `\linewidth` measured in the actual container, chosen from final label size, aspect ratio, and available page height (do not enforce a universal `0.40–0.80` band or copy original column ratios blindly); add `keepaspectratio` when bounding both width and height. Count and verify every panel in multi-panel figures standalone and on the final book page.
  - Handle small/wrapped uncaptioned figures case by case: test wrapping in uninterrupted prose or use side-by-side `minipage` when alignment stability matters; promote to centered/full-width figures when wide, label-dense, or near displays, lists, theorem environments, or page breaks (avoid `wrapfigure` around those structures). Inspect the full final page and neighbors after the complete build.

---

## 5. Build & Visual Verification

Verification is part of translation, not an optional final polish. Full Windows / PowerShell environment details (encoding traps, broken-coreutils detection, rendering, glyph-level measurement, overfull reduction, bookmark checks) live in [references/build-verify.md](references/build-verify.md).

- **5-step build**: always run 3 `xelatex` passes; if the project has an index (`\makeindex` / `main.idx`), run all **5 steps** (`xelatex -> biber -> xelatex -> texindy [C locale] -> xelatex`). Skipping `texindy` causes silent index corruption without throwing an error.
- **Use the cross-platform driver**: run `python scripts/build_and_check.py <project_dir>` (defaults to cwd). It executes all steps, forces C locale only for `texindy`, inspects **build3** (not build1) for both `file:line:` and `^!` errors plus undefined refs and missing glyphs, writes `_build_report.txt`, and exits non-zero on any non-zero error count.
- **Non-ASCII path rule**: **never pass `-output-directory`** on non-ASCII paths; change working directory (`cwd`) instead.
- **Class macro redefinition trap**: if a `.cls` redefines `\[` -> `equation*` and `\qedhere` -> `\tag*`, never wrap `align*` inside `\[ \]` and never put `\qedhere` inside `aligned`.
- **Rendered PDF proof**: extract text from the final PDF to assert actual printed numbers (`定义 X.M.K`, `定理 X.Y`, `图 X.Y`) — exit code 0 alone can still ship broken counters. Visually inspect affected pages and neighbors at repair checkpoints, plus cover, TOC, index, and last page at delivery (confirm zero `??`, valid links, clean layout). Reuse valid unchanged baseline evidence instead of re-rendering unrelated pages after isolated fixes.

---

## 6. Hard-Coded Reference Conversion & v3.3 Template Migration

### Converting hard-coded references to clickable links
Full procedures live in [references/hardref.md](references/hardref.md) and [references/hardref-completeness.md](references/hardref-completeness.md):

- **Inventory before converting**: run `scripts/audit_bare_references.py` over all compiled sources (covering bare `(15)`, decimals, lists, Roman chapter/section refs, and pages), classify every candidate, and verify new PDF links against intended anchors. Never equate `0 Undefined reference` or an increased link count with completeness.
- **Unique AUX-derived label rule**: convert automatically **only when a UNIQUE candidate label** in `main.aux` matches chapter/appendix scope + exact printed number (AUX field 1) + object type. Always derive the number->label map from `main.aux`; never hand-write it.
- **Counter models**:
  - `mathtranslation.cls` v3.1+ (`ctexbook`): theorem-like environments default to independent per-section counters (`section.item`) carried across `\input` files — simulate the full chapter chain and use `scripts/convert_hardrefs.py` (dry-run / `--apply`).
  - Book classes (`AJbook.cls` / `ctexbook`): theorem-like environments often share one counter with labels `<type>:<chap><sec>.<item>` — resolve by `(chapter, number)` from `main.aux` and use `scripts/convert_bare_refs.py` (dry-run / `--go`).
- **Hand-typeset unlabeled items**: insert `\phantomsection\hypertarget{item:<chap>.<N.M>}{}` and link with `\hyperlink{item:<chap>.<N.M>}{N.M}` — do **not** add `\label` (it alters formatting).
- **Index & cover `page.1` collision**: wrap index / symbol-list page numbers with `\hyperpage{<P>}`, and wrap the cover in `\hypersetup{pageanchor=false}` ... `\hypersetup{pageanchor=true}` to eliminate `page.1` anchor collisions. Recompile twice and verify destination pages in the PDF.

### Migrating legacy templates to `mathtranslation.cls` v3.3
Full steps and PyMuPDF regression audit live in [references/cls-v33-upgrade.md](references/cls-v33-upgrade.md). A naive `\documentclass` swap compiles while silently corrupting numbering. Key steps: shift every heading down one level (`\section` -> `\chapter`, `\subsection` -> `\section`, ...); restore continuous equation numbering via `\@removefromreset{equation}{chapter}`; rebind theorem aliases to the shared `\c@theorem` register; surgically clear residual `\@addtoreset{X}{section}` hooks (never wipe `\cl@section`); delete stale `.aux`/`.toc`/`.out` files before clean rebuild. From v3.2+, `\makebibliography` and `\printterminology` already enter `\backmatter` with unnumbered `\chapter*`, requiring no manual override.

---

## 7. Final Verification & Delivery Report

### Three-pass verification & deterministic checks
1. **Batch integration**: establish a trustworthy baseline, group confirmed nonconflicting edits before checkpoint rebuilds, clean auxiliary files after template/interface changes, and run the full build + final-PDF verification after the last edit.
2. **Three separate passes**:
   - **Pass 1 — Chinese prose, anti-calque & terminology**: audit prose against [references/math-prose-pitfalls.md](references/math-prose-pitfalls.md). For book-wide terminology consistency, follow [references/terminology-review.md](references/terminology-review.md) (derive intended glossary, sweep variant families, audit index CN<->EN pairings and pinyin keys, dispatch fresh-context chapter readers, classify A-type unify vs. B-type split, trace related index entries with `scripts/audit_related_indexes.py`, repair via persisted `(file, old, new, expected_count)` scripts, rebuild, and assert old terms = 0 / new terms present in extracted PDF text).
   - **Pass 2 — Mathematics & structural fidelity**: compare against the source PDF section by section (formulas, hypotheses, quantifiers, exercises, footnotes, diagrams, figures, rendered numbering).
   - **Pass 3 — Compilation & visual layout**: inspect overfulls, display spacing/alignment, half-width punctuation, bookmarks, and actual PDF link destinations.
3. **Deterministic script audit**: run `python scripts/audit_latex.py <project-or-tex>` (add `--profile mathtranslations` for `mathtranslation.cls` projects; add `--strict` when warnings should fail CI). This checks duplicate labels, undefined refs/citations, missing assets, template contract, full-width punctuation, curly quotes, manual numbered lists, and math-prose calques.
4. **Checklist closure**: complete [references/review-checklist.md](references/review-checklist.md), recording punctuation and display-alignment coverage, exceptions, and unresolved locations by chapter/range on the final PDF.

### Required delivery summary
Always report:
- Exact translated or reviewed scope (keeping **reviewed**, **repaired**, and **final-PDF validated** statuses distinct);
- Source edition/files used, content authority, and presentation authority;
- Build command executed, full outcome, and `audit_latex.py` verdict;
- Checks performed (including extracted PDF numbering assertions, reference-destination checks, and visual inspection scope);
- Exact final PDF artifact checked (path, page count, and SHA-256 when useful);
- Unresolved ambiguities, suspected source errors, missing assets, or visual differences needing human judgment — keeping **source-authored deferrals** distinct from **unresolved translation issues**.

---

## 8. Bundled Resources

### References (`references/`)
- `references/confirmed-terminology.md` — audited Chinese terminology baseline (3,141 entries, Banana Space priority, algebraic `form` `型`/`形式` candidates, plus separate personal-name table).
- `references/terminology-exceptions.md` — unresolved terms, sense boundaries, and naming rules (93 entries).
- `references/math-prose-pitfalls.md` — recurring English/French mathematical prose calques (`identify`, `write`, `vanish`, `send to`, `up to`, `Indeed`, quantifiers, articles) and restructuring rules.
- `references/workflow.md` — staged workflow for new translations.
- `references/mathtranslations-template.md` — `mathtranslation.cls` v3.3 template interface, counter remapping, and vector-first figure policy.
- `references/latex-quality.md` — TeX editing, OCR recovery, display paragraph spacing, multi-line display alignment, and half-width Chinese typesetting rules.
- `references/review-checklist.md` — pre-completion three-pass review checklist.
- `references/independent-review.md` — clean-context translator/reviewer isolation, handoffs, and repair closure.
- `references/forensic-review.md` — evidence standard for complete sentence- and diagram-level book audits.
- `references/batch-review-import.md` — bulk-importing source unit inventories into `review_ledger.py`.
- `references/fidelity-patterns.md` — targeted structural, caption, notation, OCR, and index fidelity scans and their limitations.
- `references/overbar-review.md` — source-first review of closure, zero-extension, and other overbar notation.
- `references/french-mathematics.md` — French mathematical translation rules, front-matter boundaries, and multi-volume term reconciliation.
- `references/french-calibration.json` — source-located French translation calibration and error-analysis dataset.
- `references/diagram-practice.md` — source-first edge specifications and diagram calibration cases.
- `references/illustrations.md` — mathematical illustration diagnosis, vector-PDF vs. redraw selection, and final-page legibility.
- `references/figure-capture.md` — concrete PDF region cropping and TikZ redraw workflow.
- `references/screenshot-audit.md` — dedicated audit for source-derived raster/scan figures (crop edges, dense marks, effective size).
- `references/figure-audit.md` — book-wide source-vs-translation figure audit pipeline, 200-DPI zoom review, and scripted repair closure.
- `references/build-verify.md` — 5-step compile and visual-verification recipe (Windows / WorkBuddy).
- `references/hardref.md` — hard-coded reference -> clickable cross-reference procedure.
- `references/hardref-completeness.md` — bare-reference completeness audit preventing silent missing links.
- `references/terminology-review.md` — book-wide terminology-consistency audit, scripted repair, and PDF-level regression.
- `references/index-audit.md` — index hierarchy comparison, sort/display paths, and structural index repairs.
- `references/index-review-ledger.md` — sharded index-review ledger workflow, `#final-evidence` checklist, and `#索引链接批查工具` CSV audit format.
- `references/cls-v33-upgrade.md` — legacy `ctexart` -> `mathtranslation.cls` v3.3 migration and regression audit.

### Scripts (`scripts/`)
- `scripts/audit_latex.py` — deterministic LaTeX audit (labels, refs, assets, template profile, punctuation, quotes, math-prose calques).
- `scripts/build_and_check.py` — 5-step build driver (`xelatex + biber + texindy`) and build3 verdict.
- `scripts/audit_bare_references.py` — read-only full-source bare-reference inventory to JSON.
- `scripts/convert_hardrefs.py` — `mathtranslation.cls` hard-ref converter (dry-run / `--apply`).
- `scripts/convert_bare_refs.py` — book-class shared-counter bare-ref converter (dry-run / `--go`).
- `scripts/capture_pdf_region.py` — physical-page / bbox export to cropped vector PDF + PNG preview + provenance.
- `scripts/figure_page_pair_review.py` — caption inventory and full-page source/translation pair report.
- `scripts/figure_size_review.py` — final-PDF vector placement measurements and manual size-review candidates.
- `scripts/review_ledger.py` — source-page coverage, content-unit mapping, versioned PDF snapshots, and stale-evidence tracking.
- `scripts/import_review_units.py` — preview and bulk-register source units into `review_ledger.py`.
- `scripts/inventory_overbars.py` — candidate locator for explicit TeX overbar commands.
- `scripts/audit_related_indexes.py` — candidate locator for index entries affected by terminology renames.
- `scripts/index_review_ledger.py` — sharded index-review ledger manager and bidirectional coverage checker.
- `scripts/index_records.py` — index record parsing helper module.
- `scripts/audit_index_pdf_links.py` — final-PDF index hyperlink destination and anchor batch auditor.

### Assets, Tests & Metadata (`assets/`, `tests/`, `agents/`)
- `assets/template-v3.3/` — complete bundled `mathtranslation.cls` v3.3 starter project (`mathtranslation.cls`, `main.tex`, `preface.tex`, `chapters/chapter01.tex`, `appendices/answers.tex`, `references.bib`, `graphics/logo.pdf`, `tools/build.sh`); copy into new projects, never edit in place.
- `assets/mathtranslations-translation-template.tex` — legacy single-file `ctexart` template (historical reference; SHA-256 protected by tests).
- `assets/logo.pdf` — cover logo (SHA-256 protected by tests).
- `tests/` — unit test suite: `tests/test_audit_latex.py`, `tests/test_capture_pdf_region.py`, `tests/test_import_review_units.py`, `tests/test_index_records.py`, `tests/test_inventory_overbars.py`.
- `agents/openai.yaml` — optional OpenAI/Codex interface metadata.
