---
name: latex-display-layout-audit
description: >-
  Audit display-math layout in a re-typeset LaTeX math book against the ORIGINAL book PDF, then repair
  anomalies — over-wrapped formulas, "fake alignment" blocks (align misused for hanging indent), display
  envs nested in display envs, and spaced hyphens inside \text{} — WITHOUT changing any equation number.
  Use when a user shows a badly laid-out formula page and says "compare with the original" / "原书对比" /
  "奇奇怪怪的排版".
metadata:
  agent_created: true
---

# Display-Math Layout Audit (Against Original PDF)

Audit and repair display-math layout anomalies in re-typeset or translated LaTeX math books (`chapters/*.tex` + `.cls`) against the published original PDF **without changing any printed equation number or `.aux` label**.

## Typical Anomalies

1. **Over-wrapping**: a formula that fits cleanly in 1–2 lines in the wider target textblock is split across 5–7 lines inherited from a narrow source column.
2. **Fake alignment**: `align` misused with `&\quad` for hanging indentation, pushing the whole block right or misaligning the final line.
3. **Nested display environments**: `gathered`/`aligned`/`split` nested inside `align` when a centered `gathered` block was intended.
4. **Spaced hyphens inside `\text{...}`**: OCR artifacts like `\text{Hilbert - Schmidt}` instead of `\text{Hilbert-Schmidt}`.
5. **Stacked single-line displays**: consecutive derivation lines placed in separate `\[ ... \]` or `gtmeq` blocks, creating stacked `\abovedisplayskip`/`\belowdisplayskip` gaps; merge into `gather`/`align` while preserving numbered rows (e.g., `\gtmtag\label{...}`).

## Core Principles

1. **Always check the original PDF page first**: locate the page via phrase search on the text layer (if present), compute
   `folio_offset = hit_page_1based - printed_folio`, and render high-DPI crops (`pymupdf.Matrix(4, 4)` or higher) for visual
   ground truth. OCR text-layer bounding boxes can fragment lines — use them to locate, never as layout truth. If the active
   model lacks vision, fall back to geometric measurements (line count, `(x0+x1)/2` centers vs. textblock center, font names) and
   explicitly disclose that visual confirmation was not performed.
2. **Measure layout truth**: check (a) line count, (b) centered vs. aligned geometry (comparing each line's `(x0+x1)/2` against the body-block center), and (c) exact glyph family (e.g., `\Re` Fraktur vs. italic `Re` — never mass-change a book-wide notation choice without evidence and user approval).

## Cross-template review

Treat consecutive blocks as candidates. Compare the original first and retain independent objects and numbered displays when
appropriate. Check main relation and explanation columns separately, including detached vertical labels. When mathtranslation is
installed, follow its [recorder-based ledger](../mathtranslation/references/latex-quality.md#display-review-ledger) for all
templates. Otherwise record the same source lines, original and final pages, layout, columns, visual decisions and justified
exceptions manually.

## Workflow

1. **Locate source TeX and original PDF page**: search for a unique formula snippet in `chapters/*.tex` and the same phrase in the original PDF.
2. **Scan for anomalies**: run `python scripts/scan_layout_oddities.py <chapters_dir>`:
   - **(A) Nested display environments** — highest-precision detector for fake alignment (still visually confirm every hit before editing; some nested blocks are valid or carry real `\label`s).
   - **(B) Numbered environments where every row is `\notag`** — usually legitimate unnumbered derivations; spot-check only, never bulk-rewrite.
   - Avoid naive line-start `&` heuristics (massive false-positive rate).
3. **Rewrite while preserving every equation number (hard red line)**:
   - Every row has `\notag` (0 numbers produced) -> safe to refactor (e.g., into centered `\[ \begin{gathered} ... \end{gathered} \]`).
   - Any row has `\label` or produces a number -> **do not alter numbering**; adjust internal line breaks only if needed while keeping exact number count and anchor positions.
   - Match the original book's logical line count where the wider textblock permits.
4. **Batch-fix OCR spaced hyphens inside `\text{...}`**: first verify the closed hyphenated spelling against the original PDF, then run `python scripts/fix_hyphen_spacing.py <chapters_dir>` (dry-run by default; pass `--apply` to write with automatic backup and preserved LF/CRLF line endings).
5. **Compile and verify**:
   - Run the project's actual compiler (`xelatex` / `pdflatex` × 2–3 passes, avoiding `latexmk` Perl encoding failures on Chinese Windows).
   - Check the final log for **0 errors** (both `^!` and `-file-line-error` `file.tex:line:`), **0 `may have changed` / rerun
     warnings**, and verify that **`.aux` `\newlabel` count and rendered equation numbers are 100% unchanged** (use
     `../latex-book-retypeset/scripts/audit_log_4pass.py --audit-only` and `audit_label_numbers.py` cross-platform rather than
     relying solely on POSIX `grep`).
   - If total page count changes, check whether any hard-coded index page numbers require recalibration.
6. **Produce before/after vs. original comparison image**: stack the original crop and repaired crop at matched width, labeled with folio numbers, and visually confirm the result.

## Pitfalls

- Preserve each file's exact EOL (LF or CRLF) without introducing mixed line endings.
- Never judge truncated output (`line[:170]` can chop `\notag` into `\nota`).
- Do not judge compression by `wc -l` (refactoring environments can increase source lines while reducing rendered lines); check rendered display lines and PDF page count.
- Skip nested environments during bulk display-math transforms (merging an inner environment can widen an outer `align` column past the page margin).

## Bundled Resources

- `scripts/scan_layout_oddities.py` — comment-safe scanner for (A) nested display environments and (B) all-`\notag` numbered environments.
- `scripts/fix_hyphen_spacing.py` — dry-run/`--apply` fixer closing spaced hyphens inside `\text{...}` (comment-safe, handles multiple hyphens per `\text{}`, preserves LF or CRLF, creates backups).
- `tests/test_display_layout.py` — unit tests (`python -m unittest discover -s tests -v`).
