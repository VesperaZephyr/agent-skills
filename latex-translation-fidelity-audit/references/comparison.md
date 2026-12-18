## The known error classes to scan

### A. Operator macros (Frob / Nm …)
Readers typically catch **wrong operator names**: a translation that writes
`\operatorname{Fr}`, `\operatorname{N}` instead of the project's defined macros
(`\Frob`, `\Nm`). Per the mathtranslation convention, these macros live in
`mycommand.sty` and are **never edited**; overrides (if any) go only in
`main.tex` via `\renewcommand`. Scan with
`scripts/operator_macro_scan.py <dir>`:
- it flags only the canonical wrong names `\operatorname{Fr}` / `\operatorname{N}`
  (extend `ERROR_PATTERNS` in the script only with evidence — do **not** add
  `Hom`/`Aut`/`Res`/`ord`/`Tr`/`Art`, which are legitimate operator names);
- it also prints the FULL inventory of every `\operatorname{X}` token used, so
  you can eyeball whether any other name should have been a project macro;
- it skips `_scratch`/`backup` copies and reports `found: 0` when clean.

### B. Fraktur fonts (𝔭 𝔪 𝔞 𝔟 𝔮 𝔣 𝔨 𝔬 𝔠 𝔗 𝔄 𝔐 𝔓 𝔔 …)
CFT and most algebraic-number-theory books live in fraktur (prime ideals,
orders, modules, ray class groups). A faithful translation must use
`\mathfrak` for the same letters as the original. Scan with
`scripts/fraktur_audit.py <orig.md> <trans_dir>` (pass the project **directory**,
not a single chapter — the script concatenates all `*.tex` and compares
whole-book vs whole-book; a single chapter would show false gaps):

- It counts every `\mathfrak{X}` single letter in each source and prints
  `letter | orig | trans`.
- Real gaps show as a letter present in the original with high count but
  **absent** in the translation (e.g. `\mathfrak{p}` used 500× in orig, 0 in trans).
- **Single-occurrence "only-original" letters are ~always OCR artifacts** — verify
  before flagging. The classic one: the OCR markdown's `\mathfrak{K}(s)` is really
  `\Re(s)` (real part of *s*) in the original; the translation correctly wrote
  `\Re(s)`. Inspect context with `scripts/show_context.py <orig.md> '\\mathfrak\{K\}'`.

### C. Residual English / untranslated prose
A translation must not leave English theorem-like words in the body
(Theorem / Lemma / Proof / Remark / Corollary / Proposition / Definition /
Example / Exercise / Chapter / Section / Appendix). Scan with
`scripts/residual_english_scan.py <dir>`. It **excludes** hits that are:
- inside a `%` comment,
- a `\bibitem` reference line or a `thebibliography` block,
- inside an intentional `\erratum{…}` correction note
  (e.g. "原书此处误作 Lemma 2.15" — these carry English on purpose),
- a book/article **title** (`\emph{…}` span, or a `\noindent Author: \emph{Title}…
  publisher, pp.` reference entry — these carry English on purpose),
- in a `_scratch`/`backup` copy.

Any remaining hit is a candidate untranslated-prose location to inspect.

### D. Digit / degree mistranslations (the reader's most common catch)
Number-theory books hide degree/exponent errors. Spot-check the formula-heavy
spots by GREP for the *expected* correct forms and confirm they are present:
- Lubin-Tate / local class field theory: `$(q-1)q^{n-1}$`, norm
  `$(-1)^{(q-1)q^{n-1}}$`, `$\deg F = p^{n-1}(p-1)$` — and confirm the
  translation applies the author's own errata (e.g. a `\erratum{}` correcting
  "unless q=2 and n=1").
- Quadratic reciprocity exponent `$(-1)^{(p-1)(q-1)/4}$` and the Legendre symbol
  `(\frac{m}{p})` — the translation may use a custom Legendre macro, so search
  loosely (`Legendre`, `\\Leg`, `(q-1)`, `(p-1)`).
- Pell equation `X^2 - A Y^2 = 1`, Fermat `m=4`, etc. — confirm context matches.

### E. Per-section math-cluster comparison (best-effort)
`scripts/math_cluster_audit.py <orig.md> <trans_dir>` extracts math clusters
locally (whole-book) and normalizes them, then reports clusters unique to each source.
**Read its output as a *spot-check*, not a verdict**: PaddleOCR wraps very little
math in `$…$`, so the "orig-only" set is mostly noise (naming diffs like
`\ldots`↔`\dots`, `\frac`→`frac` residue, superscript fragments, custom-macro
differences). The translation's clusters normalizing to expected forms is the
real signal. See "Normalization" for what it equates.

## The fragile-$ trap (why naive math diff fails)

The translation `.tex` has a **globally unbalanced `$` count** because:
- `\erratum{…}` notes embed `$\Q$`-style math, and
- `\[ … \]` displays sometimes nest `$…$` inside.

So any extractor that tries to **balance `$` globally** across a whole file will
swallow whole paragraphs of prose as "math" and drown the result in noise
(the first version of the audit died this way). **Always extract math LOCALLY**,
per delimiter, with `re.findall` on each pattern in turn
(`\$\$…\$\$`, `\$…\$`, `\\\[…\\\]`, `\\\(…\\\)`) — never a stack/balance loop.

## PaddleOCR markdown artifacts (when comparing against the OCR source)

- **Spaced multi-letter command args**: `\operatorname{o r d}`,
  `\mathrm{G a l}`, `\mathrm{m o n i c}`. Normalize by dropping *all* whitespace
  before comparing (`\operatorname{ord}` ≡ `\ord`).
- **`\Re(s)` misread as `\mathfrak{K}(s)`** (real-part *s*). If a fraktur audit
  shows a lone `\mathfrak{K}`, it is this artifact — confirm the translation wrote
  `\Re(s)`.
- **Sparse / incomplete chapter headers** in the markdown — do **not** split the
  markdown by `#` headers to get per-chapter regions; some chapters (III, V) have
  no header. Align per **section/paragraph**, not by markdown header.
- **`-`-prefixed line-break fragments** occasionally appear; harmless to
  normalization.

## Page drift (compare by section, not by page)

The book-PDF ↔ translation-PDF page mapping is reliable **only at a chapter
start**. Within a chapter the translation reorganizes/merges subsections, so
`translation p(N)` does **not** correspond to `original p(M)` body content even
when chapter titles match. Concrete case: translation `main.pdf` p109
(印刷页 91, "局部 Artin 映射") vs original PDF p106 (Chapter III intro + §1
cohomology of units) — titles match, body does not.

**Protocol:**
1. Anchor each chapter by extracting the original PDF chapter-start page
   (`extract_pdf_text.py orig <p>`) and the translation PDF chapter-start page,
   and confirm the opening definitions/theorems match textually.
2. For body content, compare **by section title / theorem statement**, not by
   paired page numbers. Use the OCR markdown paragraph as the "what should be
   there" reference per topic.

## Normalization (what the math comparator equates)

`scripts/math_cluster_audit.py` normalizes each cluster before comparing:
- strip thin/negative spaces `\, \; \: \!` and `~`;
- strip font commands `\mathbb \mathfrak \mathrm \mathbf \mathcal
  \operatorname \text \textbf \mathit \mathsf \mathscr`;
- **strip single-letter macros** `re.sub(r'\\([A-Za-z])', r'\1', s)` so
  `\Q` ≡ `\mathbb{Q}`, `\C` ≡ `\mathbb{C}`;
- remove all braces `{ }` and all whitespace.

This makes `\mathbb{Q}_p` (orig) and `\Q_p` (trans) compare equal, as they must.

## The `is_math` double-gate (to avoid prose false positives)

A raw `$…$` extractor pulls in prose. Keep a cluster only if:
1. it contains a maths signal char (`\ _ ^ 0-9 + - * / | < > . ~ = ( ) [ ]`) **or**
   a Greek letter; **AND**
2. it does **not** contain ≥3 English words of length ≥3 (otherwise it is prose
   wrapped in stray `$`, e.g. `$\mathit{the following lemma}$`).

