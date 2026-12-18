# Braids, octahedra and chain homotopies

Read the scan first. Make separate records for each original, reflected view, braid and cap. For each edge record panel, occurrence IDs, tail, head, shaft, full label, side and evidence crop. Check repeated boundary edges after mapping corresponding vertices. Compare centers, spokes and shaded faces independently. A detached label can survive arrow deletion. Anchor labels to paths when possible and keep shading behind arrows.

Trace each strand through crossings and extrema to both ends. Distinguish junctions from crossings. Check shifted objects and arrowheads on each arc, especially the last partial period. Choose several interior vertical cuts away from joins, tangencies, crossings and arrow decorations. Compare intersection counts against the printed source.

For homotopies verify diagonal direction, dashed style, signs, shifts and zero maps. Inspect subscripts on nodes and arrows at reading size and enlarged, including both ends of each row. Increase local spacing or shift labels away from shafts while preserving association. Use node font options inside math mode. Rebuild and inspect neighboring lines and pages.

## Vector PDF checks

Run `python scripts/check_diagram_panels.py FINAL.pdf panels.json` using PyMuPDF. Example UTF-8 JSON for one Iversen layout

```json
[
  {"id":"braid","page":348,"rect":[70,100,410,166],"cuts":[[147,4],[201,4],[297,4],[335,4]]},
  {"id":"upper","page":348,"rect":[70,266,235,390],"words":["qg","fd","pj","ic","A•","d","i","f","c"]}
]
```

Each cut gives x and expected count. Output includes measured y values. Use unrotated PyMuPDF points from top left and physical pages starting at 1. Relocate after reflow. Exit 1 flags discrepancies. Stroked lines and cubics are counted. Duplicate strokes, clipping, decorations and outlines can distort counts. Inspect unexpected y values. Word checks use NFKC and ignore placement and font. Verify typography visually. Scans require direct inspection.

The named_edges helper extracts simple TikZ draw commands with named endpoints, explicit -> or <- and straight connectors. Compare each panel separately to its source edge list. Check multiplicity, macros, styles and curved paths manually.

Run check_label_collisions.py on affected pages. REAL means a bounding-box candidate including possible whitespace. Check actual ink against curves, subscripts, stroke widths and heads. Record false positives with page, word and crop. Do not increase margins to clear them. Inspect near misses too. The first shifted Y on revised Iversen physical page 348 remains a box hit with visible clearance.

## Regression

Run `python tests/test_iversen_panels.py BEFORE.zip AFTER.pdf AFTER_CH11.tex` with the 357-page retypesets. The backup contains chapters/ch11.tex and the old named PDF. The old upper cap lacks D to B and lower lacks B to C. Each corrected cap has four directed rim edges and four spokes. The braid changes from two strands to four. Synthetic arcs test actual contact and chord false alarms. These counts are case-specific. Inspect the homotopy on physical page 347 and cone diagram on 349 separately.

## Matrix baseline

- Regression: python tests/test_iversen_matrices.py BOOK_ROOT on Iversen's 357-page baseline. PDF pages 32, 38 and 39 cover Cyl contact and matrix collisions. ch01 lines 1047 and 1390 are respectively a printed anomaly and a transcription error. Page 38 requires distinct 4 by 2 matrices despite equal dimensions. Page 349 requires a separate endpoint review. Never reuse these page numbers after repagination.
