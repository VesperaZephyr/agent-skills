---
name: exam-passing
description: General academic teaching-assistant skill for university STEM final exams (mathematics, university physics, and derivation-heavy engineering courses). Supports PPTX slide extraction, structured homework solutions, systematic exam-review lecture notes (past-paper-frequency prioritization, fluent Chinese expository prose with one-sentence motivation, verbatim source problems with complete solutions, formula/routing handbook, plus scaffold/normalize/build/audit/fidelity scripts), and mock exam + rubric design.
metadata:
  agent_created: true
license: CC-BY-4.0
---

# Exam-Passing — University STEM Final-Exam Assistant

A course-agnostic toolkit for university STEM exam preparation (especially mathematics, university physics, and derivation-heavy engineering courses), covering multi-source integration, structured homework solutions, exam-review lecture notes, and mock-exam creation. All syllabus scope, textbooks, slides, and past papers come from the current project.

---

## Pre-Writing Reading Route

| Task Stage | Read First | Do NOT Pre-Read |
|---|---|---|
| Draft / extend / revise lecture notes | [references/lecture_notes_spec.md](references/lecture_notes_spec.md) (structure, priority tiers & red lines), [references/lecture_notes_voice.md](references/lecture_notes_voice.md) (direct prose, one-sentence motivation & fluency; absorbs `references/writing_craft.md`) | — |
| Solutions with proofs or modeling | Also read [references/answer_integrity.md](references/answer_integrity.md) (five self-sufficiency criteria) | — |
| Multi-chapter / multi-source project | [references/lecture_notes_workflow.md](references/lecture_notes_workflow.md) | — |
| **Troubleshooting only** | [references/lecture_notes_pitfalls.md](references/lecture_notes_pitfalls.md), [references/lecture_notes_revision.md](references/lecture_notes_revision.md) | Never read these upfront: they are failure indices and post-mortems that dilute attention and induce defensive prose |

For computing courses, use [the CS adaptation and concept transitions](references/lecture_notes_spec.md#52-工科章节的概念衔接) and [state-based solution checks](references/answer_integrity.md#31-计算机类解答的可复核状态).

**Conflict precedence:** `spec §3 red lines > voice §8 conflict table > all other rules`. Half-width punctuation, zero meta-talk, and zero exam-admin language are non-negotiable (you may draft naturally and run `scripts/normalize_tex.py` before delivery).

---

## Five Core Standards for Lecture Notes

1. **Dual anchors — Core Knowledge (`keyconclusion`) & Standard Procedures (`method`)**:
   - Highlight every exam-critical theorem, physical law, formula, and criterion in warm `keyconclusion` boxes (`$\bigstar$ 核心结论`); put supporting results in regular blue `definition` / `proposition` / `lemma` boxes.
   - Codify recurring step-by-step problem types in teal `method` boxes (`标准方法`: `适用特征 -> 3–5 numbered steps -> common variants/branches`).
   - State memory hooks, approximations, and boundary distinctions in one crisp sentence via `\takeaway{Specific Title}{Content}` or `\examtip{Specific Title}{Content}` (never repeat problem hypotheses or use generic titles like `适用条件与关键前提` / `如何验证`).
   - Box key final answers with `\boxed{}`; close the notes with a `必背公式与结论手册` opening with a `题干特征 -> 核心工具 -> \cref` routing table.
2. **Textbook-grounded narrative order — no jumping knowledge points (engineering/CS only, mandatory)**:
   - **Scope: engineering subjects (`--subject cs`, e.g. 408 four courses). Do not apply this rule to mathematics/theoretical science for now** — their established theorem-proof convention already carries the motivation and needs no separate narrative reordering.
   - The TOC follows the exam syllabus, but the **narrative order inside each section follows the textbook**. Reconstructing knowledge points from the syllabus and past papers alone produces abrupt jumps: abstract terms and formulas appear before the reader knows why they are needed.
   - Before writing any chapter when a textbook is provided, read the textbook's corresponding passage and build a `教材对照_<subject>.md` mapping table in the project: for each section record the textbook passage, the motivation/evolution the textbook uses to introduce the topic, and what the textbook deliberately postpones. Never start a chapter without this table; if a subject has no textbook yet, establish the same object-constraint-mechanism-state bridge per `spec.md` §5.2.
   - Motivation before terminology (if the textbook spends a section on "why layer X exists" and only later defines entities/protocols/SAP/PDU, reproduce that order); intuition before formulas (explain each quantity's physical meaning, unit, and a mental picture before writing the equation); bridge syllabus/textbook chapter mismatches with a minimal background paragraph without moving the syllabus TOC title.
   - Chapter self-check before delivery: does each section open by answering "why is this needed", and has every abstract term been preceded by a concrete scenario or an evolutionary derivation?
3. **Fluent Chinese, Direct Exposition, Anti-Calque Discipline & One-Sentence Motivation**:
   - Use natural Chinese academic connectors (`于是`, `由此可见`, `换句话说`, `反过来`); introduce complex objects/models in 1–2 sentences before formal symbols; ban telegraphic `标签: 公式` lists.
   - Start derivations/solutions directly (fold degenerate/zero cases into parentheses), while giving a **half-sentence mathematical/physical motivation** for non-obvious auxiliary functions, substitutions, Gaussian surfaces, contours, or reference frames. No editorial commentary or restatement after the answer.
   - Zero meta-talk (`本讲义按……`, `下列三问依次……`) and zero exam-admin language (`先遮住答案`, `时间分配`, `避坑指南`).
   - **Avoid English-thought-to-Chinese micro-verb calques**: models often think in English before writing Chinese. Never write `识别为` (`identify` -> `等同于 / 视作`), `我们写 $f = ...$` (`write` -> `记 / 令 / 写作 / 写下`), `湮没` (`vanish` -> `为零 / 消没 / 在无穷远处消失`), `把……送到……` (`send to` -> `映到 / 映为`), `保存测度/均值/内积/范数` or `尊重` (`preserve/respect` -> `保持 / 相容`), `直到一个同构` (`up to` -> `在……意义下唯一 / 相差……`), `观察到` (`observe` -> `注意到`), `表现良好` (`well-behaved` -> `性质良好`), `不损失一般性` (`不妨设 / 不失一般性`), or `虐待记号` (`滥用记号`).
   - **Eponymous names by subject**: in **mathematics** courses, keep foreign mathematician surnames untranslated (`Hilbert 空间`, `Banach 空间`, `Riesz 表示定理`, `Grothendieck 群`, `Hodge 猜想`, `Abel 群`, `Noether 环`, `Cauchy 序列`, `Lie 群` — never `希尔伯特空间`/`阿贝尔群`/`李群`; Chinese mathematicians keep Chinese characters like `陈类`/`周群`). In **physics/chemistry** courses, follow standard Chinese textbook conventions (`洛伦兹力`, `高斯定理`, `麦克斯韦方程组`, `普朗克常量`, `德布罗意波`). In **CS** courses (`--subject cs`), use the Chinese textbook convention for algorithm names (`迪杰斯特拉算法`, `哈夫曼树`, `克鲁斯卡尔算法`, `弗洛伊德算法`) while keeping protocol and standard identifiers in English (`TCP`, `IP`, `OSPF`, `IEEE 802.3`, `Cache`); the math eponym check is disabled for this subject.
   - **Problem statements are verbatim quotations**: keep hypotheses, conventions, `(1)(2)(3)` sub-parts, and original wording intact; convert formatting symbols only (`voice.md` §3.3).
4. **Structure, Mother-Problem Examples & Past-Paper Priority**:
   - Let the TOC mirror the exam syllabus; merge multi-part versions of the same problem into one `example`; cluster same-method problems in the same section.
   - Choose `example` as a representative "mother problem" carrying the section's `method`, putting specializations into `exercise`. When past papers exist, prioritize **past exam > homework/textbook original > sourced variant** (`[变式: 仿 原题出处, 改动点]`). Every `example` and `exercise` must be followed immediately by a complete `solution`.
   - **Match exam item-type & score weights**: when the exam includes comprehensive/application problems (e.g. 408 items 41–47, worth ~70/150 points), ensure every high-frequency comprehensive topic includes representative multi-part `example`/`exercise` problems (algorithm design, state tracing, addressing/protocol analysis) rather than filling the book with multiple-choice questions alone.
5. **Typesetting & Engineering**:
   - Final `.tex` uses English half-width punctuation (`、` allowed), `\textbf{}` emphasis, LaTeX ligature quotes (`` ``...'' ``), UTF-8 without BOM + CRLF, 3 XeLaTeX passes, native TikZ/PGFPlots vector figures only (no raster images), continuous flow (no forced `\clearpage` every chapter), and fixed headers synchronized with `\title`.
   - **`\idea{}` boxes are permanently removed — never re-add them.** Weave motivation into the opening sentence of the solution instead.
6. **Delivery Verification Pipeline**:
   ```bash
   python scripts/normalize_tex.py "<notes.tex>" --in-place
   python scripts/lecture_notes_audit.py "<notes.tex>" --strict      # optional: --subject math|physics|chemistry|cs
   python scripts/lecture_notes_build.py "<notes.tex>" --passes 3 --copy-back
   python scripts/check_problem_fidelity.py "<notes.tex>" --source "<verbatim-source>" --source "<ledger>"
   ```
   For indexed past exams (`[[YYYY-N]]` records), pass `--indexed-exams` to `check_problem_fidelity.py` and manually verify any problem containing figures or code blocks against the original PDF page. A clean static audit never replaces human-grade chapter reading (`voice.md` §9) or visual inspection of rendered figures and highlight boxes (0 `??`, 0 overfulls, 0 missing glyphs, no arrow-text collisions or cramped multi-column options). When diagnosing tool flags, check preconditions first (`LOW` with source in hand only; ignore `NO-SOURCE` and self-marked `VARIANT`; physics ratios like `C_p/C_V`, `A/Q_1` are exempt from `slash-typo`; see `lecture_notes_pitfalls.md` §23).

---

## Workflows by Task

| Scenario | Action |
|---|---|
| PPTX slides | `python scripts/extract_pptx.py <slides.pptx> -o <out.md> --media <img_dir>`; inspect exported formula/diagram images visually |
| Homework solutions | Follow `题目复述 -> 前提/模型与符号 -> 逐步推导 -> 求解 -> 量纲/极限/结果检验` with `assets/homework_template.tex` (and `scripts/homework_helper.py` when helpful) |
| Lecture notes (lightweight) | Run `scripts/lecture_notes_scaffold.py init`, draft directly under the 5 standards above, then run normalize + audit + build |
| Lecture notes (full multi-source) | Build `scripts/source_ledger.py` ledger (past-paper frequency & priority tiers), then iterate chapter by chapter per `references/lecture_notes_workflow.md` |
| Mock exam | Confirm scope / item types / counts / points / duration -> blueprint table -> `assets/mock_exam_template.tex` -> step-by-step rubric |

---

## Bundled Resources

| Path | Purpose |
|---|---|
| `references/lecture_notes_spec.md` | Structure, priority tiers, problem fidelity, language red lines, STEM adaptation, acceptance checklist |
| `references/lecture_notes_voice.md` | Direct prose, one-sentence motivation, flow, verbatim problems, vector figures, conflict table (supersedes `references/writing_craft.md`) |
| `references/writing_craft.md` | Legacy pointer stub (merged into `references/lecture_notes_voice.md`) |
| `references/answer_integrity.md` | Five self-sufficiency criteria for proofs and derivations across math/physics/engineering |
| `references/lecture_notes_workflow.md` | Multi-source integration, chapter-by-chapter iteration, and three-layer verification |
| `references/lecture_notes_pitfalls.md` / `lecture_notes_revision.md` | **Troubleshooting index & revision SOP — consult only when diagnosing issues** |
| `references/workflow_guide.md` | PPTX extraction, homework, and mock-exam workflows |
| `assets/lecture_notes_template.tex` | Lecture-notes skeleton (`keyconclusion`, `method`, `\takeaway`/`\examtip`, routing table, `aliascnt`) |
| `assets/homework_template.tex` / `assets/mock_exam_template.tex` | Homework and mock-exam LaTeX templates |
| `assets/source_ledger_template.md` | Source-ledger template with past-paper frequency and priority tables |
| `scripts/extract_pptx.py` | PPTX -> Markdown/JSON + slide media extractor (`argparse` CLI) |
| `scripts/homework_helper.py` | Helper for organizing homework problems and solution scaffolds |
| `scripts/normalize_tex.py` | Half-width punctuation, TeX quotes, and UTF-8/EOL normalizer |
| `scripts/convert_options_steps.py` | Convert choice options to `tasks` blocks and method steps to `enumerate` (idempotent; see spec §4) |
| `scripts/lecture_notes_audit.py` | Static source audit (encoding, pairing, sources, red lines, micro-verb calques, math eponyms, figures) |
| `scripts/check_problem_fidelity.py` | Character-coverage verifier comparing note problem statements against source exams/textbooks |
| `scripts/lecture_notes_build.py` / `lecture_notes_scaffold.py` / `source_ledger.py` | Multi-pass XeLaTeX builder, scaffold generator, and source-ledger tool |
| `tests/test_exam_passing.py` | Unit tests (`python -W error -m unittest discover -s tests -v`) |
