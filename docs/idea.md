# GrozeCheck

## Problem Statement

How might we help stained-glass makers catch physically risky pieces in an SVG pattern before they spend glass, while keeping the analysis local, inspectable, and clearly separate from craft judgment?

## Recommended Direction

Build a narrow command-line preflight tool. GrozeCheck reads an actual-size SVG in which each closed filled shape represents a piece of glass. It detects topology and geometry that deserve review: enclosed holes, sharp re-entrant notches, fragile tips, pieces with no sufficiently wide core, and narrow necks that split under a declared erosion radius. It writes a deterministic JSON report, CSV findings, a flattened annotated SVG, and a self-contained HTML review page.

The core value is not pattern generation. Existing tools already draw, trace, or optimize sheet usage. GrozeCheck gives makers and pattern sellers a repeatable review artifact for designs created elsewhere. Every result names the exact rule, threshold, piece, and geometry location; the tool never labels a pattern professionally approved or safe.

## Key Assumptions to Validate

- [ ] SVG authors can export one closed filled shape per intended glass piece. Validate with the committed valid and rejected fixtures and contributor reports.
- [ ] Topology, angle, and erosion-based heuristics catch enough obvious review cases to save a physical test cut. Validate rule-by-rule against small synthetic fixtures before accepting real-world examples.
- [ ] A local CLI plus annotated SVG is useful to both individual makers and web-tool authors. Validate through reproducible examples and an importable JSON contract.

## MVP Scope

- Actual-size SVG input with paths and basic closed SVG shapes.
- Explicit screening thresholds recorded in every report.
- Five review rules: enclosed hole, sharp inward notch, fragile outward tip, thin piece, and narrow neck.
- Deterministic terminal, JSON, CSV, SVG, and script-free HTML output.
- Exit `0` for no findings, `1` for completed analysis with findings, and `2` for input/configuration/output failure.
- Windows and Linux CI, wheel/sdist packaging, and a public GitHub Release.

## Not Doing (and Why)

- Pattern generation or image tracing — this would duplicate established tools and obscure the audit job.
- Automatic geometry repair — a guessed merge or bridge can change the artwork and create a second source of truth.
- Glass inventory nesting or price estimation — separate workflow with different evidence and algorithms.
- Ring-saw, water-jet, or CNC certification — GrozeCheck models score-and-break review heuristics only.
- Professional approval or breakage prediction — glass type, grain, tools, technique, and sequence remain physical variables.

## Open Questions

- Which rule profiles should be added only after makers contribute measured outcomes?
- Should a future release support DXF after the SVG contract is stable?
