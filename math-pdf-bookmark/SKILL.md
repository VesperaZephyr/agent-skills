---
name: math-pdf-bookmark
description: Build, audit, or repair mathematics PDF bookmarks and printed page labels. Use for heading-aligned navigation, scanned or searchable textbooks, shifted text selection, invisible OCR repair, clickable contents, broken or duplicate links, and in-text mathematical cross-references. Modify text layers and in-text links only when requested.
---

# Mathematics PDF navigation and scan repair

Start with the requested deliverables. Work on a copy. Keep the source hash, edition, page count, selected routes and unresolved items in the job record. Use [README](README.md) for user examples.

## 1. Choose the smallest applicable route

| Request | Read first | Entry point |
|---|---|---|
| Screen a folder or inspect an outline | [Rules](references/detailed-rules.md), [tool guide](references/bookmark-tools-guide.md) | `references/bm_quality.py`, `scripts/_pdf_common.py`, `scripts/bm_locate.py diagnose` |
| Build or re-anchor a searchable outline | [English](references/routes-english-and-fast.md), [Chinese](references/routes-chinese-and-scan.md) | `scripts/bm_locate.py locate`, `scripts/bookmark_candidate.py` |
| Locate headings on scans | [Scan guide](references/scanned-bookmark-guide.md), [OCR pipeline](references/scanned-ocr-pipeline.md) | `scripts/ocr_router.py`, `references/winocr.ps1`, `scripts/ocr_rows.py` |
| Check or set reader labels | [Folio guide](references/page-label-guide.md) | `references/folio_runs.py`, `references/page_labels_candidate.py` |
| Diagnose selection, rebuild OCR or review old links | [Word boxes and paired evidence](references/selection-and-link-review.md) | `scripts/selection_probe.py`, `scripts/word_layer.py`, `scripts/link_review.py` |
| Build clickable printed TOC or body references | [English scans](references/xref-scanned-supplement.md), [Chinese and image-only scans](references/xref-zh-rescan.md) | `scripts/toc_links.py`, `scripts/xref_links.py`, `scripts/xref_en_words.py`, `scripts/xref_ocr.py`, `scripts/xref_word_scan.py` |
| Verify output or authorized replacement | [Verification](references/verification-and-cases.md), [rules](references/detailed-rules.md) | `references/landing_audit.py`, `references/pdf_integrity.py`, `references/verify_writeback.py` |

Bookmark jobs include checking reader labels (including junk `.jpg`/watermark labels) unless excluded. Preserve sound navigation. Do not add a text layer for a link-only or bookmark-only job. Treat clickable printed contents, outline entries and body citations as separate outputs. For combined work, settle outlines and labels first, then requested OCR, then links. Re-inventory the actual input to each stage.

Related skills: for bulk multi-book offline OCR pipelines see `pdf-scanned-ocr-bookmark`; for fixing LaTeX source `\phantomsection` / `.toc` borrowed anchors before PDF export see `latex-bookmark-anchor-audit`.

For complex work, split independent inspections by book or by TOC, folios and link evidence when delegation is available. Give each reviewer separate files. Only the coordinator writes the PDF.

## 2. Establish reliable coordinates

- Inspect printed TOC, body, page boxes, rotation, visible versus invisible text, images and existing annotations (`scripts/_pdf_common.py book.pdf` samples 11 spread pages excluding the last 2 and reports layer mode + native scan DPI). Screening flags only prioritize inspection. Never infer quality from counts.
- On scans, compare actual selections at the start, middle and end of lines against the image. If text drifts, use fresh external OCR for geometry matched to native scan DPI (`--dpi auto`). Keep original text only as a recognition hint. Record DPI, language, scale, crop origin and physical page base (`page_base: 1` for new tools; never mix with legacy 0-based `examples/xref_rudin.py` or `xref_ocr.py` caches).
- For blank OCR results inspect the page. Retry missed text (`winocr.ps1 -Resume` streams incrementally). Preserve confirmed blank leaves without changing pagination. Do not infer blankness from an empty dump.
- Map physical pages to printed folios by segment. Check Roman restarts, junk scan-filename labels (`bok001.jpg`, `000001.jpg`), missing and repeated scans, chapter openings and final leaves. Resolve TOC misprints against the body and report discrepancies. Keep printed titles, numbering and hierarchy, adding actual front matter such as Foreword and Contents. If a heading leaf is missing, label the first surviving page explicitly in the report.
- PyMuPDF outline pages are one-based. Use top-down points and a GoTo destination with Point(0, y) and zoom 0. Convert raw `/XYZ` (and resolved named destinations via `doc.resolve_names()`) with `page.transformation_matrix` (never `page.cropbox.y1 - top`, which fails on non-zero `MediaBox.y0` or asymmetric `CropBox`). Probe two distinct heights against raw `/XYZ` for each geometry. Require absolute slope near one and compensate measured offsets. Reject unsupported rotations. Never flip y twice or rely solely on `get_toc()`.

## 3. Perform only requested optional work

### OCR

For isolated errors on an aligned invisible layer, review character boxes (`scripts/fix_ocr.py prepare` to draft, visual review, then `apply` and `verify`). Protect images, vectors and links across redaction. Reject changes to unrelated actions. For systematic drift or pure scans, follow the [word-layer procedure](references/selection-and-link-review.md). `scripts/word_layer.py` supports Latin (`helv`), CJK/Greek/Unicode (`--font auto`/`china-s` or `--fontfile`), scaled dumps and JSON word boxes. Start with a pilot. Check phrase search, pasted lines and mathematical symbols separately from word positioning. Stop on mixed visible content or unsupported streams.

### References

1. Inventory existing actions with `scripts/link_review.py` before building (it separately accounts for `non_goto` actions such as URI/Named/Launch). Review unmatched old links, nearby boxes and conflicting destinations, including same-page targets. Never delete on proximity alone.
2. Index definitions by chapter, part, section, type and full number as applicable. Resolve explicit remote scope before local scope. Distinguish theorem numbers, exercises, equations, ranges, appendix letters and external books. For repeated scans or duplicate candidates require visual disambiguation. Record uncertain items without guessing.
3. For reliable text run `xref_links.py scan`, then `build --dry-run`, reviewed `build --apply` and `audit`. Include bibliography citations by default for a general reference job. Verify bibliography scope, grouped citations and false intervals. Use `xref_bibliography.py` as needed. Keep borders hidden unless requested.
4. For scans use external word or character geometry. Choose the OCR engine explicitly or via `scripts/ocr_router.py recommend|run`:
   - Prefer **RapidOCR** (`rapidocr` + `onnxruntime`) for Chinese body cross-references / character-level boxes (`ocr_cache.py` + `char_ocr.py` + `xref_ocr.py`), dot-leader printed TOCs / dense numbered bibliographies, skewed scans, non-Windows hosts, or bulk multi-process OCR.
   - Prefer **Windows OCR** (`winocr.ps1 -Words`) for English full-book body cross-references (`scripts/xref_en_words.py`, ~7–10x faster single-threaded on CPU with space-delimited word boxes) and fast short bookmark triage (`<= 40` pages without dot leaders). Both engines emit the same `#dpi=...;scale=...;lang=...` `-Words` TSV format through `scripts/ocr_router.py run`, with automatic fallback if only one engine is installed.
   - For Chinese Windows word data use `xref_ocr.py scan-words` (backed by `scripts/xref_word_scan.py`). Never split a merged number range by uniform character width. Restrict `examples/xref_rudin.py` to its validated edition.
5. For clickable printed contents use `scripts/toc_links.py match` (pass `--words words.txt` for scanned TOCs with missing or garbled text layers) / `apply` (maps continuation lines to the same reviewed heading, skips self-page `Contents` headings, and verifies raw `/XYZ`). Reopen the saved output, inventory again, and inspect actual source rectangles and destination crops with `link_review.py --tiles`, `render_links.py` or `render_targets.py`. Compare against the printed text at both ends.

## 4. Verify and report

- For every outline entry verify stored raw /XYZ against the plan (Q1), then compare the landing against the actual heading (Q2). Use `references/ink_audit.py --every 1` and `references/landing_audit.py --sheet`. Inspect every tile initially. After localized edits use `bm_locate.py chunks` to identify changed tiles. Report pure scans as zero automated heading evidence when no independent text exists.
- Compare geometry, content streams, images, fonts, vectors, words, links, annotations and widgets. Bookmark-only jobs require no content differences. For OCR and link jobs isolate authorized differences by stage and compare page renders without annotations plus scan image bytes. Report unsupported checks. The integrity tool does not inspect all JavaScript or widget appearances.
- Default to a new file. Before authorized replacement recheck source SHA-256, make a byte-verified non-overwriting backup and verify the written path again. Use `python references/verify_writeback.py --new written.pdf --orig backup.pdf --items items.json --sheet sheets --manual-review review.json` for bookmark write-back. Preserve FAIL, INCOMPLETE, AUTO-PASS and PASS meanings. Never apply a bookmark-only verdict to intentional OCR or link changes.
- Report automated checks with denominators separately from visual review with method, date and actual coverage. Distinguish sample versus full book, planned versus written, extraction consistency versus recognition accuracy, and correct coordinates versus correct meaning. State remaining ambiguity, missing pages and whether the original was replaced.
