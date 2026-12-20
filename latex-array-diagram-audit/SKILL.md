---
name: latex-array-diagram-audit
description: >-
  Audit and repair commutative, morphism, element-chase and complex diagrams against a published source
  PDF, including diagrams hidden in array/aligned/matrix or macros. Covers node/edge fidelity, readable
  layout, evidence capture and final-PDF regression; ordinary formula matrices are classified rather than
  mechanically redrawn.
metadata:
  agent_created: true
---

# Commutative & Arrow-and-Node Diagram Audit

Verify node positions, directed edges, arrowheads/tails/shafts, and full labels independently against the published source PDF, then verify on the final compiled pages. Successful compilation, "box-shaped" appearance, or mathematical equivalence alone never certifies diagram fidelity.

For source discovery, typewritten originals or ambiguous edges, follow [source reading](references/source-diagrams.md) before interpreting the target. Check formula and code regions, neighboring pages and same-edition glyph samples.

## Routing & Scope

- **Single diagram authoring/repair**: establish source node grid and edge specification first; read [references/layout-review.md](references/layout-review.md) for complex layouts.
- **Continuous or whole-book review**: read [references/review-workflow.md](references/review-workflow.md) to build dual source/target inventories, stable diagram IDs, independent evidence states, and frozen-PDF batch review.
- **Complex diagram traps** (repeated objects, element chases, 3D crossings/occlusions, outer continuations, ineffective column-spacing edits): read [references/continuous-review.md](references/continuous-review.md).
- **Visual occlusion & draw order** (native TikZ / 3D / white-halo z-order, floating arcs, dead halos, label clearance): read [references/continuous-review.md#visual-occlusion-and-z-order](references/continuous-review.md#visual-occlusion-and-z-order).
- **Evidence & repair tooling**: read [references/reusable-tools.md](references/reusable-tools.md) and select tools along `inventory -> freeze -> crop -> exact repair -> explicit page-pair regression` (single-diagram jobs need not run the whole pipeline).
- **Scanned handwritten complex diagrams**: read [references/continuous-review.md#handwritten-diagrams](references/continuous-review.md#handwritten-diagrams) (full diagram + layered crops + endpoint crops).
- **Image display failures**: verify the path and viewer once and retry; if still unavailable, follow [references/no-vision-verification.md](references/no-vision-verification.md) to report structural, PDF-geometric, and direct-visual checks separately and mark unviewed details unresolved.

Translation (`mathtranslation`) and re-typesetting (`latex-book-retypeset`) share these rules while keeping each project's own generator, encoding, EOL, and build conventions. Never generalize one book's folio offset, DPI, column spacing, or pass count into a universal rule.

## Source-First Node & Edge Specification

The published source PDF is the visible ground truth; original TeX/OCR and mathematical semantics assist location and triage only. Inspect the source before opening the frozen target; never infer "source truth" from the draft. Index repeated occurrences of the same object by position.

### Mandatory Pre-Code Inventory & Anti-Silent-Simplification Rule

Before writing any `\begin{tikzcd}` (or repair proposal), list the complete inventory explicitly:

1. **Panels & connectors**: total panel count and inter-panel symbols (`+`, `=`, `\sim`, `\rightsquigarrow`, `\text{and}`).
2. **Nodes**: every occurrence indexed by `(row, col)` (including empty slots, dots `\cdot`, zeros, `\vdots`/`\dots` boundary continuations) and declared total node count `N`.
3. **Directed edges**: each edge as `src -> dst | geometric tip direction | head_layers (0/1/2) | tail/shaft/head style | full label | label side`, plus declared total edge count `E`. Explicitly count chevrons at the target tip (`0` = headless `equal`/`dash`, `1` = plain arrow, `2` = `two heads`) before choosing the `tikz-cd` option; `two heads` omissions are the #1 silent semantic defect.

Never silently drop a panel, column, internal node, outer curved arrow, or semantic modifier just to make a diagram compile or look less crowded. Never fabricate labels or center nodes absent from the source. If a figure exceeds `tikz-cd` expressiveness (e.g., braid/knot diagrams or ultra-dense non-grid geometry), emit `% UNSUPPORTED_COMPLEX_DIAGRAM` and stop rather than simplifying it away.

Check every diagram across five dimensions:

| Dimension | Mandatory Checks |
|---|---|
| Nodes | Every occurrence, scripts, empty cells, zeros, full rows/columns, direct-sum/ellipsis markers; never swap element-chase diagrams for object complexes |
| Edges | Exact source and target cells, geometric direction, hook tail / double head / equal / headless dash, solid vs. dashed shaft, parallel/curved arrows, crossings vs. junctions |
| Labels | Full text and TeX structure, minus signs, `0`/`id`/`+1`, degree/filtration markers, hats, compositions, `?`, existence/uniqueness markers, label side (`'` swap) |
| Boundaries | Leading/trailing zeros, vertical/horizontal ellipsis bands, outermost diagonal continuations, non-node boundary stubs; check every panel separately |
| Rendering | Local + global style overrides, label collisions with nodes/heads/tails, visual occlusion & draw order (`z-order` of `fill=white` halos painted after strokes and before text), floating arcs, dead halos, final font size, page breaks, clipping, and neighboring diagrams |

Record physical pages separately for source and built PDF using nearby prose/nodes (AUX statement pages do not guarantee a proof's diagram lands on the same page). Environment counts, arrow counts, matching totals, or assigned ranges never establish completed review coverage.

## Drawing Method & Effective Style Verification

Prefer `tikzcd` for general arrow-and-node diagrams, preserving source grid, empty cells, and zero rows/columns. Do not build
diagrams out of `array` by default, and do not mechanically rewrite ordinary formula matrices or tables. Classify every candidate
in the actual compiled chain: `array`/`aligned`/`matrix`/`CD`/`xymatrix`, TikZ, custom macros, and stray arrows.

`r/l/u/d` express geometric displacement from the current cell; check explicit `from`/`to`, reversal options, and named nodes rather than guessing from reading order. Verify that every explicit `from=1-1,to=2-2` cell exists (including for `phantom` arrows).

| Source Style | Standard `tikz-cd` Form | Watch-outs |
|---|---|---|
| Injection / embedding | `\arrow[r,hook]` / `hook'` | Hook at source, head at target; `hook'` flips hook side only, NOT direction |
| Cofibration ($\rightarrowtail$) | `\arrow[r,tail]` | Never replace with plain arrow or `hook` |
| Surjection / Fibration ($\twoheadrightarrow$) | `\arrow[r,two heads]` | Confirm double head actually renders |
| Weak equivalence / trivial cofibration ($\sim$ or vertical $\wr$) | `"\sim"` / `"\sim" sloped` / `"\wr"` | Beware MinerU misreading vertical `\wr` as `\zeta` or `\ell`; never copy OCR blindly |
| Equality / identity 1-morphism double line | `\arrow[r,equal]` | Confirm headless double line; **do NOT add chevron tips (`Rightarrow`) just because a 2-cell label like `\Downarrow \epsilon` sits nearby in a pasting diagram** |
| 2-morphism / natural transformation ($\Rightarrow$) | `Rightarrow` | Only when the double shaft visibly has an arrowhead tip; for arrow-to-arrow 2-cells, name 1-morphisms `""{name=F}` and use `from=F, to=G, Rightarrow` (never bury in an `equal` edge) |
| Barred / ticked arrow (profunctor / module) | `postaction={decorate}, decoration={markings, mark=at position 0.5 with {\draw[solid] (0,-2.5pt)--(0,2.5pt);}}` | Never omit the vertical tick across the shaft; use `postaction` so the `decoration` does not wipe out the `tikz-cd` arrowhead (requires `\usetikzlibrary{decorations.markings}`) |
| Pullback / pushout corner mark ($\lrcorner$ / $\ulcorner$) | `\arrow[dr,phantom,"\lrcorner",very near start]` | Anchor inside the square via a `phantom` diagonal arrow; **verify exact count, opening orientation (`\lrcorner` vs `\ulcorner`), and quadrant against the source**—never add extra marks or hang outside a vertical arrow |
| Headless line | `\arrow[r,dash]` | Do not confuse `dash` with `dashed` |
| Dashed morphism / lift ($\dashrightarrow$) | `\arrow[r,dashed]` | Verify both dashed shaft and arrowhead; often paired with `crossing over` |
| Parallel / adjoint morphisms | `shift left=0.7em` / `shift right=0.7em` | Pair with `row sep >= 3em`; never emit two unshifted identical-direction arrows |

A `\hookrightarrow` glyph inside a label does not change edge style; a trailing `rightarrow`, `every arrow`, or project macro can silently override `hook`. Confirm effective heads/tails on the real compiled PDF.

### `tikz-cd` Pass@1 Engineering Guardrails

- **Explicit coordinates for sparse / non-rectangular grids**: For triangles with empty slots, pentagons/hexagons, pushout-products, 8-node proof diagrams, and 3D cubes, prefer `from=r-c, to=r-c` (verify each `(r,c)` cell exists first) instead of mentally chaining long relative steps like `ddd`/`urr` that trigger `No shape named tikz@f@...`.
- **`standalone` shell & empty-cell discipline**: Do not wrap `\begin{tikzcd}` inside `\[ ... \]` in `\documentclass{standalone}` (triggers `Bad math environment delimiter`); use `\documentclass[tikz]{standalone}` or `border` with `\begin{tikzcd}` directly. Empty cells generate no TikZ node—never place relative arrows (`\arrow[r]`/`\arrow[d]`) inside or pointing to an empty cell (`No shape named tikz@f@...`); use populated cells and `from=r-c, to=r-c`.
- **Brace-protect pgfkeys special characters in labels**: Whenever a label contains `,`, `[`, `]`, or `=`, wrap it in braces inside quotes (e.g., `"{E(u,v)}"`, `"{[03]}"`, `"{f=g}"`) to prevent pgfkeys parsing failures.
- **Curved-arrow & long-label collision prevention**: On symmetric outer arcs or crossing curved edges (`bend left`/`bend right`), move labels off default `pos=0.5` using `pos=0.2` or `near start` onto the outer convex side. For long labels (`\operatorname{Hom}`, `Lan_K`, iterated tensor products), start `column sep` at `3.5em`–`4.5em`.
- **Anti-inertia arrow-tip checks**: Verify exact pixel tip direction on every arrow in exact couples ($\beta: D \to E$, $\gamma: E \to D$), spectral sequence differentials $d_r$ (homological vs. cohomological grading), and multi-column contravariant/adjoint vertical arrows.
- **Native `tikz-cd` 3D cubes (`crossing over`)**: `tikz-cd` natively supports `crossing over`—do not abandon `tikz-cd` for ordinary 3D cubes. Draw back/bottom/dashed hidden edges inside the matrix first, then draw foreground crossing edges at the **end** of the matrix with explicit coordinates:
  ```tex
  \arrow[from=2-1, to=2-3, crossing over, "f" near start]
  \arrow[from=1-2, to=3-2, crossing over, "g" near end]
  ```

Regular rectangular clipped lattices, spectral sequences, or arbitrary-angle 3D perspective polyhedra may use native TikZ when that model
genuinely matches the source (never force `tikzcd` by dropping non-node boundary segments, and never assume an infinite grid).
See [references/continuous-review.md#边界裁切与原生tikz](references/continuous-review.md#边界裁切与原生tikz). Always keep an editable vector
implementation; never substitute raster screenshots for morphism diagrams.

## Curved and multi-panel diagrams

For braids, octahedra, reflected diagrams and chain homotopies follow [curved-panel checks](references/curved-panels.md). Trace
strands to both ends, compare directed boundaries and spokes independently of labels and shading, and inspect signed diagonals
and subscript clearance on the final PDF. Use scripts/check_diagram_panels.py with source-derived cuts and labels. Review
collision candidates and unflagged near misses visually.

## Final Acceptance

### Matrix labels and products
- Inventory literal matrices and simple macro uses in actual input order with python scripts/check_matrix_shapes.py INPUTS...
  --out shapes.json. Use the project reader or recorder to select INPUTS. Review each adjacent product for compatible inner
  dimensions, output shape, row order, signs, entries and operator scope. Adjacent expressions can be separate objects. A
  mismatch in the printed source is a source query, never an automatic repair.
- Compare each repeated matrix macro at every use to the printed page. Distinguish a column used as a section from the other inclusion. Check exact edge endpoints, orientation and tails even when no geometric collision fires.
- Run python scripts/check_matrix_fences.py FINAL.pdf --out fences.json alongside check_label_collisions.py. Compare full
  delimiter extents against other matrices and foreign glyphs, including labels above and below parallel arrows. Inspect flagged
  crops and every matrix-bearing diagram visually at reading size and enlarged. Verify the fixed PDF again. These scans generate
  candidates only. They cannot parse arbitrary expansions or detect every delimiter font, outline, raster, nested block or vector
  overlap. Report unsupported and unmatched regions. No hit is not clearance.
- For edition-specific panel and matrix regression commands see [curved panels](references/curved-panels.md).

1. Every source diagram and compiled-chain candidate is mapped and classified (accounting for omitted diagrams, added explicit diagrams, and unexpanded macros).
2. Every node, edge, and full label has source evidence; notation choices, suspected source errors, and unresolved line styles are logged separately.
3. Repairs are integrated serially and built via the project's actual build entry with 0 diagram errors, 0 missing glyphs, 0 new overfulls, and 0 undefined references.
4. Every repaired diagram and pagination-affected neighbor is verified on the final PDF (prior conclusions carry over only via confirmed page-pair/pixel continuity).
5. The final report binds exact final PDF SHA-256, page count, per-diagram evidence, and all unresolved items. Exported images do not prove visual inspection; 600 DPI adds no detail to low-res scans; preserve failure evidence, backups, and interruption checkpoints.

## Bundled Resources

- `references/review-workflow.md` — dual-inventory coverage and repair-closure workflow.
- `references/continuous-review.md` — complex diagram traps, same-family defect adjudication, handwritten diagrams (`#handwritten-diagrams`), and clipped-lattice TikZ (`#边界裁切与原生tikz`).
- `references/layout-review.md` — readable layout, spacing, and multi-panel geometry review.
- `references/no-vision-verification.md` — honest structural/geometric evidence procedure when image viewing is unavailable.
- `references/reusable-tools.md` — CLI usage for the bundled review/repair scripts.
- `scripts/inventory_diagrams.py` — inventory `tikzcd`, `array`/`aligned`/`matrix`/`CD`/`xymatrix`, and macro diagram candidates across compiled sources (with non-adjudicating `heuristic_hint`).
- `scripts/count_diagrams_by_section.py` — per-section diagram count breakdown.
- `scripts/freeze_review_pdf.py` — freeze a hashed read-only PDF snapshot for parallel review.
- `scripts/compare_pdf_pages.py` — hash-bound source vs. final explicit page-pair comparison images.
- `scripts/apply_exact_repairs.py` — hash-checked, count-verified, backup-first exact text repairs preserving BOM and EOL.
- `scripts/check_label_collisions.py` — detect glyph/word label-to-node/arrow bounding-box collisions, text-to-text overlaps, and PDF draw-order (`seqno`) occlusion (`drawn_over_halo` / `occluded_by_fill`) on rendered PDFs.
- `scripts/scan_diagram_defect_families.py` — locate candidate same-family diagram patterns (`F1`–`F6`, covering both `\ar` and `\arrow`) for manual verification.
- `scripts/generate_clipped_lattice.py` — helper for clipped rectangular lattice TikZ diagrams.
- `tests/test_review_tools.py` — unit tests for the review and repair tools (`python -m unittest discover -s tests -v`).

The master of `references/source-diagrams.md` is in `latex-array-diagram-audit`.
Synchronize its standalone copies in `mathtranslation` and `latex-book-retypeset`
and check all three digests together.
