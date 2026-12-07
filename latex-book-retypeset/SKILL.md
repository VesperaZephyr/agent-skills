---
name: latex-book-retypeset
description: High-fidelity re-typesetting of scanned or PDF mathematical monographs into compilable, searchable, hyperlinked LaTeX, and sentence-/formula-level auditing of existing re-typeset drafts against the original book. Supports Springer GTM shared-counter books, CJK (xeCJK) monographs, chapter-prefixed pagination (Serre), single-volume bare-numbered monographs (Samuel), handwritten notes, narrow-column AMS books, and recalled exam collections. Pair with mathtranslation for translation+retypesetting; use mathtranslation alone for pure translation.
metadata:
  agent_created: true
---

# LaTeX Book Re-typeset

An engineering skill for **high-fidelity re-typesetting (non-translation)** of scanned/PDF mathematical monographs into clean, searchable, hyperlinked LaTeX, and for auditing/repairing existing re-typeset drafts against the published source.

**Scope boundaries:**
- **Pure re-typesetting**: governed by this skill across four primary architectures (Springer GTM shared counter, CJK `xeCJK` + Fandol, chapter-prefixed `\chapcode` pagination, and single-volume bare-numbered monographs) plus specialized tracks (OCR math-font restoration, handwritten notes, narrow AMS layout, recalled exams).
- **Translation + re-typesetting**: pair with [mathtranslation](../mathtranslation/SKILL.md) (terminology, prose fidelity, anti-calque rules) while enforcing this skill's re-typesetting and final-PDF gates. If the companion skill is unavailable, still enforce all gates below. Pure translation belongs to `mathtranslation`.

---

## Check Upstream At Project Start

On first use of this skill in each project, check the default branch of [VesperaZephyr/agent-skills](https://github.com/VesperaZephyr/agent-skills), compare this skill directory and needed companion resources against the local copy, review differences, and record the upstream commit. If GitHub is unreachable, note that the check could not run and proceed with the local copy.

---

## Fast Task Routing

Read the specific track reference and scripts before editing:

| Track / Task | Required References | Scripts |
|---|---|---|
| Core rules, counters & GTM pitfalls | [discipline.md](references/discipline.md), [pitfalls.md](references/pitfalls.md) | `scripts/audit_text_refs.py`, `scripts/audit_label_numbers.py`, `scripts/rebuild_exercise_labels.py` |
| CJK (`xeCJK` + Fandol) books | [cjk-retypeset.md](references/cjk-retypeset.md) | `scripts/gen_tikz_curve.py`, `scripts/verify_cjk_book.py`, `scripts/unify_punct_halfwidth.py` |
| Chapter-prefixed pagination (`\chapcode`, Serre) | [chapcode-retypeset.md](references/chapcode-retypeset.md) | `scripts/dump_page_heads.py` |
| Single-volume bare-numbered books (Samuel) | [samuel-style-retypeset.md](references/samuel-style-retypeset.md) | `scripts/audit_internal_links.py`, `scripts/audit_bare_xrefs.py`, `scripts/check_link_color.py` |
| OCR math-font restoration (Deligne) | [math-font-retypeset.md](references/math-font-retypeset.md) | `scripts/audit_math_fonts.py`, `scripts/sample_math_glyphs.py` |
| Handwritten notes | [handwritten-notes-retypeset.md](references/handwritten-notes-retypeset.md) | `scripts/render_page_evidence.py`, `scripts/unify_punct_halfwidth.py` |
| Narrow-column / left-numbered AMS books | [narrow-ams-retypeset.md](references/narrow-ams-retypeset.md) | `scripts/audit_log_4pass.py` |
| Chinese recalled exam collections | [recalled-exams.md](references/recalled-exams.md) | `scripts/verify_cjk_book.py` |
| Cross-reference completion (7-pass) | [crossref.md](references/crossref.md) | `scripts/audit_text_refs.py`, `scripts/audit_bare_xrefs.py`, `scripts/audit_internal_links.py`, `scripts/audit_label_numbers.py`, `scripts/rebuild_exercise_labels.py` |
| Sentence-/formula-level content audit | [content-audit.md](references/content-audit.md), [page-evidence-review.md](references/page-evidence-review.md), [evidence-comparison.md](references/evidence-comparison.md) | `scripts/render_page_evidence.py`, `scripts/pair_page_by_text.py`, `scripts/make_compare_crops.py`, `../mathtranslation/scripts/review_ledger.py` |
| Bounded parallel subagents & OCR page-level source | [parallel-retypeset.md](references/parallel-retypeset.md) | `../mathtranslation/scripts/review_ledger.py` |
| Mathematical illustrations (vector-PDF first) | [illustrations.md](../mathtranslation/references/illustrations.md), [figure-audit.md](../mathtranslation/references/figure-audit.md) | `scripts/figure_page_pair_review.py`, `scripts/figure_size_review.py` |
| Commutative / arrow-and-node diagrams | [latex-array-diagram-audit](../latex-array-diagram-audit/SKILL.md) ([review-workflow.md](../latex-array-diagram-audit/references/review-workflow.md), [reusable-tools.md](../latex-array-diagram-audit/references/reusable-tools.md), [no-vision-verification.md](../latex-array-diagram-audit/references/no-vision-verification.md), [continuous-review.md](../latex-array-diagram-audit/references/continuous-review.md#同族缺陷与碰撞修复)) | Companion `inventory_diagrams.py`, `apply_exact_repairs.py`, `compare_pdf_pages.py` |
| Index review & regression | [index-audit.md](../mathtranslation/references/index-audit.md), [index-review-ledger.md](../mathtranslation/references/index-review-ledger.md#final-evidence), [parallel-retypeset.md](references/parallel-retypeset.md#index-during-retypeset) | `scripts/compare_index_ledgers.py`, `../mathtranslation/scripts/index_records.py`, `../mathtranslation/scripts/audit_related_indexes.py`, `../mathtranslation/scripts/audit_index_pdf_links.py` |
| Build, display-paragraph & final verification | [verification.md](references/verification.md) (`#body-review`) | `scripts/audit_log_4pass.py`, `scripts/audit_display_paragraphs.py`, `scripts/unify_punct_halfwidth.py` |

---

## 1. Non-Negotiable Red Lines

| Area | Requirement |
|---|---|
| Source authority | **Published source PDF page images govern all content**; OCR is a search/locator index only. Never trust hidden OCR layers (`HiddenHorzOCR`) for symbols or formulas. |
| Compilation gate | **0 LaTeX errors, 0 undefined references, 0 missing characters (`Missing character`), 0 duplicate labels, 0 dead hyperref links, 0 new overfull boxes.** |
| Source of edits | For generator-driven projects, edit the **generator source** and regenerate; for hand-maintained TeX projects, edit the actual compiled `.tex` sources. Never delete content or references to silence errors. |
| Encoding & line endings | Follow the project's existing encoding/EOL contract (legacy Conway/Xu-Senlin projects use UTF-8 without BOM + CRLF; do **not** impose project-specific CRLF rules on unrelated repositories). |
| Numbering fidelity | Match the original book's numbering architecture (GTM shared `gtmitem`; manual visible number + hidden anchor counter for hand-numbered monographs/exams; per-keyword reset for Samuel). Never alter original numbers for "continuity". |
| Display formulas | Unnumbered source displays use bare `\[...\]` / `align*` / `equation\notag` — **never** assign them numbers. Align multi-line displays by mathematical structure (`&=` on principal relations; `equation`+`split`/`aligned`, `gather`, `multline`, `cases`) and verify on the final PDF. |
| Cross-references | Assign stable labels (`kind:c.s.i`); every resolvable internal reference (chapters, sections, statements, equations, figures, tables, exercises, bibliography entries) must be clickable while preserving original visible text. Verify actual PDF destinations. |
| Chinese punctuation | Default to **English half-width punctuation** in Chinese mathematical prose (including headings, theorem heads, captions, exercises, footnotes, and `\text{}` inside math) unless the user/project specifies otherwise; use TeX ligature quotes (`` ``...'' ``). |
| Graphics (vector-PDF first) | Preserve clean source vectors as **cropped vector PDF** (`clip` enabled in `\includegraphics`); use native **TikZ / PGFPlots** for redraws or translated labels. **A 400-DPI PNG is rasterized, not lossless vector reuse.** Record limitations of source bitmaps explicitly. |

---

## 2. Source Mapping, Content Audit & Visual Evidence

- **Page mapping & provenance ledger**: verify printed folios against physical PDF pages per continuous scan segment before applying any constant offset (check chapter boundaries, front matter, and back matter individually). At project start, establish a source-mapping ledger recording source edition/errata, source PDF SHA-256, page offsets, build entry, and source-unit -> TeX/generator label mapping (including index hierarchy and original folios). Default granularity is chapter/content-type; refine to sentence/formula level for explicit sentence audits or high-risk passages. Refresh final-PDF page maps after every rebuild and never carry forward stale PDF coordinates after pagination shifts. See [parallel-retypeset.md](references/parallel-retypeset.md#重排开工时建立来源映射) and `../mathtranslation/scripts/review_ledger.py` (tracks ledger freshness only; never substitutes for comparing against the source PDF).
- **Sentence-/formula-level review of existing drafts**: follow [content-audit.md](references/content-audit.md). Verify printing/edition and scan coverage, freeze the proof PDF, audit forward from source (omissions) and backward from draft (insertions/mismatches), verify full physical-page coverage on both PDFs, and check actual TOC link destinations. For omissions, front matter, micro-glyphs, or suspected source misprints, follow [page-evidence-review.md](references/page-evidence-review.md) and export full-page + high-DPI crops + hashed manifest via `scripts/render_page_evidence.py`.
- **Side-by-side comparison exhibits**: follow [evidence-comparison.md](references/evidence-comparison.md). For scan-only PDFs without a text layer, run `scripts/pair_page_by_text.py` (12-gram + digit-weighted monotonic DP -> `pairs.json`; manually review low-score pairs) and `scripts/make_compare_crops.py` (normalized crop + ink-band coordinate table). Comparison crops establish positional correspondence only, not mathematical correctness.
- **Handwritten manuscripts**: read [handwritten-notes-retypeset.md](references/handwritten-notes-retypeset.md#手写原稿细读与双向校勘) — inspect the full page for placement first, then read faint ink, insertions, tricky scripts, and cross-page continuations via overlapping strips, separating visible strokes, candidate readings, and mathematical justification.

---

## 3. Illustrations & Commutative Diagrams

### Ordinary mathematical illustrations (vector-PDF first)
For curves, surfaces, vector fields, coordinate grids, orientations, and multi-panel figures, follow the shared [illustrations.md](../mathtranslation/references/illustrations.md) and [figure-audit.md](../mathtranslation/references/figure-audit.md):
- Build independent source and compiled-target figure inventories and a per-figure ledger (physical page/bbox, figure number, panels, labels, arrows/orientations, source asset, final PDF page, verification evidence). Equal counts or matching filenames never rule out figure swaps.
- Use `scripts/figure_page_pair_review.py` (passing actual placement `id,pdf_page` manifest) for full-page navigation pairs, and `scripts/figure_size_review.py` for final-PDF placement measurements and readability candidates (both organize manual inspection; neither certifies correctness or legibility).
- **Vector preservation & cropping**: preserve sound source vectors as cropped PDF; **400-DPI raster PNG is never lossless vector reuse**. Always enable `clip` in `\includegraphics` for cropped PDFs and verify on the final book page that no out-of-box paths/text leak through. Automatic bounding boxes are candidates only — visually inspect the full source page, cropped asset, and final book page.
- **Native TikZ / PGFPlots redraws**: list every visible mathematical fact before redrawing (coordinate/curve intersections, vector endpoints, level-set counts/values, orientations, boundary symbols, occlusions); never simplify complex surfaces/fields into schematic sketches for aesthetics.
- **Sizing & wrapping**: choose relative `\linewidth` from final label legibility, aspect ratio, and available page space (no universal width min/max); enlarge or cleanly reflow independent panels (preserving order, shared scale, connecting arrows, captions, and links) rather than shrinking labels unreadable. Never infer `wrapfigure` stability from one simple page — test with the real class, fonts, captions, and adjacent displays, theorems, lists, headings, and page breaks.

### Commutative & arrow-and-node diagrams
Follow [latex-array-diagram-audit](../latex-array-diagram-audit/SKILL.md) (plus [review-workflow.md](../latex-array-diagram-audit/references/review-workflow.md), [reusable-tools.md](../latex-array-diagram-audit/references/reusable-tools.md), [no-vision-verification.md](../latex-array-diagram-audit/references/no-vision-verification.md), and [continuous-review.md](../latex-array-diagram-audit/references/continuous-review.md#同族缺陷与碰撞修复)):
- Prefer `tikzcd` for arrow-and-node diagrams; confirmed rectangular lattice/perspective diagrams may use native TikZ; do not mechanically rewrite ordinary matrices/tables.
- In generator-driven projects, target exact repairs (`apply_exact_repairs.py`) at the generator, then reassemble and rebuild; freeze the PDF for read-only readers and integrate edits serially.
- When same-family defects appear, verify every instance against the source instead of blind bulk replacement; preserve project encoding, BOM, and EOL during scripted edits.
- If the companion skill is unavailable, still build independent source/target node and edge tables across the full compiled chain (including `array`/`aligned`/`matrix`/`CD`/`xymatrix` and macros), verify endpoints, heads/hooks/shafts, subscripts, and zero/omission rows, and never certify visual fidelity from compilation or OCR alone.

---

## 4. Track-Specific Pitfalls & Architecture Rules

### High-frequency core pitfalls ([references/pitfalls.md](references/pitfalls.md))
- **Dual-layer PDF trap**: `HiddenHorzOCR` produces corrupted text (`Jf` for $\mathscr{H}$, `&i(` for $\mathscr{B}$); render pages with `get_pixmap` for visual confirmation.
- **Shared equation counter (GTM)**: numbered displays use `gtmeq` (steps `gtmitem`); unnumbered displays use `equation\notag` / `\[...\]` (bare `equation` drifts into chapter numbers).
- **Per-chapter `Claim` numbering**: verify per chapter whether `claim` is numbered or unnumbered (`claim*`).
- **Do not wrap bare prose in theorem/remark environments**: wrapping a bare paragraph steals a counter increment and shifts every subsequent number.
- **Cross-reference pitfalls A–E & 7-pass completion ([references/crossref.md](references/crossref.md))**: normalize labels (`kind:c.s.i`), add `sec:`/`exercise:` labels, convert cross-chapter -> intra-chapter parenthesized -> intra-chapter bare references pass by pass, and run `scripts/audit_label_numbers.py` to catch omitted statements or counter drift. Watch `\gtmtarget` placement before `\item`, two exercise-block styles, regex `\\S` accidents, stale `.aux` false errors, and zero-padded chapter numbers.

### Chapter-prefixed pagination (`\chapcode`, Serre — [references/chapcode-retypeset.md](references/chapcode-retypeset.md))
- `\pagestyle{empty}` leakage from title pages strips running heads and folios from the whole book — explicitly restore `\pagestyle{fancy}` inside every header macro (`\chapterhead`, `\fmhead`, bibliography, index), not only `\thispagestyle`.
- Separate page formatting from counters: rebuild `\thepage` and `\theHpage` (equal to printed folio) after every `\pagenumbering` call; advance `\fmhead[folio#]` monotonically only (`>` current value).
- Use manual-number + hidden-anchor statement environments (`\begin{stmt}{LEMMA}{3}`), lock `biblatex` order via `sortkey`, terminate the last key inside `\addtocategory` with `%` (a trailing newline creates a trailing space in `.aux` and silently drops the last entry of every category), and link TOC entries via `\hyperref[<item-label>]` with `\hyperlink{page.<folio>}` fallback.

### Single-volume bare-numbered monographs (Samuel — [references/samuel-style-retypeset.md](references/samuel-style-retypeset.md))
- Statement wrappers must unconditionally call `\refstepcounter` (optional name argument prints only the title).
- Never force page-by-page matching; invoke monotonic `\folio{n}` only at chapter/Supplement/Exercises/Bib/Index starts.
- Exclude external-book chapter citations (`[1], Algèbre, Chapter VI`, `Chapter V of [9]`) before linking; anchor bibliography entries with `\item[\textbf{[n]}] \phantomsection\label{bib:n}` and link via `\hyperref[bib:n]{[n]}`; reset chapter exercise counters (`exer:c.n`, Review Problems prefixed `R`); anchor list items `(1)(2)` via `\item\label{...}` and cite `\hyperref[...]{(1)}`.
- Always use `lualatex`/`xelatex` when the class loads `fontspec` (stale `latexmk` `.fdb` can mistakenly invoke `pdflatex`).

### CJK (`xeCJK`) books ([references/cjk-retypeset.md](references/cjk-retypeset.md))
- Replace failing TikZ `plot[domain=...]` with `plot[smooth] coordinates{...}` precomputed via `scripts/gen_tikz_curve.py`.
- Add a fallback CJK family (e.g., `\newCJKfontfamily\zmbhan{SimSun}`) for glyphs missing from Fandol (`Missing character`).
- Fix 2–3 pt pure-CJK overfulls locally via `\begingroup\xeCJKsetup{CJKglue={\hskip 0pt plus 1pt}}...\endgroup` (after diagnosing with `\tracingparagraphs`).
- Backfill `\extref{...}` placeholders in the generator source once target chapters land; distinguish benign events (`xelatex` transient memory exhaustion, intentional `\cleardoublepage` parity blank pages) from real OCR cross-page exercise truncations.

### OCR math-font restoration (Deligne — [references/math-font-retypeset.md](references/math-font-retypeset.md))
- Restore single-letter upright wrappers (`\mathrm{X}`, `\text{X}`, `\mathbf{X}`, `\hbox{X}`) for ordinary variables back to math italic in the shared inline/display converter; protect semantic alphabets (`\mathbb`, `\mathcal`, `\mathfrak`), multi-letter `\operatorname`, and descriptive subscripts (`PROTECTED`).
- Adjudicate true upright exceptions (e.g., `\mathop{\mathrm{c}\ell}`, part labels `(\mathrm{V}.x.y)`) into a project allowlist and regress with `scripts/audit_math_fonts.py <src> --allow <list> --strict`.
- Capture inline and display glyph crops per part with `scripts/sample_math_glyphs.py` bound to final PDF SHA-256 and physical page numbers.

### Display-math paragraph continuity
- Keep same-paragraph lead-in prose, display math, and continuation prose separated only by single source newlines (no blank lines from OCR); attach list-opening displays directly after `\item`; preserve genuine paragraph breaks per the source.
- Run `scripts/audit_display_paragraphs.py <tex-or-dir>` and verify every candidate against the source and final PDF (spacing before displays, continuation indentation, list-marker gap, cross-page flow). Re-verify TOC/bookmarks/index links if pagination changes.

### Bounded parallelism, narrow AMS & recalled exams
- **Bounded subagents & page-level OCR**: see [references/parallel-retypeset.md](references/parallel-retypeset.md) for file ownership, interruption handoffs, proposal deduplication, PDF-hash-bound sign-off, and Ahlfors-calibrated edge cases (cross-page paragraph moves, per-part folio restarts, multi-figure blocks, cross-page footnotes).
- **Narrow-column / left-numbered AMS**: see [references/narrow-ams-retypeset.md](references/narrow-ams-retypeset.md) and `scripts/audit_log_4pass.py`.
- **Chinese recalled exams**: see [references/recalled-exams.md](references/recalled-exams.md) — separate OCR errors from original exam errors, check stripped headers/footers for question numbers, and never report first-pass triage as full proof verification.

---

<a id="索引专项审阅与回归"></a>

## 5. Index Preparation, Audit & Regression

- **Prepare during re-typesetting**: build the source index inventory once at kickoff, assign entries to chapters, add index markers while transcribing definitions/discussions/exercises/footnotes using stable source keys, and resolve cross-chapter `see/see also` at integration ([parallel-retypeset.md](references/parallel-retypeset.md#index-during-retypeset)).
- **Set review depth upfront**: standard whole-book reviews batch-audit index structure, missing-entry candidates, visible page numbers, and PDF links across the entire index, plus targeted semantic sampling (prioritizing omissions, wrong pages, homonym collisions, chapter-start link clusters, symbol indices, Roman/chapter folios, page ranges, footnotes, bold definitions, and `see/see also`). Full entry-by-entry semantic verification runs when explicitly requested or when grouped defects expand scope.
- **Batch-check first, inspect hard cases on page images**: register each entry by `(index, path, locator)` once; compare source inventory, TeX markers, `.idx`/`.ind`, and final PDF visible pages/links from the same build. Track all batches in one unified ledger (count unique records, never sum historical batch totals; keep reviewed / repaired / final-PDF-verified states separate).
- **Shared tools & closure**: follow [index-audit.md](../mathtranslation/references/index-audit.md) and [index-review-ledger.md](../mathtranslation/references/index-review-ledger.md#final-evidence). Compare inventories with `python scripts/compare_index_ledgers.py source.tsv target.tsv` (resolve `source_only` and `target_only` first, then inspect `paired` candidates; `paired` indicates key match only, not semantic or link correctness). Reuse `../mathtranslation/scripts/index_records.py`, `audit_related_indexes.py`, and the final PDF link batch command in [index-review-ledger.md](../mathtranslation/references/index-review-ledger.md#索引链接批查工具).

---

## 6. Final Verification Gates & Companion Audit Skills

Complete [references/verification.md](references/verification.md) — including the mandatory three-part body check ([references/verification.md#body-review](references/verification.md#body-review): internal references, Chinese punctuation, multi-line display alignment) — and run the track-specific hard gates before delivery:

- **Multi-pass build & log gate**: `python scripts/audit_log_4pass.py main.tex` (auto-runs `biber` only when `.bcf` exists; supports `--index makeindex|texindy`, `--allow-overfull`, `--audit-only`; checks both `^!` and `file:line:` errors, missing characters, duplicate labels, undefined refs/cites, dead hyperref destinations, and rerun warnings).
- **Label-to-rendered-number consistency**: `python scripts/audit_label_numbers.py main.aux` (pass `--roman-as-is` for Roman chapter prefixes) — exits non-zero on any omitted item or counter drift.
- **Internal links, bare refs & link color**: `scripts/audit_internal_links.py --aux main.aux --root .` (checks `\ref`/`\eqref`/`\pageref`/`\autoref`/`\cref`/`\Cref`/`\hyperref`, ignores comments and `#1`), `scripts/audit_bare_xrefs.py`, and `scripts/check_link_color.py main.pdf --expect 0,0,178` (pixel-samples Link rectangles; source `colorlinks` is not proof).
- **CJK book final gate**: `python scripts/verify_cjk_book.py main.pdf --log main.log --bib-page N` (asserts 0 `??` in PDF text layer, bookmarks present, backfilled refs resolved, bibliography populated, 0 `Missing character`).
- **Chapter-prefixed book gate**: `python scripts/dump_page_heads.py main.pdf --check-toc-links` (verifies running heads/folios on every page and all TOC `page.*` targets).
- **Punctuation normalization pass**: `python scripts/unify_punct_halfwidth.py <files> --report` -> `--apply --backup-dir <dir>` (maps Chinese curly quotes to TeX `` ``...'' ``, protects verbatim/comments including `\\%`, preserves single BOM and EOL).

**Companion audit skills (invoke when specialized defects arise):**
- `latex-eq-numbering-audit` — equation numbering parity vs. original book
- `latex-display-layout-audit` — over-wrapped displays and fake alignments
- `latex-footnote-fidelity-audit` — verifying every OCR footnote reaches the PDF
- `latex-ocr-math-defect-audit` — silently mangled OCR mathematics
- [latex-array-diagram-audit](../latex-array-diagram-audit/SKILL.md) — legacy diagram inventory, edge-by-edge fidelity, and no-vision workflow
- `latex-bookmark-anchor-audit` — PDF bookmark and TOC hyperlink anchors
- [mathtranslation](../mathtranslation/SKILL.md) — Chinese translation workflow and `xelatex + biber + texindy` verification

---

## 7. Bundled Resources

### References (`references/`)
- `references/discipline.md` — document classes, counter cheat sheet, page mapping, bibliography layout parameters.
- `references/pitfalls.md` — Western book pitfalls (dual-layer OCR, shared equation counters, per-chapter Claim, bare paragraphs, overfull, cross-ref A–E).
- `references/cjk-retypeset.md` — CJK (`xeCJK` + Fandol) track (TikZ coordinates, missing-glyph fallback, `CJKglue`, label crowding, `\extref` backfill, biber).
- `references/chapcode-retypeset.md` — chapter-prefixed pagination track (`\chapcode`, `\pagestyle{empty}` leakage, 4 running-head styles, manual numbering, `biblatex` sortkey, TOC links).
- `references/samuel-style-retypeset.md` — single-volume bare-numbered track (per-keyword counters, monotonic `\folio`, section-range headers, external-citation exclusions, `bib:n`/`exer:` anchors, pixel link-color checks).
- `references/math-font-retypeset.md` — OCR math-font restoration track (shared converter, semantic upright protection, allowlist regression, glyph-crop ledger).
- `references/handwritten-notes-retypeset.md` — handwritten notes track (false-encrypted PDF, crushed handwritten diagrams, strip reading, notation unification).
- `references/narrow-ams-retypeset.md` — narrow-column and left-numbered AMS monograph case study.
- `references/recalled-exams.md` — Chinese recalled exam collection track (separating OCR vs. source errors, header question numbers, triage vs. proof status).
- `references/crossref.md` — 7-pass cross-reference completion, exercise-label rebuild algorithm, bare-number linking, and intentional plain-text list.
- `references/content-audit.md` — sentence-/formula-level content audit workflow and Conway GTM 11/96 post-mortem.
- `references/page-evidence-review.md` — page-level visual evidence capture and final-PDF revision verification.
- `references/evidence-comparison.md` — source-vs-retypeset comparison exhibits for scan-only PDFs.
- `references/parallel-retypeset.md` — bounded parallel subagents, source-mapping ledger, page-level OCR source handling, and Ahlfors edge cases.
- `references/verification.md` — build commands, final acceptance gates, `#body-review` three-part check, and encoding/EOL verification.

### Scripts (`scripts/`) & Tests (`tests/`)
- `scripts/audit_log_4pass.py` — multi-pass XeLaTeX (+ optional Biber / index) runner and comprehensive log auditor.
- `scripts/audit_label_numbers.py` — compares label-encoded numbers against `.aux` rendered numbers (supports `--roman-as-is`).
- `scripts/audit_internal_links.py` — verifies `\ref`/`\eqref`/`\pageref`/`\autoref`/`\cref`/`\Cref`/`\hyperref` targets against `main.aux` (comment- and macro-safe).
- `scripts/audit_bare_xrefs.py` — enumerates remaining bare references (`STMT`/`PAREN`/`FORM`/`BIB`/`EXERC`) after masking linked text and math.
- `scripts/audit_text_refs.py` — read-only scanner for unlinked keyword references (`Theorem X.Y`, etc.).
- `scripts/audit_display_paragraphs.py` — scans blank lines at display-math and `\item` boundaries for editorial review.
- `scripts/audit_math_fonts.py` — lists single-letter upright wrappers with allowlist and `--strict` regression (semantic alphabets `PROTECTED`).
- `scripts/unify_punct_halfwidth.py` — full-width -> half-width punctuation & TeX ligature quote normalizer (`--report` / `--apply`, BOM/EOL/comment-safe).
- `scripts/rebuild_exercise_labels.py` — safe `exercise:c.s.i` label rebuilder (default dry-run).
- `scripts/verify_cjk_book.py` — whole-book CJK PDF/log hard-gate verifier (`??`, bookmarks, backfilled refs, bibliography, `Missing character`).
- `scripts/dump_page_heads.py` — running-head, folio, and `--check-toc-links` verifier for chapter-prefixed books.
- `scripts/check_link_color.py` — PDF Link-rectangle pixel sampler asserting rendered link RGB color (default `0,0,178`).
- `scripts/gen_tikz_curve.py` — precomputes parametric/Cartesian/polar curves as `plot[smooth] coordinates{...}` for `xeCJK` TikZ.
- `scripts/render_page_evidence.py` — exports full physical pages, high-DPI crops, and SHA-256 evidence manifests.
- `scripts/pair_page_by_text.py` — monotonic OCR-text DP page pairing for scan-only PDFs (`pairs.json`).
- `scripts/make_compare_crops.py` — normalized side-by-side content crops with ink-band coordinates.
- `scripts/figure_page_pair_review.py` — full-page source/target figure navigation report (shared with `mathtranslation`).
- `scripts/figure_size_review.py` — final-PDF figure size measurements and readability candidates (shared with `mathtranslation`).
- `scripts/sample_math_glyphs.py` — renders inline/display math glyph crops and hash-bound evidence ledgers.
- `scripts/compare_index_ledgers.py` — diffs source vs. target `(index, path, locator)` index TSV ledgers.
- `tests/test_scripts.py` — regression unit tests for the core auditing and normalization scripts.
