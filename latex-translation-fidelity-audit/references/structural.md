## First: structural & cross-reference fidelity (cheapest check, highest yield)

Do this **before** any math diff. Polish prose in a book that is missing a whole
section is wasted work, and none of the lexical scans below can see a missing page.

### F1. Section-count parity with the original ToC ← start here

Count the translation's `\section{}` per chapter and compare with the original
book's table of contents. **An entire section can be missing** and nothing else
detects it: both PDFs look complete, the page count is plausible, and the
translation's own in-text references to the missing section compile to dead numbers.
Real case: a Chapter VI translation stopped at §5 while the original has §6 and §7 —
~26 printed pages, 42 numbered items, 42 exercises — **and 7 references to that
missing content were already sitting in five other chapters.**

```
python section_parity.py <project_dir> [--expect "I=6,II=5,III=8,..."]
#                                               ^ read the counts off the original ToC
```

### F2. Bare (never-hyperlinked) cross-chapter references

A hand-made translation routinely types references as plain text: `\S V.3`,
`§VI.7.2`, `习题~VI.6.5`, `[VI.6.16]`, `定义~VI.6.12`, `[8.8, 9.1, III.1.4, VI.6.16]`,
`Exercises VI.4.13 and VI.4.14`, `[VI.7.11, §VII.2.3]`. The PDF *looks* right — the
digits are correct — but they are dead text: no hyperlink, and they do not follow
renumbering. Expect 50–100 spots in a 600-page book; **square-bracket exercise hint
blocks are the densest source** ("[§2.4.3, 4.15 4.16, §IV.6.3]").

```
python aux_number_map.py <project_dir>           # printed number -> label map
python xref_bare_scan.py <project_dir> report    # dry run; read the table
python xref_bare_scan.py <project_dir> apply     # rewrite as \ref (keeps CRLF)
```

Each number needs a *disposition*. The script encodes the ones that mattered:
`§`/`\S` prefix → subsection, else section; a preceding 习题 / Exercise(s) / 定义 /
定理 (Chinese **or** English) → exercise / theorem-like; inside a `[...]` hint block →
exercise (the book's convention); near an existing `\ref{ex:…}` → exercise; otherwise
subsection → theorem → exercise. **Check the ambiguous ones against the original
English** — one bracket can mix kinds, e.g. `[VI.7.11, §VII.2.3]` is exercise +
subsection. Rewrite rule: section/subsection refs become a plain `\ref{label}`
(which carries the chapter number); theorem/exercise refs keep a *literal* chapter
number, `VI.\ref{label}`, because their printed number omits it.

### F3. ★ The number map must come from the PRINTED number, not the hyperref anchor

This trap makes a naive implementation look correct on the chapter you happen to
test with, and wrong everywhere else. Raw `.aux`:

```
\newlabel{def:companion-matrix}{{7.4}{118}{...}{theorem.6.4}{...}}
                                 ^^^                       ^^^^^^^^^
                       printed number                    anchor
```

- **field 1 = `7.4`** — what the book prints; the theorem counter is reset per
  **section**.
- **field 4 = `theorem.6.4`** — the hyperref anchor; the `6` is the **chapter**
  number.

In §VI.6 the two coincide (section 6 == chapter 6), so an anchor-derived map passes
the smoke test; in §VI.7 every single entry is off by one. **Always take field 1.**
Two more traps in the same line: field 3 may contain a nested `\texorpdfstring{…}{…}`,
so the "obvious" regex `\\newlabel\{..\}\{\{..\}\{..\}\{..\}\{..\}\}` truncates —
parse with brace-balanced scanning (backslash-aware, `\{` does not open a group);
and the entry `<label>@cref` must be skipped or it double-counts.

The only reliable way to tell a theorem-like label from an exercise label is the
**counter name** in the anchor (`theorem` vs `probctr`) — not the number shape, since
both print as `sec.item`. In one project 72 labels were shared across both counters
in the same section, so shape alone is genuinely ambiguous.

### F4. Exercise-heading integrity

Every `\section` in the original ends with an *Exercises* heading, and a translation
may render it in five different shapes — several broken:
`\subsection*{习题}` alone (no ToC entry, no anchor); `\begin{center}\textbf{习题}\end{center}`
(foreign style, no ToC entry); a bare `\addcontentsline{toc}{subsection}{习题}` with
**no visible heading at all**; the heading and the `\addcontentsline` on one line; or —
in one real case — **no heading whatsoever** for a section carrying 19 exercises
(the original's page 543 clearly shows `Exercises`; it was a typesetting omission).
`section_parity.py` flags the missing-heading case; fix the anchor/ToC side with the
`latex-bookmark-anchor-audit` skill.

### F5. Residual untranslated *titles*

The body scans (class C below) do not look at headings. Scan titles separately:

```
grep -n '^\\section{[A-Za-z]' chapters/*.tex
```

Real finds: `Short march through applications of Galois theory` → `Galois 理论应用简述`;
`Hom and duals` → `Hom 与对偶`. **Expected false positives**: titles that legitimately
begin with mathematics (`$\End$`, `PID $\Rightarrow$ UFD`, `$A_n$`) — 9 of them in one
book, all correct.

### F6. Silently dropped glyphs — `Missing character` must be 0

Not a mistranslation, but a fidelity error the reader experiences as a blank:
`grep -c 'Missing character' build.log` must be **0**. Real case: a bare `≥` (U+2265)
in **index display text** — the Latin roman font has no such glyph, so the character
simply vanished, with only a log warning. Fix by writing `$\ge$`. Watch the *index*
display layer specifically: a `中文@拼音` → `拼音@中文` swap script must carry a guard
that refuses to move bare mathematics (`_ ^ $ \` or a backslash macro) into the
display layer, or it will inject a real error.

### F7. Index staleness — the build will lie to you

If the printed index lags the body, nothing warns. Check which `.ind` xelatex truly
reads against the name texindy writes:

```
grep -o '(\./main[a-z0-9-]*\.ind' build.log | sort | uniq -c
```

Real case: xelatex read `main-main.ind` while the build wrote `main-min.ind` — for a
month. Every "index has N entries" report had been counting the file nobody used, and
the printed index was 522 entries instead of 546 (missing every entry from newly
translated sections). See [build verification](../../mathtranslation/references/build-verify.md#scan-the-log) for the `.ind` naming rule.
Related: a summary line like `grep -c '^\\item' main-main.ind` reporting **0** on a
healthy 546-entry index — xindy indents its `\item`s, so the pattern needs
`'^ *\\item'`. An audit script that silently reports 0 is worse than none.

### F8. New labels: grep for duplicates *before* using them, and re-check `undefined` after

Before introducing a theorem/exercise label in newly written content, grep **all**
chapter files for it — `def:faithful` and `ex:rees-algebra` were both real
collisions. And after appending content, never trust the first compile: a `\ref` to a
label you never defined compiles cleanly and renders as a dead `??` number that is
easy to miss among 2000 references. Verify: `0` fatal errors **and** `0` undefined
references, then spot-check the new numbers in the PDF text.

### F9. Chinese emphasis vs bold — the FandolFang missing bold-shape trap

In Chinese math book re-typesetting (especially `ctex` + `fandol`), theorem-like bodies
typically use Fangsong (`\fangsong` / `FandolFang-Regular`). FandolFang provides **no bold
glyph shape**. Writing `\textbf{中文术语}` inside a definition/theorem body produces a log warning
(`Font shape TU/FandolFang-Regular/b/n undefined, using TU/FandolFang-Regular/m/n instead`),
and the text silently falls back to regular weight — **the intended bolding completely fails
to render on the page**.

Standard Chinese typography convention: term definitions and conceptual emphasis in text
and theorem bodies must use `\emph{中文术语}` (which maps to KaiTi/FandolKai or the project's
emphasis font family), providing a distinct, beautiful glyph contrast against both SongTi and
FangSong. Grep for `\textbf` across chapter bodies and ensure terminology emphasis is written as
`\emph{...}`, keeping `\textbf` strictly for Western numerals/labels or display titles.


