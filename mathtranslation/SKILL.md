---
name: mathtranslation
description: >-
  Translate mathematical books, papers, notes, and existing LaTeX projects into rigorous Chinese LaTeX,
  design a Chinese template from the original book's typography and numbering (按原书样式设计模板), review/repair
  an existing translation, compile and visually verify the result (XeLaTeX, project bibliography and
  index tools), convert hard-coded references into clickable cross-references, and migrate a translation
  from the old mathtranslation template onto mathtranslation.cls v3.3. Use when source fidelity,
  mathematical correctness, terminology consistency, cross-references, citations, compilation, and
  PDF-level proofreading matter. Do not use for ordinary non-mathematical translation.
---

# MathTranslation

Translate or audit mathematical Chinese LaTeX. For translation plus reconstruction, use
[latex-book-retypeset](../latex-book-retypeset/SKILL.md) for source mapping and layout evidence. For an existing translation,
start with the actual draft and its review records. For a template-only request, deliver the class or style, build instructions,
specimen and recorded differences.

## Start with the request

1. On first project use, compare the installed skill and required companions with the default branch of [agent-skills](https://github.com/VesperaZephyr/agent-skills). Record the commit or the failed check. Preserve local changes and continue offline if needed.
2. Identify the edition, project instructions, entry file, generator, fonts, assets and existing glossary. Freeze a baseline before changing a working edition. Edit the generator when it owns the compiled sources. Preserve encoding, line endings, macros, labels, citation keys and build interface.
3. The designated published pages govern content and printed numbering. Source TeX helps recover markup. OCR locates passages. If
   the pages are unavailable, state the limit. Preserve suspected misprints and record evidence from the full page and neighbors.
   Document any correction authorized by the user or supported by reliable errata. Never supply missing mathematics silently.
4. Choose the presentation once. Follow the user's template and requested adaptations. Otherwise preserve existing projects. For
   an original-style request, use [source-style.md](references/source-style.md) to measure representative pages, model numbering
   and proof Chinese reflow. For a new MathTranslations book, copy `assets/template-v3.3/`, or use the supplied version after
   checking its interface. Use the legacy single-file template only on request. Edit project copies only. For hybrid designs,
   change only the requested features.

For a new book, follow [source intake](references/source-intake.md) before trial typesetting. Reuse existing inventories. Run
scripts/source_intake.py once for the available PDF with zero, one or both supported OCR sources. Mention optional OCR once if
useful and continue without it. Prepare page, figure, index and citation mappings early. Classify OCR arrays by meaning and use
[source diagram reading](references/source-diagrams.md) for ambiguous diagrams.
For source-bearing non-arrow illustrations as well, independently inventory every panel and extract semantic facts from the original page before drawing; inspect the *rendered* replacement (not its intended code) for geometry, topology, direction, label associations, units/data, panel identity and surrounding mathematical meaning. Compare the crops at the same DPI, repair semantic errors before layout, and use a verified original vector or high-resolution source crop if faithful redraw is not achievable. When installed, reuse [exam-passing figure fidelity gate](../exam-passing/references/figure_fidelity.md) and its figure_fidelity_audit.py for coverage, evidence digests and fact mismatches, and tex-tikz-math figure_clearance.py for collision screening. Pixel resemblance and clean compilation alone do not certify fidelity. Existing project-specific stricter figure/crop rules still apply.


## Task references

Read the relevant rows before working. Consult long glossaries by term.

| Task | Required references | Scripts / assets |
|---|---|---|
| Project scope, build acceptance, reference plans and resumable review | [project-workflow.md](references/project-workflow.md) | `scripts/book_project.py`, `scripts/book_build.py` |
| 原书版式 / custom Chinese book template | [source-style.md](references/source-style.md), [workflow.md](references/workflow.md) | `scripts/sample_book_style.py`, `assets/source-style/` |
| New project / chapter staging | [workflow.md](references/workflow.md), [mathtranslations-template.md](references/mathtranslations-template.md) | `assets/template-v3.3/` (MathTranslations only), `assets/mathtranslations-translation-template.tex` (legacy reference) |
| Terminology & anti-calque prose | [2026-12-23 bilingual lookup](references/terminology-guide.md), [confirmed-terminology.md](references/confirmed-terminology.md), [terminology-exceptions.md](references/terminology-exceptions.md), [math-prose-pitfalls.md](references/math-prose-pitfalls.md) | `scripts/terminology.py` (lookup and sources), `scripts/audit_latex.py` (calques) |
| French mathematical sources | [french-mathematics.md](references/french-mathematics.md), [french-calibration.json](references/french-calibration.json) | For numbered French/Chinese PDF pairs run scripts/audit_french_units.py as described in the French reference. Check printed units separately from sentence fidelity. |
| Independent review & forensic audit | [independent-review.md](references/independent-review.md), [forensic-review.md](references/forensic-review.md), [fidelity-patterns.md](references/fidelity-patterns.md), [overbar-review.md](references/overbar-review.md) | `scripts/inventory_overbars.py` |
| Review ledger | [batch import](references/batch-review-import.md) | `scripts/review_ledger.py`, `scripts/import_review_units.py` |
| Source omissions / suspected typos | [page-evidence-review.md](../latex-book-retypeset/references/page-evidence-review.md) | `../latex-book-retypeset/scripts/render_page_evidence.py` |
| Commutative / arrow-and-node diagrams | [diagram audit](../latex-array-diagram-audit/SKILL.md), [workflow](../latex-array-diagram-audit/references/review-workflow.md), [tools](../latex-array-diagram-audit/references/reusable-tools.md) | Companion `inventory_diagrams.py`, `apply_exact_repairs.py`, `compare_pdf_pages.py` |
| Panel, matrix and arrow evidence | [geometry checks](../latex-array-diagram-audit/references/no-vision-verification.md), [continuous review](../latex-array-diagram-audit/references/continuous-review.md#同族缺陷与碰撞修复) | Companion `check_matrix_shapes.py`, `check_matrix_fences.py`, `check_diagram_panels.py` |
| Translation diagram style | [diagram practice](references/diagram-practice.md) | Check labels and conventions against the source. |
| Mathematical illustrations & figure audits | [illustrations.md](references/illustrations.md), [figure-capture.md](references/figure-capture.md), [screenshot-audit.md](references/screenshot-audit.md), [figure-audit.md](references/figure-audit.md) | `scripts/capture_pdf_region.py`, `scripts/figure_page_pair_review.py`, `scripts/figure_size_review.py` |
| Explicit equation tags, narrow measures and Japanese books | [Analysis books](references/analysis-books.md) | scripts/review_explicit_tags.py plus audit_latex.py --analysis-layout --source-lang ja (Japanese only) |
| TeX style, display spacing, alignment & PDF line-break punctuation | [latex-quality.md](references/latex-quality.md) (`#display-paragraph-spacing`, `#display-alignment-and-acceptance`, `#chinese-typesetting`, `#line-start-and-line-end-punctuation-prohibition`) | `scripts/audit_latex.py --strict` (add `--profile mathtranslations` only for MathTranslations), `scripts/audit_line_punctuation.py` |
| Build & visual verification | [build-verify.md](references/build-verify.md) | `scripts/build_and_check.py` |
| Bare-ref inventory & link conversion | [hardref.md](references/hardref.md), [hardref-completeness.md](references/hardref-completeness.md) | `scripts/audit_bare_references.py`, `scripts/audit_translation_xrefs.py`, `scripts/convert_hardrefs.py`, `scripts/convert_bare_refs.py` |
| Book-wide terminology & index audits | [terminology-review.md](references/terminology-review.md), [index-audit.md](references/index-audit.md), [index-review-ledger.md](references/index-review-ledger.md) | `scripts/audit_related_indexes.py`, `scripts/index_review_ledger.py`, `scripts/index_records.py`, `scripts/audit_index_pdf_links.py` |
| Legacy template -> `cls` v3.3 upgrade | [cls-v33-upgrade.md](references/cls-v33-upgrade.md) | `assets/template-v3.3/mathtranslation.cls` |
| Pre-delivery final sign-off | [review-checklist.md](references/review-checklist.md) | `scripts/audit_latex.py`, `scripts/build_and_check.py` |

For custom chapter loaders, existing link macros, missing OCR blocks or stale release counts, use [input and link verification](references/input-link-verification.md). Run scripts/check_pdf_link_snapshot.py on books with named destinations. Report scanned files separately from findings.

## Translate and check meaning

- Before drafting and during prose review, read [math-prose-pitfalls.md](references/math-prose-pitfalls.md). Preserve quantifiers, implications, uniqueness, hypotheses, proof structure and notation. Translate the role of a phrase in its argument. For French use the French references in the table.
- Use [terminology-guide.md](references/terminology-guide.md) and `python scripts/terminology.py "term" --sources`. Record the
  matched definition, domain, sense ID and selected Chinese in the project glossary. The bilingual table and JSON describe the
  same senses. Read [variants](references/terminology-crosswalk.md) in context.
- Apply explicit user instructions, then documented project choices. For the same sense follow the confirmed Banana Space
  convention on school conflicts. Check additional senses against the bilingual sources. Examine exception reasons before
  adopting any candidate. Keep unresolved choices open. Frequency and aliases alone never settle a term.
- Keep foreign surnames in base Latin form in mathematical names (`Abel 群`, `Noether 环`, `Lie 代数`). Retain Chinese surnames,
  established idioms, biographical conventions and exact original-language citations as detailed in
  [naming boundaries](references/terminology-exceptions.md). Choose 型 or 形式 consistently for algebraic forms. Differential and
  modular forms use 形式.

## Typeset and link

- Enable hyperref bookmarksnumbered=true for numbered book templates. Verify visible chapter and section numbers in the final PDF outline.

- For source-style editions, verify actual chapter openings, **measured heading-to-body size ratios** (set via explicit `\fontsize`, not guessed `\large`/`\Large`), running heads, figures and dense derivations against same-scale page
  pairs before expanding the trial. Follow [source-style validation](references/source-style.md#paired-proof). Preserve panel
  order and cross-check all position words after figure changes. In Chinese (`xeCJK`/`ctex`) theorem styles, use an upright CJK-only font switch (`\normalfont\kaishu` / `\theoremfont`), never `\theoremstyle{plain}` or `\itshape`, so half-width punctuation (`:` `;` `(` `)`) never slants next to upright KaiTi glyphs.
- For long displays check [unnecessary breaks](references/latex-quality.md#width-probe) using scripts/probe_display_widths.py in a trusted scratch build. Align by mathematical step and measure the local line width before joining.
- Use native TeX and semantic environments. Preserve genuine paragraph breaks, unordered prose, lists, notes and unnumbered
  displays. Keep a continuing display adjacent to its prose or `\item`. Align derivations by principal relations. Use `enumerate`
  for ordered lists. Default to half-width Chinese prose punctuation and TeX quote ligatures unless the project or user specifies
  otherwise.
- For every template use the [display review ledger](references/latex-quality.md#display-review-ledger) for a full layout review. Keep compile results, visual checks and meaning-sensitive notation checks separate.
- **First-introduction bilingual terms & terminology index (all templates)**: Across *every* Chinese math translation project (including source-style and custom templates, not only `MathTranslations`), mark each term's first formal introduction as `中文术语(English term)` (Chinese may be bolded, English parenthetical stays upright; subsequent occurrences normally use Chinese only) and generate the terminology index from that same single bilingual record (the three-argument `\newterm{stable-key}{中文术语}{English term}` semantic interface may be adopted on any template with independent visual styling). Always verify that `\newterm` emits `#2` in body prose and has no duplicate keys across chapters; verify longest index entries keep leader-dot/whitespace clearance before their page numbers. Never treat chapter titles, forward teasers, running heads, or TOC as definitions; distinguish senses (one first-intro per sense, source wording governs over glossary candidates, never merge homographs blindly). Preserve source-replicated English index entries (with mapped clickable Chinese-edition page numbers verified against actual PDF page labels) rather than replacing them with the Chinese terminology index.
- Only for MathTranslations use its cover credits, bibliography and class-specific styling. Follow [template contract](references/mathtranslations-template.md) for `\newterm`, `\printterminology` and class-loaded biblatex. For v3.3 enable `ShowCompileDate=true`. LWW/AJbook covers use a build date. Migrate only when requested, checking counters and PDF anchors against the baseline.
- For ordinary figures preserve clean vectors as cropped PDF with clipping, or redraw with TikZ/PGFPlots when necessary. Keep
  raster limitations explicit. Preserve the original caption status. In numbered floats use `\centering` and `\caption` before
  `\label`. Check legibility, panel order and placement in the final page context. For node-and-arrow diagrams use `tikzcd`, with
  native TikZ for geometry that requires it. Follow [diagram-practice.md](references/diagram-practice.md) even without the
  companion skill. Inventory legacy environments and macros, classify ordinary matrices separately, and compare independent
  source and target node/edge lists.
- Link resolvable internal references without changing visible text. Preserve external locators. Use the reviewed plan in
  [project-workflow.md](references/project-workflow.md) for named and bare conversions. Confirm scope, printed AUX field, object
  type and unique destination before approving a row. Add stable technical labels to real targets as needed. For a manually
  printed number without a suitable counter, use a unique explicit target and preserve the printed text. Rebuild before another
  plan.
- During drafting map source locators to Chinese wording and intended targets, including indirect references. Reconcile both directions using the [translation coverage ledger](references/hardref-completeness.md#translation-coverage). Include inputs with no candidates. Keep conversion approvals separate.
- For inline matrices, arrow labels, braids, homotopies and multi-panel diagrams follow [matrix and panel review](references/diagram-practice.md#matrix-and-panel-review). Record source evidence before drawing. Recheck final Chinese labels and links after reflow.

- After source scale matching, use scripts/figure_readability.py for label readability. Inspect outlined labels manually and record justified enlargements. Avoid uniform scaling.

## Review and deliver

1. Reconcile prior coverage. For independent review isolate the reviewer from translator reasoning, inventory the source first,
   then inspect the frozen draft. For an existing draft use reviewers only. Use disjoint outputs, integrate serially and report
   self-review honestly when isolation is unavailable. Apply [independent-review.md](references/independent-review.md) and
   [forensic-review.md](references/forensic-review.md) to the requested depth.
2. Keep three passes distinct. Check Chinese and terminology, then mathematical and structural correspondence in both directions,
   then rendered layout and navigation. Track related index entries and verify the affected terms in the final text. For full
   index review follow [index-review-ledger.md](references/index-review-ledger.md#final-evidence).
3. For full review regenerate the reference inventory after edits and verify the adjudicated CSV with `--check`. Inspect actual
   PDF link regions, matrix clearances, signed diagonals and directed panel edges. Record any missing tools or unverifiable
   regions explicitly. Follow [project-workflow.md](references/project-workflow.md) for active inputs, recorder and AUX coverage,
   evidence freshness and handoff. Use the project's actual build, including `bash tools/build.sh full` for the unmodified
   bundled v3.3 starter. For compatible XeLaTeX projects use `python scripts/build_and_check.py PROJECT --verify-pdf` with the
   required backends. Run `python scripts/audit_latex.py PROJECT --entry main.tex --strict`, adjusting the entry and adding
   `--profile mathtranslations` only for that interface. Require successful steps, resolved references and citations, no missing
   glyphs, duplicate labels, broken destinations or new overflows. Investigate rerun warnings. After the final font or terminology edit stabilizes, run `python scripts/audit_line_punctuation.py FINAL.pdf` to verify zero unresolved line-initial closing punctuation or line-final opening punctuation in prose (keeping half-width punctuation intact).
4. Complete [review-checklist.md](references/review-checklist.md). Inspect final numbers, actual link destinations, changed pages
   and neighbors, cover, contents, index and last page where applicable. For ledger closure use
   `report --require-complete --output HANDOFF.md`. Record direct visual coverage separately from text extraction and automated
   checks.
5. Report the source edition, presentation authority, exact scope reviewed, repaired and verified, commands and outcomes, final PDF path, page count and hash, outstanding issues and intentional source deferrals. For partial work report only the checks performed.

## Shared tools and regression checks

`mathtranslation` maintains the following files. `latex-book-retypeset` ships
identical copies for independent use. Edit the master first, synchronize the
copies and run the suite digest check plus both test directories.

- `scripts/book_project.py` resolves inputs, wrappers and recorder evidence.
  Set input argument positions and required files in `book-audit.json`.
  Existing `mathtranslation-audit.json` takes precedence.
- `scripts/book_build.py` uses `scripts/box_report.py` for box locations.
  Choose `--bib auto|biber|bibtex|none`. Auto checks the first pass's BCF and main AUX.
  Read the final job log and `_build_report.txt` together. Logs and baselines
  accept UTF-8 and BOM-marked UTF-16. Overfull boxes fail by default.
  Severe vertical underfill (badness 10000) fails even with an overflow waiver.
- `scripts/figure_page_pair_review.py` accepts repeatable `--pair SRC DST` for
  physical page pairs at common scale. `scripts/figure_size_review.py` keeps
  the CSV measurement mode. Use `--source ORIGINAL --book FINAL` to verify crops
  against placements and optionally `--fls RECORDER` to reconcile current assets.
- `scripts/source_intake.py` requires PDF evidence when OCR blocks are absent.
  A verified blank is recorded by physical page number.
- Shared checks live in `tests/test_source_intake.py` and `tests/test_shared_contract.py`.
  Standalone copies of `references/project-workflow.md` and `references/source-intake.md`
  follow the same ownership rule.

The master of `references/source-diagrams.md` is in `latex-array-diagram-audit`.
Synchronize its standalone copies in `mathtranslation` and `latex-book-retypeset`
and check all three digests together.

For terminology provenance consult [math_terminology_glossary_20261223.md](references/math_terminology_glossary_20261223.md),
the matching `references/math_terminology_glossary_20261223.json` data, and the compiled
[bibliography_complete_20261223.md](references/bibliography_complete_20261223.md).
Use `scripts/reference_plan.py` for reviewed link plans, `scripts/display_review.py`
for display inventories and `scripts/analysis_review.py` for analysis-specific checks.
Use [Windows notes](references/windows-build-notes.md) for environment troubleshooting.
