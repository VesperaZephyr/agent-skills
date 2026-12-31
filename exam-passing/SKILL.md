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
| Source-bearing figure reproduction / audit | [references/figure_fidelity.md](references/figure_fidelity.md) | -- |
| Solutions with proofs or modeling | Also read [references/answer_integrity.md](references/answer_integrity.md) (five self-sufficiency criteria) | — |
| Multi-chapter / multi-source project | [references/lecture_notes_workflow.md](references/lecture_notes_workflow.md) | — |
| **Troubleshooting only** | [references/lecture_notes_pitfalls.md](references/lecture_notes_pitfalls.md), [references/lecture_notes_revision.md](references/lecture_notes_revision.md) | Never read these upfront: they are failure indices and post-mortems that dilute attention and induce defensive prose |

For computing courses, use [the CS adaptation and concept transitions](references/lecture_notes_spec.md#52-工科章节的概念衔接) and [state-based solution checks](references/answer_integrity.md#31-计算机类解答的可复核状态).

**Decision order:** explicit project scope and user requirements; verified original-source facts, exact question wording and mathematical/physical correctness; then subject-specific instructions in spec and answer_integrity; then voice, format and aesthetics. Cite source mistakes explicitly; never silently rewrite or invent a datum. Figure fidelity takes precedence over vector-only styling only for verified original-source crops. Scope rules to task type: immediate solutions and the formula handbook apply to review notes, not a mock exam with a separate rubric. Normalize prose typography without altering mathematical/code literals or source wording.

---

## Core Standards for Lecture Notes

1. **Dual anchors — Core Knowledge (`keyconclusion` or standard math environments) & Standard Procedures (`method`)**:
   - For physics, chemistry, engineering, CS, and formula-driven courses, highlight exam-critical theorems, physical laws, formulas, and criteria in warm `keyconclusion` boxes (`$\bigstar$ 核心结论`); put supporting results in regular blue `definition` / `proposition` / `lemma` boxes. **Every formula/law `keyconclusion` box must be self-contained for review**: restate the meaning, unit, sign convention, and numerical value of every symbol and universal constant inside the box (never leave readers inferring whether a constant like Boltzmann's $k$ depends on temperature, even if mentioned in prior prose).
   - **Theory-heavy mathematics courses (`spec.md` §5.0)** (e.g. functional analysis, real analysis, abstract algebra, topology): prefer standard monograph environments (`definition`, `defprop` 「定义-命题」, `defthm` 「定义-定理」, `theorem`, `proposition`, `lemma`, `corollary`) over `keyconclusion` (and do **not** bloat theorem boxes by re-defining global notation inside every theorem — centralize notation in a front-matter `\section*{术语与记号说明}` in TOC & numbered bookmarks); keep `definition` strictly pure (move derived properties/remarks/examples out to prose or `conceptex`); distinguish **「例 (`conceptex`)」** (concept instances, e.g. classical Banach spaces) from **「例题 (`example`, titled 「例题」)」** (worked textbook/homework/exam problems); stay close to the textbook's theorem statements (only merging adjacent results when all clauses remain intact), and **never use out-of-book theorems** (not in textbook text or exercises) to prove textbook results (at most mention them briefly in prose/remarks).
   - Codify recurring step-by-step problem types in teal `method` boxes (`标准方法`: `适用特征 -> 3–5 numbered steps -> common variants/branches`). **Keep formulas notationally complete and directly computable**: never omit the integration domain (interval bounds $[a,b]$ in 1D calculus/physics, or subscript domain $E$/$\Omega$ in real analysis/measure theory), essential scaling/normalization factors (e.g., $\Delta N = N\int_a^b f(v)\,\dd v$ rather than $\int f\dd v$), or recurring solution recipes demanded by the section's problems; verify condition completeness (e.g., isobaric vs. isochoric) and special-value sanity checks (e.g., Compton shift at $90^\circ$ is $\lambda_C$, at $180^\circ$ is $2\lambda_C$).
   - State memory hooks, approximations, and boundary distinctions in one crisp sentence via `\takeaway{Specific Title}{Content}` or `\examtip{Specific Title}{Content}` (never repeat problem hypotheses or use generic titles like `适用条件与关键前提` / `如何验证`).
   - Box key final answers with `\boxed{}`; close the notes with a `必背公式与结论手册` opening with a `题干特征 -> 核心工具 -> \cref` routing table, and for physics/chemistry/engineering add a standalone `\section{常用物理常量速查}` (never orphaned inside an `enumerate` item above a page break).
2. **Prerequisite-order discipline & textbook-grounded narrative (no jumping knowledge points)**:
   - **Topological prerequisite order (all subjects, mandatory)**: never use a concept, theorem, algorithm, or notation in section $X$ that is only introduced in section $Y > X$. Multi-part exam problems spanning $X$ and $Y$ must be placed in section $Y$ (or split cleanly with only prerequisite sub-parts in $X$). Verify mechanically with `audit.py`'s `forward-ref` check.
   - **Textbook-grounded narrative order**: mandatory `教材对照_<subject>.md` mapping table for engineering/CS (`--subject cs`, e.g. 408); also apply motivation -> intuition -> formal model ordering to applied/algorithmic math courses (e.g., Operations Research / 运筹学, Numerical Analysis, Probability & Statistics) when readers review from scratch.
   - Motivation before terminology (explain "why this mechanism/model is needed" before defining abstract terms or matrix formulations); intuition before formulas (explain each quantity's geometric, physical, or economic meaning and units before writing the equation); bridge syllabus/textbook chapter mismatches with a minimal background paragraph without moving the syllabus TOC title.
   - Chapter self-check before delivery: does each section open by answering "why is this needed", has every abstract term been preceded by a concrete scenario or intuition, and are all examples free of forward dependencies?
3. **Fluent Chinese Textbook Prose, Concise Derivations, Anti-Calque Discipline & One-Sentence Motivation**:
   - Write warm, fluent Chinese textbook prose (never clipped cram-sheet slogans like `求速率用三式` / `一律先算` / `认曲线`); use natural academic connectors (`于是`, `由此可见`, `换句话说`, `反过来`); introduce complex objects/models in 1–2 sentences before formal symbols; ban telegraphic `标签: 公式` lists.
   - **No dropped-from-the-sky formulas**: give a concise 2–5 line derivation from first principles before every load-bearing law/formula (e.g., derive $A_{\text{等温}}=\int_{V_1}^{V_2}\frac{\nu RT}{V}\,\dd V=\nu RT\ln\frac{V_2}{V_1}$, Mayer's relation $C_p=C_V+R$, Poisson's adiabatic equations, Carnot efficiency, Compton shift, or Brewster's law) so the reader knows where every $\ln$, exponent, and constant factor comes from.
   - Start derivations/solutions directly (fold degenerate/zero cases into parentheses), while giving a **half-sentence mathematical/physical motivation** for non-obvious auxiliary functions, substitutions, Gaussian surfaces, contours, or reference frames. **Follow textbook proof paths and required methods**: when the textbook gives a standard proof, follow that proof path rather than replacing it with a more abstract or slicker proof; when a problem explicitly specifies a method, strictly execute that specified method (`spec.md` §2.0bis). Expand load-bearing calculation/proof chains step by step with `aligned` (one verifiable step per line), label key inequalities/limit swaps inline (e.g. `\overset{\text{Fubini}}{=}`, `\overset{\text{Levi}}{=}`), write out explicit auxiliary/truncation constructions instead of handwaving "pick the function attaining equality", state proof direction up front for multi-step/if-and-only-if proofs, and independently verify every step when adapting reference solutions (`voice.md` §3.4). No editorial commentary or restatement after the answer (move genuinely useful generalizations/higher-level context into a separate `remark`).
   - **Maintain symbol consistency**: use one canonical symbol throughout exposition (e.g. $M_{\mathrm{mol}}$, $R_H$ vs. $R$, $w_c$ vs. $\omega$) and note alternate symbols appearing inside verbatim past-exam problems (e.g. $\mu$, $\bar w$).
   - Zero meta-talk (`本讲义按……`, `下列三问依次……`) and zero exam-admin language (`先遮住答案`, `时间分配`, `避坑指南`).
   - **Avoid English-thought-to-Chinese micro-verb calques**: models often think in English before writing Chinese. Never write `识别为` (`identify` -> `等同于 / 视作`), `我们写 $f = ...$` (`write` -> `记 / 令 / 写作 / 写下`), `湮没` (`vanish` -> `为零 / 消没 / 在无穷远处消失`), `把……送到……` (`send to` -> `映到 / 映为`), `保存测度/均值/内积/范数` or `尊重` (`preserve/respect` -> `保持 / 相容`), `直到一个同构` (`up to` -> `在……意义下唯一 / 相差……`), `观察到` (`observe` -> `注意到`), `表现良好` (`well-behaved` -> `性质良好`), `不损失一般性` (`不妨设 / 不失一般性`), or `虐待记号` (`滥用记号`).
   - **Eponymous names by subject**: in **mathematics** courses, keep foreign mathematician surnames untranslated (`Hilbert 空间`, `Banach 空间`, `Riesz 表示定理`, `Grothendieck 群`, `Hodge 猜想`, `Abel 群`, `Noether 环`, `Cauchy 序列`, `Lie 群` — never `希尔伯特空间`/`阿贝尔群`/`李群`; Chinese mathematicians keep Chinese characters like `陈类`/`周群`). In **physics/chemistry** courses, follow standard Chinese textbook conventions (`洛伦兹力`, `高斯定理`, `麦克斯韦方程组`, `普朗克常量`, `德布罗意波`). In **CS** courses (`--subject cs`), use the Chinese textbook convention for algorithm names (`迪杰斯特拉算法`, `哈夫曼树`, `克鲁斯卡尔算法`, `弗洛伊德算法`) while keeping protocol and standard identifiers in English (`TCP`, `IP`, `OSPF`, `IEEE 802.3`, `Cache`); the math eponym check is disabled for this subject.
   - **Problem statements MUST be strictly verbatim quotations of the original source**: never condense, paraphrase, or strip context/conditions/units/options from an original problem into telegraphic shorthand (e.g. never shorten a full problem sentence into "$1\text{ mol}$ 单原子, $p_1$, 求..."); keep hypotheses, wording, data precision, `(1)(2)(3)` sub-parts, and options intact, converting LaTeX formatting symbols only (`voice.md` §3.3), and use the $95\%$ character-coverage threshold only as a screening signal, not as permission to omit 5% of the original. Verify all wording/data/units/parts manually against the source and run `check_problem_fidelity.py`.
4. **Structure, Concept-Dependency Order, Source-Tier Focus & Mother-Problem Examples**:
   - Let the TOC mirror the exam syllabus; merge multi-part versions of the same problem into one `example`; cluster same-method problems in the same section. **Past-paper priority never excuses dropping homework/workbook archetypes (Problem-Set Archetype Coverage Gate)**: when a project supplies homework sets, exercise books, or topic packets alongside past papers, past papers set *emphasis and depth*, while the homework/exercise set defines the *minimum archetype floor* — cluster every in-syllabus exercise-book problem by distinct method/model/inverse-ask, ensure **every archetype cluster has at least one worked `example`/`exercise` + `solution` (or an explicit `method` branch + worked problem)**, ensure every quantitative考点 `\section` closes the loop with a `keyconclusion`/`method` anchor rather than qualitative multiple-choice questions alone, and fulfill every promise in a section title (e.g., a section titled "由初态与曲线写方程" must actually include curve-reading examples). **Never place a problem before the concepts it uses**: every `example` and `exercise` in section $X$ must only rely on definitions/laws introduced in sections $\le X$ (move multi-part exam items that span sections $X$ and $Y>X$ into section $Y$, e.g., don't put a degrees-of-freedom problem before the equipartition section, a grating question inside single-slit diffraction, or a dual/sensitivity sub-part inside the basic simplex section). **Two-step ramp for heavy algorithmic/tabular methods**: before throwing a large multi-variable verbatim exam problem (e.g., 4-variable Simplex/Transportation/DP tableau) at a zero-base reader, lead with a **minimal 2-variable / 2-constraint warm-up worked example** (`[热身例: ...]`) that annotates where each number in the first iteration comes from, then escalate to the full exam mother-problem.
   - Adapt depth and prioritization to available materials (**L1 / L2 / L3** in `spec.md` §1.0): when past papers exist (**L1**), prioritize **past exam > homework/textbook original > sourced variant** (`[变式: 仿 原题出处, 改动点]`); when **only PPT slides / textbook exist without past exams (L2)**, writing an **exhaustive, self-contained lecture note** is even more important — expand skipped PPT derivations into complete prose, mine every slide example/exercise, and add concept-anchored variants (`[课件 P.X]` / `[变式: 仿 课件 P.X]`); when only a syllabus exists (**L3**), build a complete concept-method-example backbone and label `[经典例题]`/`[自编例题]` honestly. Every `example` and `exercise` must be followed immediately by a complete `solution`.
   - **Match exam item-type, score weights & add a harder-than-review stretch buffer (`压轴拓展`)**: when past papers reveal comprehensive/application items (e.g. 408 items 41–47, worth ~70/150 points), ensure every high-frequency comprehensive topic includes representative multi-part `example`/`exercise` problems rather than filling the book with multiple-choice questions alone. Furthermore, because review packets only reflect routine difficulty, include a curated set of **stretch problems strictly harder than the review materials** (e.g. 1–2 per chapter in `\section{压轴拓展与综合提高}` tagged `[压轴拓展]`, covering multi-concept synthesis, calculus/integral variations, non-standard boundary conditions, or parameter-dependent derivations) so the reader is prepared for an unexpectedly difficult exam.
5. **Typesetting, Vector Figures & Engineering**:
   - Final `.tex` uses English half-width punctuation (`、` allowed), `\textbf{}` emphasis, LaTeX ligature quotes (`` ``...'' ``), UTF-8 without BOM; CRLF on Windows by default, LF if the project uses LF, 3 XeLaTeX passes, continuous flow (no forced `\clearpage` every chapter), fixed headers synchronized with `\title`, `\usepackage{bookmark}` + `\bookmarksetup{open=true, openlevel=2, numbered=true}` for clean numbered PDF bookmarks (no `bookmarks=` inside `\hypersetup`), and `\qedhere` flush-right endings for every `solution`/`proof` closing with display math, `enumerate`/`itemize`, or centered figure.
   - **Source-faithful, proactive two-tier vector figures, grayscale-print safe**: whenever a spatial, geometric, field, contour, curve, circuit, protocol, or state diagram clarifies a concept or problem (across math, physics, engineering, and CS — do not wait for the user to ask), include a vector figure. Run `python scripts/detect_plot_tools.py` first: use **native TikZ/PGFPlots** for 2D schematics/diagrams (free-body, circuits, optics, block/state/tree/sequence diagrams), and use the best available scientific backend (**Mathematica `wolframscript` > MATLAB > Asymptote > Python `matplotlib` universal fallback**) to export **vector PDF** (`figs/fig-*.pdf`, keeping generation scripts reproducible) for 3D surfaces/regions, contour/implicit plots, vector fields, phase portraits, Bode/spectra, and thermodynamic curves (`voice.md` §7.1). **Design for B&W/grayscale printing**: never distinguish curves by color alone—pair with distinct line styles (`solid`/`dashed`/`dotted`), markers, or diagonal hatching (`patterns` / `hatch`), and avoid faint light-gray thin lines or low-opacity fills.
   - **`\idea{}` boxes are permanently removed — never re-add them.** Weave motivation into the opening sentence of the solution instead.
   - **Mandatory source-figure fidelity gate (including old notes).** Before reproducing or reviewing any source-bearing diagram, read [references/figure_fidelity.md](references/figure_fidelity.md). Inventory every original panel, including embedded question/options, with source page/crop and semantic facts BEFORE drawing. Independently describe the rendered target, compare geometry, connectivity, directions, labels, numeric data and solution, then run scripts/figure_fidelity_audit.py to flag uncovered, mismatched or stale reviewed figures. Prefer native TikZ/PGFPlots; when faithful redraw is not achievable, use verified original vector extraction or a high-resolution original crop with explicit provenance. Never invent missing details or trade fidelity for vector aesthetics. New explanatory sketches are labeled, not presented as originals. Use tex-tikz-math (science/geometry/diagrams, figure_clearance.py), latex-book-retypeset, and mathtranslation source-diagram guidance where available. A clean compile, OCR, text fidelity or collision report is NOT semantic fidelity.
6. **Delivery verification (task-specific, one canonical flow).**
   - Normalize prose and statically audit a draft; use the same EOL option (CRLF default, LF when existing project uses LF). Treat source-coverage 95% as a screening threshold, never a waiver for omitted text. NO-SOURCE is unverified, not a pass; a VARIANT must be explicitly and correctly labeled.
   - Build in an isolated fresh work directory; inspect the actual build.json PDF path. A candidate may be copied back as a working proof, not declared final until visual/content checks pass.
   ```bash
   python scripts/normalize_tex.py "<notes.tex>" --in-place
   python scripts/lecture_notes_audit.py "<notes.tex>" --json draft-audit.json
   python scripts/lecture_notes_build.py "<notes.tex>" --passes 3 --strict --json build.json
   python scripts/check_problem_fidelity.py "<notes.tex>" --source "<verbatim-source>" --source "<ledger>" --json fidelity.json
   ```
   Skip text-source comparison only for genuinely source-free material; pass --indexed-exams for indexed originals. Re-read all original figures/formulas/options/code and check each question/solution, not merely the coverage score.
   - For source-bearing figures, fill ledger target locations using the candidate PDF named by build.json. Run the following, using a NEW output directory on each retry:
   ```bash
   python scripts/figure_fidelity_audit.py prepare figure-ledger.json --out figure-comparisons
   # Independently inspect rendered target, record observations, compare against original.
   python scripts/figure_fidelity_audit.py check figure-ledger.json --out figure-check --strict
   python scripts/lecture_notes_audit.py "<notes.tex>" --strict --figure-ledger figure-ledger.json
   ```
   For source-free notes final strict audit omits --figure-ledger. Do not blanket-ignore raster flags: only exact validated original-source crops qualify. Render and inspect all figure pages and representative layout pages, including 0 unresolved references, overfulls, missing glyphs, collisions, cropped labels and malformed choices. After corrections, rebuild and recheck; copy the verified candidate PDF (same bytes) to final destination only after all checks. Existing user-owned PDF is backed up before overwrite. No auto-publishing or silent repair of original-source errors.

---

## Workflows by Task & Source Tier

First classify available materials into **L1 / L2 / L3** (`references/lecture_notes_spec.md` §1.0) so effort matches what the student actually has:

| Source Tier | Typical Materials | Primary Focus |
|---|---|---|
| **L1 完备资料** (真题驱动 + 习题全覆) | 往年真题 + 教材/PPT + 作业/习题集 | 真题频次/分值定优先级 + **习题集题型簇覆盖门禁防漏类**；真题落点表与作业题型簇表并行 + 高频母题与 `method` 精讲 |
| **L2 无真题·课件主导** (详尽讲义) | 仅有 PPT 课件 / 教材 / 少量作业 | **详尽完备的期末复习讲义**：先跑 `extract_pptx.py` 吃透全部文本与公式图，补全 PPT 跳步推导与碎片要点，还原全部课件例题并配足变式 |
| **L3 极简资料** (考纲骨架) | 仅考纲 / 目录 / 零散笔记 | 搭稳核心定义、定理（`keyconclusion`）、通法（`method`）与经典母题/反例，诚实标注来源，不虚构真题 |

| Scenario | Action |
|---|---|
| PPTX slides | `python scripts/extract_pptx.py <slides.pptx> -o <out.md> --media <img_dir>`; inspect exported formula/diagram images visually |
| Homework solutions | Follow `题目复述 -> 前提/模型与符号 -> 逐步推导 -> 求解 -> 量纲/极限/结果检验` with `assets/homework_template.tex` (and `scripts/homework_helper.py` when helpful) |
| Lecture notes (lightweight / L3) | Run `scripts/lecture_notes_scaffold.py init` + `detect_plot_tools.py`, draft directly under the standards above, then run normalize + audit + build |
| Lecture notes (L1 / L2 full project) | Run `detect_plot_tools.py`, build `scripts/source_ledger.py` ledger (L1: past-paper frequency table; L2: PPT slide-weight & example coverage table), then iterate chapter by chapter per `references/lecture_notes_workflow.md` |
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
| `scripts/figure_fidelity_audit.py` | Source/target comparison sheets, semantic ledger, coverage and stale review checks |
| `references/figure_fidelity.md` | Canonical figure reproduction, fallback, and repair workflow |
| `scripts/detect_plot_tools.py` | Detect available vector-plotting backends (`wolframscript`, `matlab`, `asy`, `python/matplotlib`, `gnuplot`, `tikz`) and recommend a 2D/3D dual-track plan |
| `scripts/extract_pptx.py` | PPTX -> Markdown/JSON + slide media extractor (`argparse` CLI) |
| `scripts/homework_helper.py` | Helper for organizing homework problems and solution scaffolds |
| `scripts/normalize_tex.py` | Half-width punctuation, TeX quotes, and UTF-8/EOL normalizer |
| `scripts/convert_options_steps.py` | Convert choice options to `tasks` blocks and method steps to `enumerate` (idempotent; see spec §4) |
| `scripts/lecture_notes_audit.py` | Static source audit (encoding, pairing, sources, red lines, micro-verb calques, math eponyms, figures) |
| `scripts/check_problem_fidelity.py` | Character-coverage verifier comparing note problem statements against source exams/textbooks |
| `scripts/lecture_notes_build.py` / `lecture_notes_scaffold.py` / `source_ledger.py` | Multi-pass XeLaTeX builder, scaffold generator, and source-ledger tool |
| `tests/test_exam_passing.py` | Unit tests (`python -W error -m unittest discover -s tests -v`) |
