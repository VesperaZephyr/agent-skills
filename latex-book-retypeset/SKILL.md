---
name: latex-book-retypeset
description: High-fidelity re-typesetting of scanned or PDF mathematical monographs into compilable, searchable, hyperlinked LaTeX, and sentence-/formula-level auditing of existing re-typeset drafts against the original book. Supports Springer GTM shared-counter books, CJK (xeCJK) monographs, chapter-prefixed pagination (Serre), single-volume bare-numbered monographs (Samuel), handwritten notes, narrow-column AMS books, and recalled exam collections. Pair with mathtranslation for translation+retypesetting; use mathtranslation alone for pure translation.
metadata:
  agent_created: true
---

# LaTeX Book Re-typeset

Reconstruct mathematical books or audit existing drafts against the designated source. Pair with [mathtranslation](../mathtranslation/SKILL.md) for Chinese translation, terminology and prose. For mixed work, apply the user's chosen template to presentation and the source edition to content and numbering.

## Establish the baseline

- On first project use compare this skill and needed companions with the default branch of [agent-skills](https://github.com/VesperaZephyr/agent-skills). Record the commit or failed check. Preserve local changes and proceed offline if necessary.
- Inventory the edition, errata, source PDF hash, page segments, project entry, actual build, fonts, assets and generator. Freeze the prior proof. Map physical pages to printed folios separately across restarts and scan gaps. Start a source-unit to TeX or generator ledger, refining to sentences and formulas for detailed audits.
- Read published page images for content, symbols and visible numbering. Use OCR only to locate passages. For uncertain readings or possible misprints, inspect neighbors and save full-page and high-resolution crop evidence. Preserve the reading and log uncertainty unless a documented correction is authorized or established by reliable errata.
- Change the generator when it owns the output, otherwise change the compiled sources. Preserve project encoding, BOM and EOL. Keep shared integration serial and read-only review tied to a frozen PDF.

For a new book, follow [source intake](references/source-intake.md) before trial typesetting. Reuse existing inventories. Run scripts/source_intake.py once for the available PDF with zero, one or both supported OCR sources. Mention optional OCR once if useful and continue without it. Prepare page, figure, index and citation mappings early. Classify OCR arrays by meaning and use [source diagram reading](references/source-diagrams.md) for ambiguous diagrams.

## Task references

Read only the applicable tracks. Treat parameters and commands from named books as examples for that edition. If a companion is unavailable, perform equivalent checks locally and disclose limitations.

| Track / Task | Required References | Scripts |
|---|---|---|
| Project scope, build acceptance, reference plans and resumable review | [project-workflow.md](references/project-workflow.md) | `scripts/book_project.py`, `scripts/book_build.py` |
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

## Reconstruct the edition

1. Sample openings, facing pages, dense text, displays, exercises and back matter. Derive type, margins, heading levels, running heads, folios and counter resets from actual pages. Proof a representative range before expanding. Avoid forcing line or page breaks solely to match pagination.
2. Trace consecutive statements, numbered and unnumbered equations, chapter boundaries and appendices. Use shared counters only where observed. For independent bare numbers keep chapter and section in the destination identity. For hand-numbered material separate the printed value from the anchor. Check Claim and remark numbering by chapter. Preserve jumps, repeated visible numbers and ordinary prose.
3. Keep continued displays adjacent to the same paragraph and list-opening displays next to `\item`. Use unnumbered math for unnumbered originals. Align derivations by mathematical structure. Default to half-width punctuation and TeX quotes in Chinese prose unless instructed otherwise. Preserve semantic math alphabets and descriptive subscripts.
4. Add stable labels and link every resolvable internal reference without altering visible text. Exclude external citations. Follow [crossref.md](references/crossref.md) for staged completion. For automatic changes follow the reviewed plan in [project-workflow.md](references/project-workflow.md). Investigate ambiguous targets manually.
5. Inventory source and target figures independently. Preserve clean vector art as cropped PDF with clipping. For redraws record visible mathematical facts and use native TikZ or PGFPlots. Document raster limitations. Inspect the full source, cropped asset and final placement, including panels, orientation and label size.
6. For diagrams inventory all compiled environments and macros, separating matrices from arrow diagrams. Prefer `tikzcd` and use native TikZ for geometry that requires it. Compare independent node grids and directed edges, including hook sides, double heads, labels and empty rows. Check every instance of a repeated defect against its source before repair.

<a id="索引专项审阅与回归"></a>

## Index and content review

- Inventory the original index at kickoff. Use stable source keys, mark definitions and occurrences while transcribing, then resolve cross-chapter pointers. Track unique index, path and locator combinations. Compare source, TeX, generated index and final links from the same build. Key matches alone establish no semantic correspondence.
- Standard whole-book index review covers structure, omissions, visible locators and links throughout, with semantic sampling of high-risk entries. Expand to entry-by-entry verification when requested or when defect patterns warrant it. Close with [final evidence](../mathtranslation/references/index-review-ledger.md#final-evidence).
- For sentence/formula audits follow [content-audit.md](references/content-audit.md). Check source to draft for omissions and draft to source for insertions. Account for physical-page coverage in both PDFs. Use text pairing and crops for navigation only. Record unviewed details explicitly.

## Acceptance and handoff

- Follow [project-workflow.md](references/project-workflow.md) for actual input coverage, nested AUX files, snapshots and stale evidence. Respect the project build. For compatible XeLaTeX projects run `python scripts/audit_log_4pass.py main.tex --verify-pdf` with the required index backend. Require successful steps, no unresolved references or citations, missing glyphs, duplicate labels, broken destinations or new overflows. Investigate rerun warnings. Compare against a frozen baseline for pre-existing overflows.
- Run `audit_internal_links.py --aux main.aux --root . --entry main.tex` and `audit_label_numbers.py main.aux` where applicable. Check uncovered sources and unlabelled omissions separately. For CJK use `verify_cjk_book.py` with project-specific assertions. For prefixed folios specify expected head and bare ranges in `dump_page_heads.py`. Its named-link check cannot establish correct TOC semantics. Use link-color tests only against the project's actual color.
- Complete the [body review](references/verification.md#body-review). Inspect actual final page images, printed numbering, headers, display flow, punctuation, bookmark and link destinations. Refresh page maps after rebuilding. For specialized defects use the installed equation-numbering, display-layout, footnote-fidelity, OCR-math, array-diagram or bookmark-anchor audit skill as applicable.
- For ledger closure use `report --require-complete --output HANDOFF.md`. Report edition, commands, final PDF identity, ranges reviewed, repaired and visually verified, unresolved readings, limitations and remaining tasks. Never claim complete comparison from compilation or text extraction.
