---
name: math-lecture-notes
description: Write, organize, or rewrite advanced Chinese mathematical lecture notes and reading notes in LaTeX (AJbook / standard book templates) for graduate and upper-undergraduate readers. Enforces modern mathematical monograph prose: modular theorem/definition environments, counterexample-driven motivation, complete reproducible proofs, idiomatic Chinese mathematical compound sentences, anti-calque micro-verb discipline, universal eponymous-surname convention, English half-width punctuation, precise cross-references, and automated static + build verification.
metadata:
  version: "1.3.1"
  license: "MIT"
---

# Advanced Chinese Mathematical Lecture Notes (`math-lecture-notes`)

Author, expand, or rewrite graduate and upper-undergraduate Chinese mathematical lecture notes (real/functional/complex analysis, Riemann surfaces, algebraic topology, algebraic geometry, etc.) in the style of Chinese adaptations of Folland / Conway / Stein / Forster: **high signal-to-noise ratio, modular rigor, zero skipped proof steps, sharp counterexamples and remarks, zero AI filler, and zero English-to-Chinese calques**.

## Fast Routing

| Need | Reference / Command |
|---|---|
| Start a new chapter or rewrite existing notes | [references/workflow.md](references/workflow.md) |
| Prose voice, proof granularity, anti-calque micro-verbs & anti-patterns | [references/style-guide.md](references/style-guide.md) |
| AJbook / XeLaTeX / `ntheorem` / punctuation rules | [references/latex-conventions.md](references/latex-conventions.md) |
| Figures & diagrams (TikZ / `tikzcd` / local Mathematica) | [references/figures-and-diagrams.md](references/figures-and-diagrams.md) |
| Multi-agent independent 3-track review (coverage / rigor / style) | [references/multi-agent-review.md](references/multi-agent-review.md) |
| Before/after rewrites of typical LLM defects | [examples/before-after-comparison.md](examples/before-after-comparison.md) |
| Complete model LaTeX section | [examples/sample-section.tex](examples/sample-section.tex) |
| Render 3D surfaces / complex figures via local Mathematica | `python scripts/render_mathematica_fig.py <script.wl>` |
| Static TeX audit (punctuation, prose, micro-verb calques, eponyms, term drift, proof bleed) | `python scripts/audit_math_notes.py <path> --strict` |
| One-command `xelatex + biber` build & log verification | `python scripts/build_and_verify.py <main.tex>` |
| Run skill unit tests (`tests/test_audit_math_notes.py`) | `python -W error -m unittest discover -s tests -v` |

## Core Four-Stage Workflow (Mandatory)

Full details live in [references/workflow.md](references/workflow.md):

1. **Stage 0 — Project reconnaissance, intra-chapter alignment, prerequisites & coverage matrix**
   - Inspect the project's main `.tex`, `.cls` (e.g., `AJbook.cls`), `.sty` (`mycommand.sty`), and `.bib` to lock available environments, macros, and citation keys.
   - **Read existing sibling sections first**: when extending or revising an existing chapter, read preceding `.tex` files in the same chapter to lock terminology (`共变`/`协变`, `射影有限`/`投射有限`, `原像`/`原象`), notation, and math spacing.
   - **Confirm prerequisites**: briefly confirm prerequisite scope with the user; put recurring background in an appendix with `\ref` links; **never silently skip whole chapters of the main reference**.
   - **Source coverage matrix (superset discipline)**: for classic concise references (Folland, Forster, Rudin, Szamuely), inventory every section, core theorem, proposition, and example so the notes contain **at least as much mathematical substance** as the source.
2. **Stage 1 — Modular outline**
   - Keep classical section titles; map definitions, theorems, propositions, corollaries, examples, remarks, and cross-reference dependencies.
   - Split chapters with 8+ sections into logical `.tex` modules (`\input{...}`) and write in balanced batches.
3. **Stage 2 — Batch drafting**
   - Follow [references/style-guide.md](references/style-guide.md) and [references/latex-conventions.md](references/latex-conventions.md).
   - Write complete, reproducible proofs with explicit structural markers (`\textbf{第一步}:`, `\textbf{必要性}:` / `\textbf{充分性}:`, `(1)$\implies$(2):`) in natural Chinese mathematical compound sentences.
   - Use English half-width punctuation (`,` `.` `:` `;` `(...)`); reserve `、` strictly for parallel Chinese phrases (never directly between two `$...$` formulas).
4. **Stage 3 — Three-track independent review & automated gates**
   - Run independent 3-track review per [references/multi-agent-review.md](references/multi-agent-review.md) (coverage & structure / mathematical rigor / style & readability; in single-agent mode, run three distinct self-review passes with an explicit coverage checklist).
   - Run `python scripts/audit_math_notes.py <target> --strict` to zero out punctuation, `ntheorem`, untitled environments, micro-verb calques, transliterated eponyms, telegraphic prose, term drift, and proof bleed. **A green script is a floor, never a substitute for native mathematical blind-reading.**
   - Run `python scripts/build_and_verify.py <main.tex>` and require 0 `xelatex`/`biber` errors, 0 undefined refs/citations, and clean PDF bookmarks.

## Six Non-Negotiable Red Lines

1. **Modular environments with explicit `[Title]` and clean boundaries**: never bury core definitions or theorems in unstructured prose; every `definition`, `theorem`, `proposition`, `corollary`, `lemma`, and `example` must carry a clear bracket title `[...]`. Never leak proof-internal notation into a theorem statement; use `definition-proposition` / `definition-theorem` / `definition-corollary` + standalone `proof` whenever properties are proved alongside a definition.
2. **No flashcard-style statements**: write full quantifiers, hypotheses, and notation; whenever an environment states 2+ distinct conclusions or parallel definitions, enumerate them cleanly with `\begin{enumerate}[(1)]` or `itemize`.
3. **No compressed proof outlines or patch-only rewrites**: expand difficult proofs and `example` calculations fully; multi-item statements require matching `(1)/(2)` or `\textbf{...}` markers in `proof`; **end `proof` immediately upon QED** — move extensions or alternative proofs to `remark` or subsequent text.
4. **Eliminate English-thought-to-Chinese micro-verb calques, telegraphic fragments & transliterated eponyms**:
   - Models often think in English math idioms before emitting Chinese. Strictly avoid:
     - `identify A with B` -> `将 $A$ 与 $B$ 等同 / 视作 / 给出同构` (**never `识别为`**);
     - `write ...` (introducing notation/expressions) -> `记 / 令 / 写作 / 写下` (**never `我们写 $f = ...$`**);
     - `vanish` -> `为零 / 恒为零 / 以 d 阶为零` (established terms `消没定理` / `消没闭链` and cohomology `消没` remain standard); `vanish at infinity` -> `在无穷远处消失` (**ban `湮没`**);
     - `send x to y` -> `将 $x$ 映到 / 映为 $y$` (**never `送到`**);
     - `preserve` / `respect` -> `保持 / 与……相容` (**never `保存测度/均值/内积/范数` or `尊重`**);
     - `up to ...` -> `在……意义下(唯一) / 相差……` (**never `直到一个同构`**);
     - `observe` -> `注意到` (**never `观察到`**); `Indeed` -> `事实上`; `well-behaved` -> `性质良好 / 良态`; `admit` -> `允许 / 具有 / 存在`; `enjoy` -> `具有 / 满足`; `pre/postcomposition` -> `右复合 / 左复合`; `in terms of` -> `用……表示` (**never `在……的条款中`**); `w.l.o.g.` -> `不妨设 / 不失一般性` (**never `不损失一般性`**).
   - **Terminology & universal eponymous-surname rule**: on terminology school conflicts, **Banana Space (`bananaspace.org`) takes precedence**; algebraic `form` accepts either `型` or `形式` (keep consistent per book; differential/modular forms remain `形式`). Keep **all non-Chinese mathematician surnames untranslated** in mathematical proper nouns (`Hilbert 空间`, `Banach 空间`, `Riesz 表示定理`, `Grothendieck 群`, `Hodge 猜想`, `Abel 群`, `Noether 环`, `Cauchy 序列`, `Lie 群`, etc. — never `希尔伯特空间`, `巴拿赫空间`, `阿贝尔群`, `李群`, `Abelian 群`); Chinese mathematicians keep Chinese characters (`陈类`, `周群`, `华罗庚引理`).
   - Preserve natural Chinese mathematical compound sentences (`设……, 由……, 从而……, 故……`); never chop one logical chain into telegraphic 10-character sentences.
5. **Zero AI filler & defensive fluff**: keep genuine mathematical hypotheses; delete empty meta-phrases (`需要注意的是`, `值得注意的是`, `总的来说`, `综上所述`, `奠定了坚实的基础`).
   - **Document scope overrides conversational Writing style defaults** wherever configurable. Use explanatory colons, semicolons, direct contrasts and negations for definitions and counterexamples. Low verbosity must never compress a reproducible proof.
   - Keep delivery disclosures in chat. State hypotheses once per scope and proved claims directly. Never substitute covert hedges, reader assignments or vague cautions for a judgment or proof. Unless explicitly asked to abbreviate, supply the missing reasoning. Review DEFENSIVE_HEDGE using the deletion test in the style guide and the five worked rewrites in the comparison file.
6. **Never skip static audit, native blind-read, or build verification**: every delivery closes with `audit_math_notes.py --strict`, human-grade readability verification, and zero-error `build_and_verify.py`.
