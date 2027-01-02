---
name: latex-translation-fidelity-audit
description: >-
  Audit a re-typeset Chinese LaTeX translation of a maths book for fidelity to the original. Covers
  STRUCTURAL fidelity first (whole missing sections vs the original ToC; bare un-hyperlinked
  cross-chapter refs like §VI.7.2 / 习题~VI.6.5 / [VI.6.16]; the printed-number-vs-hyperref-anchor trap in
  .aux; missing or malformed per-section 习题 headings; untranslated section titles; silently dropped
  glyphs; stale index; FandolFang missing bold-shape fallback) and then LEXICAL/MATH fidelity (operator
  macros Frob/Nm, fraktur letters, residual untranslated English, digit/degree mistranslations,
  per-section math-cluster equivalence). Use when a reader has flagged errors, before a final delivery,
  or during '全面审查' of a math-translation project. Captures the original-PDF ↔ OCR-markdown ↔
  translation-.tex comparison strategy, the fragile-$ balance trap (\erratum{} embeds $), PaddleOCR
  artifacts, page drift, and the CRLF/heredoc landmines.
metadata:
  agent_created: true
---

# Translation-fidelity audit for a re-typeset LaTeX math book

When a reader reports "several errors in the first pages" or you are doing a final
pass over a Chinese translation of a maths book, run a **three-pronged** audit — in
this order, because each prong costs more than the one before it:

0. **Structural audit (cheapest, highest yield)** — is anything *missing*, and is
   everything *navigable*? Section-count parity with the original ToC, bare
   cross-references, exercise-heading integrity. See "First: structural &
   cross-reference fidelity" below. **Do not skip this to get to the maths.**
1. **Pattern audit (fast, reliable)** — GREP / script scans for known error classes
   (operator macros, fraktur letters, residual English, digit/degree slips).
2. **Cross-source text + math comparison** — compare the translation against
   (a) the original PDF and (b) an OCR markdown of the original, at the
   section/paragraph level (NOT page level — see the comparison methods).

Run the bundled Python scripts with the interpreter that has the project dependencies.
Resolve script paths from this skill directory.

## Bare-reference completeness gate

A clean compile and a keyword-only scan do not prove that prose references are linked.
Inventory bare integer equation refs `(15)`, decimal refs, every element of a mixed
list, `\S3` without spaces, Roman cross-chapter refs, chapter/section/page references,
including footnotes and front/back matter. Distinguish prose refs from `\tag` definitions,
function arguments, coordinates, and external citation locators. A missing label is
work to resolve, not a reason to permanently skip a real reference. Parse nested AUX
groups using printed field 1 and retain collisions for review; never derive printed
numbers from anchor field 4. Classify every remaining candidate with a specific reason,
and check new PDF link destinations as well as label resolution. If the mathtranslation
skill is available, use its [reference inventory](../mathtranslation/references/hardref-completeness.md)
and [independent scan](../mathtranslation/scripts/audit_bare_references.py); otherwise implement the same inventory locally.
Do not claim a complete review while genuine unresolved references remain.

## Diagram completeness and arrow-style gate

For mathematical diagrams, read the available
[diagram audit skill](../latex-array-diagram-audit/SKILL.md) and its
[no-vision route](../latex-array-diagram-audit/references/no-vision-verification.md).
Inventory legacy array/aligned/matrix/CD/xymatrix blocks and diagram macros, not
just tikzcd. Independently compare node grids and edge lists against the original:
source/target, effective arrowhead end, injection hook, double heads, label sides,
zero rows, and the styles actually surviving global/local overrides. Rebuild
actual arrow-and-node diagrams with tikzcd; classify formula matrices separately.
No image inspection means continued structural/vector work with explicit unknowns,
not an automatic pass. Missing vector arrowhead strokes do not prove absence;
OCR labels and a successful compile cannot certify direction or a visible hook.

## Image inspection and shell compatibility

- **Image inspection is a capability to verify, not a historical environment fact.**
  Try the current image tool with a valid local render; diagnose path/format/tool
  errors before concluding that no image input is available. A filtering response
  alone is not proof of a text-only model. If inspection remains unavailable, use
  the diagram audit's no-vision route and distinguish source topology, rendered
  PDF geometry/glyph evidence, and direct visual checks. Continue independent work,
  mark uncertain hooks/heads/directions, and do not report full visual fidelity.
- **Locate diagrams in source and translation independently.** AUX gives the
  translation's printed page near a labeled statement, not the original page or
  necessarily the proof's diagram page. Establish each PDF's page labels/offset,
  and confirm via nearby text/nodes; math text extraction alone may miss symbols.
- If the shell consumes backslashes in LaTeX commands, put the code in a file
  and compare the expected match count on a known example first.

## Select the evidence

- Start with [structural checks](references/structural.md). Compare section counts
  with `scripts/section_parity.py`, resolve printed labels with `scripts/aux_number_map.py`
  and review the report from `scripts/xref_bare_scan.py` before applying changes.
- For OCR, page drift, missing symbols or untranslated text see [comparison methods](references/comparison.md).
  Use `scripts/operator_macro_scan.py`, `scripts/fraktur_audit.py` and `scripts/show_context.py`
  for individual symbols. Combine `scripts/residual_english_scan.py`, `scripts/extract_pdf_text.py`
  and `scripts/math_cluster_audit.py` for passage-level checks.
- Consult [worked cases](references/cases.md) for ambiguous matches and repair examples.

## Audit checklist (run in this order)

**Structural pass — do this first; it is minutes of work and it finds the worst defects.**

1. `section_parity.py <project_dir> --expect "…"` → per-chapter section count matches
   the original ToC; no section is missing; every section that has exercises has an
   exercise heading (and it carries a `\phantomsection`).
2. `aux_number_map.py <project_dir>` → builds `_auxmap.json` from the **printed**
   numbers. Check the reported anchor-kind inventory: every counter must land in
   section / subsection / theorem / exercise, with nothing unclassified.
3. `xref_bare_scan.py <project_dir> report` → read the table; confirm each
   disposition against the original English. Then `apply`.
4. `grep -n '^\\section{[A-Za-z]' chapters/*.tex` → residual English titles (ignore
   maths-initial titles).
5. After any new content: recompile and require **0** undefined references, and
   `grep -c 'Missing character'` = 0.
6. `grep -o '(\./main[a-z0-9-]*\.ind' build.log | sort | uniq -c` → the `.ind`
   xelatex reads is the one texindy wrote.

**Lexical / math pass.**

7. `operator_macro_scan.py <project_dir>` → expect 0 error-pattern macros.
8. `fraktur_audit.py <orig.md> <trans_dir>` → every high-count fraktur letter
   present in both; investigate any single-occurrence gap with `show_context.py`.
9. `residual_english_scan.py <project_dir>` → expect 0 body hits (only
   comment/bib/erratum excluded).
10. GREP the digit/degree hotspots (class D) for the *correct* forms.
11. `extract_pdf_text.py` to anchor each chapter start; confirm opening text.
12. `math_cluster_audit.py <orig.md> <trans_dir>` as a spot-check.
13. Render every diagram whose arrow direction matters; inspect when image input is available, otherwise complete the documented source/vector checks and record unresolved visual details.
14. Finally run a clean build ([build verification](../mathtranslation/references/build-verify.md#scan-the-log)) and confirm
    0 errors / 0 undefined / 0 missing char / 0 overfull, plus the page count and
    index entry count.

## Alignment With `mathtranslation` Terminology & Prose Standards

When auditing Chinese mathematical prose and terminology alongside structural fidelity, enforce the shared conventions maintained in [mathtranslation](../mathtranslation/SKILL.md):

- Read the [terminology guide](../mathtranslation/references/terminology-guide.md).
  From this skill directory run `python ../mathtranslation/scripts/terminology.py "character" --sources`
  using the [lookup tool](../mathtranslation/scripts/terminology.py). Match the sense to the
  source definition and record its ID and page. Respect explicit user choices and project
  decisions. Check [exceptions](../mathtranslation/references/terminology-exceptions.md)
  before applying a change across the book.
- **Banana Space priority**: on translation-school conflicts, follow [confirmed-terminology.md](../mathtranslation/references/confirmed-terminology.md) (Banana Space takes precedence over raw external lists).
- **Universal eponymous-surname rule**: keep all non-Chinese mathematician surnames untranslated in mathematical proper nouns (`Hilbert 空间`, `Banach 空间`, `Riesz 表示定理`, `Grothendieck 群`, `Hodge 猜想`, `Abel 群`, `Noether 环`, etc.; Chinese mathematicians keep Chinese characters like `陈类`/`周群`).
- **Algebraic `form` dual standard**: both `型` and `形式` are acceptable for algebraic forms (keep consistent per book); differential/modular forms remain `形式`.
- **Anti-calque prose checks**: run `../mathtranslation/scripts/audit_latex.py` and review against [math-prose-pitfalls.md](../mathtranslation/references/math-prose-pitfalls.md) (`identify` -> 等同于而非「识别为」, `write` -> 记/令/写作而非「我们写」, `vanish` -> 分析动词优先「为零/恒为零/以 d 阶为零/在无穷远处消失」, 固定术语保留「消没定理/消没闭链」且禁「湮没」).
- **Tests**: run `python -W error -m unittest discover -s tests -v`.
