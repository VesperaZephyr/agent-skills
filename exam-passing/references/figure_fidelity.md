# Source figure fidelity: reconstruct, inspect, repair

Use for lecture notes, homework, mock exams, problem banks, or reviewing existing notes. A pretty vector image, a clean compile and a plausible solution do not establish source fidelity. This workflow takes precedence over the ordinary vector-only preference where an accurate source crop is necessary.

## 1. Inventory before drawing

Read the actual original PDF/slide/scan at readable resolution. OCR, extracted labels, old AI output, existing TikZ and solutions are secondary. Inspect whole source pages for unlabeled figures, answer options, multipart panels, captions, split and inline graphics. Enumerate independent panels with stable IDs, file/edition, physical page or slide, printed page, problem/figure number, crop coordinates. Match to the exact problem instance. Keep separate occurrence IDs for repeated images. Missing/unreadable originals remain unresolved; enlarge the scan and cross-check text, never guess.

Before choosing coordinates, write independent source facts:
- Geometry: object count/type, named endpoints, number of vertices, shape, intersections/tangencies, boundary, relative position, perspective, symmetry and scale when meaningful. Distinguish schematic from quantitative plot.
- Topology: connection endpoints, crossings with/without junctions, branches, series/parallel, nested regions, holes, cuts, order, layer visibility. Arrow type/direction/sign, bending, head and attachment; solid/hidden/dashed lines and auxiliary construction.
- Quantities: axes, direction, ticks, units, numeric values, origin, slope, extrema, intercepts, asymptotes, discontinuity and shading. Keep sub/superscripts, symbol identities, label associations. Translate text without altering semantics.
- Physics: force acting on which body, motion direction vs acceleration/velocity, rays and incidence normal, phase/time zero, electric polarity and junctions, field and coordinate conventions. Independently derive formulas, units and answers from original statement AND diagram. Source mistakes remain identifiable (explicit erratum or separately labeled variant). Never change an original to fit a hallucinated answer.
- Multiple-choice figures: preserve A/B/C/D ordering and identity, including deliberately wrong alternatives. Never 'correct' distractors.
- Mathematical diagrams: enumerate nodes and ordered directed edges including parallel/crossing/curved arrows, dashed morphisms, exactness/isomorphisms, equalities, 3D visibility and layer structure. For diagrams with translated labels record the mapping. Preserve semantic color/line-type distinctions and ensure grayscale readability.

## 2. Repair ladder

1. Obtain the correct source page and crop. Prefer an existing reusable vector asset if faithful.
2. Redraw from semantic invariants. Use named anchors, explicit arrow ends, exact intersections and derived coordinates instead of arbitrary offsets. For analytic plots use actual function/data, correct interval and discontinuities; test zero, extrema, anchors, slope, units and limiting values numerically. Choose TikZ/PGFPlots for 2D; scientific vector backend or appropriate 3D/circuit/graph library where useful. Use tex-tikz-math references science.md, geometry.md, diagrams.md, shapes-paths.md, drawing-libraries.md, pgf-math-design.md, expressions.md and datavisualization.md for relevant methods; figure_clearance.py screens label/line collisions. Read latex-book-retypeset and mathtranslation source-diagrams.md for arrow diagrams, and figure-capture/page-evidence guidance for original visual reproduction. Apply any stricter project constraints.
3. Render standalone, then inside the final document at actual printed size. Inspect against original at equal physical scale. Fix semantic errors FIRST, then label placement, style, spacing and clipping. Check grayscale; preserve visual distinctions with line style and markers. Do not redraw a complex device or perspective figure with invented geometry.
4. When faithful redraw is not achievable, use verified original vector PDF crop; if unavailable, use lossless high-resolution original crop (typically 300-600 dpi effective at intended size, or native higher resolution). Preserve aspect ratio, all arrows, labels, legends, boundaries and scale; trim only irrelevant margins. No generative upscaling or fabrication. Add translations separately, not by obscuring source labels. A bitmap embedded in a PDF is still raster. Record source crop, fallback reason, final target and semantic evidence. Do not use a crop to evade review. New explanatory sketches remain vector and explicitly labeled; if source absent, do not certify as faithful reproduction.
5. On any mismatch, identify source vs generated cause, repair geometry, topology, directions, label/data or regenerate source crop, recompile, independently re-read and record. Do not release unresolved panels in a claimed final edition.

## 3. Deterministic coverage, crops and semantic evidence

Create figure-ledger.json at project root. Inventory is an independent list of all source-bearing panel IDs, not just already drawn figures. Use 1-based physical PDF page and crop [x0,y0,x1,y1] in PDF points from top left. For PPT use traceable rendered PDF pages. Example:
```json
{
  "inventory": ["ch05-ex05-15.a"],
  "figures": [{
    "id": "ch05-ex05-15.a",
    "mode": "redraw",
    "source_ref": "Textbook edition, printed page, Example 5-15",
    "source": {"pdf": "source.pdf", "page": 130, "clip": [40,100,300,290]},
    "target": {"pdf": "notes.pdf", "page": 62, "clip": [40,100,300,290]},
    "expected": {"shape": "trapezoid", "axes": ["t/s","F/N"], "vertices": 4},
    "observed": {"shape": "trapezoid", "axes": ["t/s","F/N"], "vertices": 4},
    "review": {"source_sha256": "<prepare digest>", "target_sha256": "<prepare digest>",
               "semantic": "pass", "layout": "pass", "solution": "pass",
               "notes": "Compared each vertex, axes and formula to original."}
  }]
}
```
Use explicit typed, comparable facts (counts, units, ordered edge lists), not vague "looks similar". Normalize intentional equivalent representations on both sides; document mappings. Use null for unresolved facts. Add fallback_reason, asset (actual relative path of the embedded source crop) and asset_sha256 (SHA-256 of that file) for mode original_crop. The final asset must be the reviewed one, not a separate preview. Generated figures use mode generated, no fake source, source_ref is model/problem reference; expected facts come from constraints. For unclear source use mode unresolved. No fabricated pass.

Run:
```bash
python scripts/figure_fidelity_audit.py prepare figure-ledger.json --out figure-comparisons
python scripts/figure_fidelity_audit.py check figure-ledger.json --out figure-check --strict
```
Prepare renders source and final target crops at same DPI, makes labeled comparison sheets and records crop pixel hashes. First read rendered target independently (do not copy expected facts or intended code), then compare and fill observations/review. Check flags missing/duplicate IDs, mismatched facts, unknowns, missing/invalid crop, reused target, stale review digest, insufficient fallback evidence and unreviewed semantic/layout/solution. Pixel similarity is not semantic proof. Actual visual reading and independent fact extraction are essential; script cannot verify that observations were honestly made. Use figure_clearance.py on vector crop and adjudicate candidates; no collisions/0 overfulls does NOT prove faithful topology. After changes rerender/review and re-run strict gate. For final static audit pass --figure-ledger figure-ledger.json; it independently rechecks current crops/asset hashes, and authorizes only exact verified source-crop asset paths. Without this gate the raster WARN stays active. Do not use --ignore raster-graphic. Use a new output directory for each prepare/check. Verify final placement, no label/line collisions or cut-off arrows, nearby caption or question, readable grayscale.

## 4. Regression cases from physics handouts

- Example 5-15 force/time graph: original trapezoid vs plausible but wrong triangle. Check vertices, plateau, intervals and correct piecewise integral. Later user-supplied impulse data are evidence, not hallucination; preserve provenance.
- Spring series/parallel: panel numbering reversed. Trace each endpoint and connection, then compare equivalent stiffness independently. Do not simply fix captions while keeping wrong connectivity.
- Pressure scale: OCR misread ticks. Check units and exact tick numbers, not just shape; recompute result.
- Oscillation: phase at t=0, correct force/velocity sign and direction vs formula. pi/3 vs pi/4 is a subtle failure even when curves look almost identical.
- Optics multiple-choice: path order, normal, angle, screen position and option identity. Distractors must not be silently corrected.

## 5. Acceptance

Each original panel accounted for, no unresolved issues in a final edition. Retain source and target clips, facts, evidence digest, repair notes and final build logs. For major fixes present same-DPI original/old/repaired comparison if old exists. In mathtranslation/retypeset carry this approach to illustrations, labels, semantic cross-reference/anchor landings and physical source pages, not just syntactically valid links.
