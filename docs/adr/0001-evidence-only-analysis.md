# ADR 0001: Evidence-only analysis with no automatic repair

- Status: Accepted
- Date: 2026-08-30

## Context

GrozeCheck analyzes pattern geometry but cannot observe glass type, grain, tool choice, maker technique, grinding, or cutting sequence. Rewriting a user's contour would change the artwork and introduce a second geometry source whose physical suitability is still unproven.

## Decision

The input SVG remains the sole design authority. GrozeCheck normalizes it in memory, applies explicit screening policy, and emits generated evidence into a new directory. It never edits the source and never offers automatic or silent geometry repair. A non-empty output directory is rejected instead of merged.

Every finding records the rule, piece, location, measurement, and threshold. Human-readable reports state that findings are review prompts, not professional approval. The annotated SVG is generated from normalized polygons and contains no source markup.

## Consequences

- Users must repair geometry in their authoring tool and run a new analysis.
- Runs remain attributable to exact input bytes and policy without competing truth sources.
- GrozeCheck cannot promise that an unflagged piece will cut successfully.
- Future repair suggestions may explain a direction, but they must not mutate or replace the authoritative SVG.
