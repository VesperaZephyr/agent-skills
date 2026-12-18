## Analysis books and Japanese originals

Use a clean scratch build with the actual entry, index and recorder. Compare the delivered PDF hash and page count to the report before using an old AUX or LOG. Record font substitutions. Check Japanese names, kana, index entries and missing glyphs on the target machine. Never overwrite a release with a fallback-font proof.

For a project using literal hierarchical tags, run from the build directory (S points to the scripts folder):

    python "$S/review_explicit_tags.py" main.tex --fls main.fls --pdf main.pdf --edge 0.84 --explicit
    python "$S/audit_latex.py" . --entry main.tex --fls main.fls --analysis-layout --source-lang ja --strict

Calibrate the edge on odd and even pages. It is the minimum right edge of a parenthesized number as a fraction of page width. Inspect prose references near that edge, split glyphs and unrecognized numbers. This check assumes one pass through section files in reading order, numeric tags like 1.10.10 starting at 1 per prefix, and eq:<number> labels when used. Compare the count to the original independently. Repeated inputs, interleaved parent and child content, custom numbering, suffixes, left tags and scanned pages require a separate source ledger. An AUX match alone misses duplicate unlabelled tags. Inspect each outer row of align and gather. Use nonumber or notag for continuation rows, or equation with aligned for one shared number. Preserve the original label. Confirm the printed order, position and reference destination visually.

After changing the text width inspect all box diagnostics. book_build records point ranges and estimated file context. Confirm against the log because parentheses and wrapped paths can mislead. Badness 10000 for an underfull vertical box requires review even with an overfull waiver. Check neighboring pages for stretched display glue. Trial allowdisplaybreaks[3] and raggedbottom on long derivations, keeping inseparable rows together. Compare bottom margins, page turns and orphaned connecting words. Prefer a single measured line where it fits. Check intertext chains and nested aligned columns. Preserve mathematical groups and explanatory clauses. Avoid global shrinking and automatic joins across numbered displays.

Compare each chapter opening through the first section against the printed page, including introductory paragraphs. Review 作用素, 系, 円板, 最大函数, 超函数 and kana enumeration in context, including index and references. Distinguish distributions from hyperfunctions. Preserve quotations, names and source bibliographies. Record apparent source errors with page evidence and any authorized correction.
