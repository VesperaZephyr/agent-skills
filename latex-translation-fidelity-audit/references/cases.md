## Gotchas hit in practice

- **A whole section can be missing.** Compare section counts with the original ToC
  before anything else. (F1)
- **Bare cross-references are invisible to the build.** `§VI.7.2` typed as plain text
  renders correctly and links nowhere; bracket exercise hints are the densest source. (F2)
- **`\newlabel` field 1 is the printed number; field 4 is the anchor, numbered by
  *chapter*.** An anchor-derived map is right only where chapter == section. (F3)
- **`<label>@cref` double-counts**; **field 3 may nest `\texorpdfstring`** — use
  brace-balanced parsing, not a fixed-group regex. (F3)
- **Theorem vs exercise labels are told apart only by the counter name** in the
  anchor, never by the number's shape. (F3)
- **`Missing character` is a fidelity defect, not noise** — a glyph with no shape in
  the current font is dropped silently. Must be 0; check the index display layer too. (F6)
- **A summary grep can report 0 on a healthy file** — xindy indents `\item`, so
  `'^\\item'` misses everything while `'^ *\\item'` is right. Never let an audit
  metric silently read 0. (F7)
- **The `.ind` xelatex reads may not be the `.ind` you write** — verify from the log. (F7)
- **A `\ref` to a non-existent label compiles cleanly** and leaves a dead `??` among
  2000 references; grep labels for duplicates before adding, and re-check `undefined`
  after appending. (F8)
- **No-image diagram review requires an evidence ledger.** Follow the no-vision
  route above, keep per-edge source evidence and unresolved details, and do not
  mistake OCR text, vector extraction failures, or compilation for a visual pass.
- **Bash heredoc eats backslashes** → every script in this skill is a file; run
  with the managed Python, never `python -c`/`python - <<'PY'`. The shim also strips
  one backslash level from patterns typed *inline*, so a correct regex can test as
  broken — put the pattern in a file.
- **Editing `.tex` must preserve CRLF**: `open(f,'w',encoding='utf-8',newline='')`
  flattens CRLF→LF across a whole file. Write bytes, or pass `newline='\r\n'`, and
  assert the count afterwards.
- **Narrow globs hide references**: scanning only `chapters/ch*.tex` for
  `\includegraphics` misses `preface.tex` / `coverpage.tex`, and deleting a figure
  believed "unused" then breaks the build. Scan every `.tex` in the project.
- **Global `$` balancing fails** → extract locally per delimiter.
- **OCR `\mathfrak{K}` = `\Re(s)`** → not a translation gap; verify before flagging.
- **Within-chapter page drift** → anchor at chapter start, compare body by topic.
- **OCR spaced command args** → normalize whitespace before comparing.
- **Math-cluster "orig-only" noise** → trust it only as a spot-check, not a verdict.
- **`\erratum{}` intentionally carries English** → exclude from residual-English scan.

