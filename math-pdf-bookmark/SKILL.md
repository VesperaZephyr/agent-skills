---
name: math-pdf-bookmark
description: Add, audit, or repair precise bookmarks and reader page labels in mathematics PDFs, including searchable documents and scanned books. Use when asked to add a table of contents, fix missing, inaccurate, or poorly structured PDF bookmarks, or set reader page numbers that match the printed folio. When explicitly requested, also repair the invisible OCR text layer of scanned books, and build clickable in-text cross-references (including in scan-only PDFs with no text layer at all).
---

# Math PDF Bookmark, Page Labels & Optional Cross-References

Build, audit, and repair accurate, heading-aligned PDF bookmarks (jumping to exact heading `y` coordinates rather than page tops) and reader page labels matching printed folios across searchable and scanned mathematics PDFs. When explicitly requested, also build clickable in-text cross-references (including scan-only PDFs) or repair poor invisible OCR text layers.

**Non-negotiable rule:** bookmark existence, item counts, or passing automated checks never prove correctness — every book requires printed-TOC comparison and heading-landing verification.

---

## Fast Task Routing

| Task / Route | Required References | Primary Scripts / Tools |
|---|---|---|
| Folder triage & quality screening | [detailed-rules.md](references/detailed-rules.md), [bookmark-tools-guide.md](references/bookmark-tools-guide.md) | `references/bm_quality.py`, `scripts/bm_locate.py diagnose` |
| Searchable PDF bookmark build / re-anchor | [routes-english-and-fast.md](references/routes-english-and-fast.md), [routes-chinese-and-scan.md](references/routes-chinese-and-scan.md) | `references/heading_scan.py`, `references/reanchor.py`, `scripts/bm_locate.py locate`, `scripts/bookmark_candidate.py` |
| Pure-scan PDF bookmarks (external OCR) | [scanned-bookmark-guide.md](references/scanned-bookmark-guide.md), [scanned-ocr-pipeline.md](references/scanned-ocr-pipeline.md) | `references/winocr.ps1`, `scripts/ocr_rows.py`, `scripts/bm_locate.py locate --rows` |
| Reader page labels (routine check) | [page-label-guide.md](references/page-label-guide.md) | `references/page_labels_candidate.py`, `references/label_folio_check.py`, `references/folio_runs.py` |
| Final write-back verification & integrity | [verification-and-cases.md](references/verification-and-cases.md), [detailed-rules.md](references/detailed-rules.md) | `references/verify_writeback.py`, `references/landing_audit.py`, `references/pdf_integrity.py`, `references/ink_audit.py` |
| Optional: in-text cross-references (with text layer) | [xref-scanned-supplement.md](references/xref-scanned-supplement.md), [xref-zh-rescan.md](references/xref-zh-rescan.md) | `scripts/xref_links.py`, `scripts/xref_bibliography.py`, `scripts/xref_link_border.py`, `scripts/xref_word_scan.py`, `scripts/xref_rudin.py` |
| Optional: scan-only cross-references (no text layer) | [xref-zh-rescan.md](references/xref-zh-rescan.md) | `scripts/ocr_cache.py`, `scripts/char_ocr.py`, `scripts/xref_ocr.py`, `scripts/render_links.py`, `scripts/render_targets.py` |
| Optional: invisible OCR text-layer repair | [detailed-rules.md](references/detailed-rules.md), [verification-and-cases.md](references/verification-and-cases.md) | `scripts/fix_ocr.py` |
| Case lessons & staged pipelines | [detailed-pipeline.md](references/detailed-pipeline.md), [ode-lessons.md](references/ode-lessons.md), [pde-lessons.md](references/pde-lessons.md) | `references/size_census.py`, `references/toc_zoom.py`, `references/shift_probe.py`, `references/render_range.py` |

---

## 1. Triage & Route Selection

1. **Folder screening**: run `references/bm_quality.py <dir>` to flag candidate issues (`EMPTY`, `page-top`, `dirty-title`, `sparse`, `flat`, `nonmono`, `oor`, `number-hierarchy`, `repeated-y`). Flags set inspection priority only — `needs-review` is never a pass, and `nonmono`/`top`/`oor` cannot be dismissed or blindly edited without checking the printed TOC and actual body landings (Rule 24 in [detailed-rules.md](references/detailed-rules.md)). Never judge bookmark quality from page-label presence.
2. **Protect sound existing outlines**: compare printed TOC coverage, order, and hierarchy plus sampled body landings across front matter, chapters, subsections, exercises, and appendices. If an existing outline is complete and accurate and the user did not ask to rebuild it, skip untouched. Record physical-to-printed folio mappings per segment (missing scan leaves shift offsets).
3. **Choose the route**:
   - **Reliable text layer & readable TOC**: cache page text/positions, build the TOC whitelist, and locate headings (`references/heading_scan.py` or `scripts/bm_locate.py locate`).
   - **Complete structure, inaccurate landings**: preserve verified tree structure and re-anchor landings (`references/reanchor.py`).
   - **Missing/corrupt outline or partial text layer**: rebuild from the printed TOC; render suspicious pages and run external OCR rather than trusting defective embedded text layers.
   - **Pure scan (no text layer)**: render/OCR only the TOC and needed target pages (`references/scanned-bookmark-guide.md`); keep OCR outside the PDF unless text-layer modification was requested. Pass `-Dpi`, `-LangCode`, and `-Words` to `references/winocr.ps1` and rebuild rows with `scripts/ocr_rows.py`.
   - **Optional tasks (explicit user request ONLY)**: never modify the invisible OCR text layer or add in-text cross-reference links unless explicitly requested.

## 2. Reader Page Labels (Routine Bookmark Check)

Whenever processing a book's bookmarks, inspect reader page labels routinely: preserve accurate existing labels, or create/fix them to match actual printed folios across every segment (front-matter Roman numerals, unnumbered leaves, missing scan pages, repeated Roman ranges). Page labels affect reader navigation only, not page content or physical page count. Write candidate labels to a copy via `references/page_labels_candidate.py` from a source-verified segment plan (never guesses folios; never writes in place). See [references/page-label-guide.md](references/page-label-guide.md).

## 3. Subagent Collaboration

For batches or complex books, parallelize across books or split single-book duties cleanly (TOC transcription vs. body/folio verification vs. independent candidate inspection) with disjoint output files. Subagents must judge from source page images rather than trusting candidate metadata, and must **never write concurrently to the same PDF** — only the coordinator backs up and writes back after full acceptance.

## 4. Execution, Coordinate Calibration & Acceptance

1. **Printed TOC whitelist**: preserve original titles, numbering, order, and hierarchy; include front-matter items (preface, translator's preface, contents page itself) even if omitted from the printed TOC. For bilingual or multi-volume omnibus PDFs, map each volume/language's TOC and page range separately.
2. **Diagnose & locate**: run `scripts/bm_locate.py diagnose` to classify an existing outline (`page-top` / negative `y` / wrong page segment / pointing at TOC / noisy digits), then locate targets with `scripts/bm_locate.py locate` (pass `--rows` for scans; per-entry `offset` for multi-volume books). Exclude running headers, in-text citations, and TOC pages; if a scanned leaf is missing, anchor to the first surviving page of that section and report it explicitly.
3. **Coordinate semantics & two-probe calibration (critical)**:
   - `set_toc` page numbers are 1-based; **`y` / `to.y` always means points down from the page top** (PyMuPDF converts to PDF native coordinates internally — never subtract from page height a second time). Always populate `{'kind': LINK_GOTO, 'to': Point(x, y), 'zoom': 0.0}`.
   - Calibrate `landing = k * input + b` with two distinct probes reading **raw `/XYZ`** destinations (`view_top = crop.y1 - top`) and assert `|k| ≈ 1`. **Never treat `get_toc()` read-back `to.y` as independent evidence** (it is circular and carries a fixed shift when `cropbox.y0 != mediabox.y0`, Rule 27). On rotated pages (`rotation != 0`), calibration degenerates (`k = 0`) — reject and report those pages separately instead of guessing a formula.
   - Distinguish two separate questions: (Q1) raw `/XYZ` back-calculation proves only `written == planned`; (Q2) proving `planned == actual heading top` requires text-layer comparison below the landing or full tile-sheet visual inspection. **Pure scans have 0/n automatic Q2 coverage and must never be reported as "automatically verified"** — report `manual acceptance passed (auto Q2 evidence 0/n)` only after inspecting all contact-sheet tiles.
4. **Candidate visual review**: run `references/ink_audit.py` with page-appropriate `--x0`/`--x1`/`--tilex1` (`--every 1`), and generate contact sheets from **raw `/XYZ`** via `references/landing_audit.py --sheet` (never draw red lines from intermediate planning JSON). Visually inspect 100% of tiles on the first pass; after local edits, use `scripts/bm_locate.py chunks --a old --b new` to re-inspect only changed chunks.
5. **Safe write-back & four-tier verdict**: verify the original PDF hash has not changed, create a byte-verified backup without overwriting prior backups, write back, and re-verify via:
   ```bash
   python references/verify_writeback.py --new <written.pdf> --orig <backup.pdf> --items <items.json> --sheet <sheet_dir> [--manual-review <review.json>]
   ```
   Verdicts are strictly: `FAIL` (hard failure), `INCOMPLETE` (missing `--orig`/`--items` or any `UNVERIFIED` facet), `AUTO-PASS` (auto layer green without full manual review JSON), and `PASS` (auto layer green **and** `--manual-review` covers 100% of entries with valid `reviewed == total` and `method`).
   - Content integrity (`references/pdf_integrity.py`) compares geometry, content streams (raw + decoded), text layer, word coordinates, images, fonts, vectors, links (URLs/targets/named dests), annotations, and widgets (`CONTENT_DIFF` = fail, `RECOMPRESSED` = decoded match, `UNVERIFIED` = exit 2, never treated as equal). Report passing integrity honestly as "no per-page facet diffs observed" (does not inspect JS actions or widget appearance streams; never use xref IDs as comparison keys).
6. **Two-line reporting**: report automated evidence (integrity, Q1 `x/n`, Q2 `y/n`, any `UNVERIFIED`) and manual visual review (`n/n`, method, date) on separate lines; never conflate candidate status with written-back status.

## 5. Optional: Clickable In-Text Cross-References

**Trigger ONLY on explicit user request.**

- **Default includes bibliography citations** (`[12]`, grouped citations): confirm bibliography page range and numbering scope (`--bibliography-map` when needed; exclude math intervals/subscripts and external-book references).
- **Searchable PDFs (`scripts/xref_links.py`)**: `scan` -> `build --dry-run` -> `build --apply` (writes to a copy by default) -> `audit` (`--marks` renders red verification boxes). Link border style (`--link-border hidden|red`, default `hidden`) can also be toggled cleanly on existing PDFs via `scripts/xref_link_border.py`.
  - Distinguish headings by typographical form (`Theorem 12.` with trailing period + left margin + `--ymin` header exclusion), not fake OCR fonts. Check numbering `scope` (global vs. per-proposition `cor. 2 to prop. 5`); disambiguate bare `N.N` (section) vs. `ex. N.N` (exercise); exclude TOC/index pages via `--skip-pages`; skip plural non-references (`EXERCISES`, `Remarks`).
  - See [references/xref-scanned-supplement.md](references/xref-scanned-supplement.md) (and `scripts/xref_rudin.py` for Rudin *Functional Analysis* 2nd ed. 433p) for numbered-prefix headings (`1.34 Theorem`), local `(1)` equations, and shifted legacy boxes.
  - See [references/xref-zh-rescan.md](references/xref-zh-rescan.md) for Chinese scans (`winocr.ps1 -Words -Dpi` + `xref_ocr.py scan-words` + `xref_links.py --lang zh`: raw OCR lines instead of merged `zh_vlines()`, `--x0-max-zh 150`, suffix-based type triggers, 3-segment max numbers, OCR digit maps, appendix letter-number pairs `G.II == G.11`, split formula tokens `（4．17）` and `1．4 节`).
- **Zero-text-layer pure scans (do NOT insert an invisible text layer just for linking)**: inserting ~400k text tokens + `garbage=3` hangs for 10+ minutes. Instead write `/Link` directly from cached OCR + character-level bounding boxes:
  1. `scripts/ocr_cache.py --pdf b.pdf --cache ocr.pkl` (resumable line-level OCR cache)
  2. `scripts/xref_ocr.py scan --cache ocr.pkl` (`index.json`, `report.json`, `skipped.json`)
  3. `scripts/char_ocr.py --pages <ref_pages>` (RapidOCR with **both** `return_word_box=True` and `return_single_char_box=True`)
  4. `scripts/xref_ocr.py scan` (uses `char.pkl` for exact character boxes)
  5. `scripts/xref_ocr.py build --pdf b.pdf --out c.pdf --dy 10`
  6. `scripts/xref_ocr.py audit` + `scripts/render_links.py` + `scripts/render_targets.py`
  - Normalize Chinese aliases (`例题` -> `例`), pick earliest `(page, y)` occurrence for duplicate candidates, and **never guess targets for original-book typos** (log as `no-target`).

## 6. Optional: Invisible OCR Text-Layer Repair (`scripts/fix_ocr.py`)

**Trigger ONLY when explicitly requested** (or required as a prerequisite for requested cross-references). Bookmarking alone never needs OCR text-layer edits — keep OCR external.

- Use `images=fitz.PDF_REDACT_IMAGE_NONE` when redacting and `render_mode=3` (invisible) when reinserting at `get_text('rawdict')` **character bboxes**.
- **Back up and restore all `/Link` annotations** across redaction (redacting intersecting rects silently deletes links).
- Never misclassify appendix letter numbers (`B.I` = `B.1`, `G.II` = `G.11`); preserve trailing body characters swallowed into OCR numbers (`4.2.1上`); require manual zoomed contact-sheet verification for ambiguous swallowed-dot glyphs before applying.
- **Recommended multi-task order**: finalize bookmarks first -> repair OCR text layer (preserving bookmarks & links) -> build cross-references.
- CLI: `fix_ocr.py apply --pdf book.pdf --candidates fix.json --out fixed.pdf` -> `fix_ocr.py verify --pdf fixed.pdf --candidates fix.json`.

---

## 7. Bundled Resources

### Scripts (`scripts/`)
- `scripts/bm_locate.py` — `diagnose` existing outline, `locate` TOC entries (`--rows` for scans), and `chunks` contact-sheet diff.
- `scripts/bookmark_candidate.py` — two-probe raw-`/XYZ` calibrated candidate bookmark writer.
- `scripts/ocr_rows.py` — rebuild reading lines from `winocr.ps1 -Words` dumps.
- `scripts/xref_links.py` — in-text cross-reference `scan` / `build` / `audit` (English & `--lang zh`).
- `scripts/xref_bibliography.py` — bibliography citation matching and target mapping helper.
- `scripts/xref_link_border.py` — toggle internal link borders (`red` / `hidden`) without rewriting page content.
- `scripts/xref_word_scan.py` — word-level cross-reference candidate scanner.
- `scripts/xref_rudin.py` — calibrated cross-reference pipeline for Rudin *Functional Analysis* (2nd ed., 433p).
- `scripts/ocr_cache.py` — resumable line-level RapidOCR cache builder for scan-only PDFs.
- `scripts/char_ocr.py` — character-level bounding box OCR for exact link rectangles.
- `scripts/xref_ocr.py` — direct `/Link` builder and auditor for scan-only PDFs (`scan` / `scan-words` / `build` / `audit`).
- `scripts/fix_ocr.py` — character-level invisible OCR text-layer `apply` / `verify` (preserves images and links).
- `scripts/render_links.py` — contact sheets showing red `/Link` source rectangles.
- `scripts/render_targets.py` — contact sheets showing red landing lines at jump destinations.

### Reference Guides (`references/*.md` & `winocr.ps1`)
- `references/bookmark-tools-guide.md`, `references/detailed-rules.md`, `references/detailed-pipeline.md`, `references/page-label-guide.md`, `references/scanned-bookmark-guide.md`, `references/scanned-ocr-pipeline.md`, `references/routes-chinese-and-scan.md`, `references/routes-english-and-fast.md`, `references/verification-and-cases.md`, `references/ode-lessons.md`, `references/pde-lessons.md`, `references/xref-scanned-supplement.md`, `references/xref-zh-rescan.md`, `references/winocr.ps1`.

### Reference Audit, Label & Template Scripts (`references/*.py`) & Tests (`tests/`)
- **Core audit & verification**: `references/bm_quality.py`, `references/landing_audit.py`, `references/pdf_integrity.py`, `references/verify_writeback.py`, `references/ink_audit.py`, `references/heading_scan.py`, `references/reanchor.py`, `references/page_labels_candidate.py`, `references/label_folio_check.py`, `references/folio_runs.py`, `references/shift_probe.py`, `references/size_census.py`, `references/toc_zoom.py`, `references/render_range.py`, `references/scan_toc_data.py`.
- **Route templates & diagnostic helpers** (adapt parameters to the target book): `references/cn_build.py`, `references/cn_verify.py`, `references/crop_reanchor.py`, `references/dirtytext_build.py`, `references/pureimage_build.py`, `references/scan_build.py`, `references/scan_verify.py`, `references/routeP_cn_lihong.py`, `references/routeP_schiff.py`, `references/inkband.py`, `references/missdiag.py`, `references/sheet.py`, `references/verify_r.py`.
- **Unit tests**: `tests/test_bookmark_tools.py` (`python -W error -m unittest discover -s tests -v`).
