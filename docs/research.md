# Opportunity and overlap review

Research date: 2026-08-30.

This is a bounded review, not a claim that no similar project exists anywhere. Searches combined local repository inventory, web search, and representative GitHub repository inspection.

## Observed problem

- Stained-glass makers repeatedly ask others to review whether pattern pieces can be score-and-broken, and describe prior patterns containing impossible cuts: <https://www.reddit.com/r/StainedGlass/comments/1sq7qef/pattern_review/> and <https://www.reddit.com/r/StainedGlass/comments/1iagi55>.
- A recent closed web tool received substantial community attention after adding detection for tight concave angles, fragile tips, and narrow pieces: <https://www.reddit.com/r/StainedGlass/comments/1s0jtrc/i_updated_my_stained_glass_pattern_tool_after/>.
- Practical guides explain the underlying constraint: every enclosed region becomes a physical piece, inward corners are hard to break, and narrow slivers tend to fail: <https://artpatt.com/stained-glass-pattern-generator>.

## Representative adjacent projects

| Project | What it does | Why GrozeCheck is different |
| --- | --- | --- |
| [MihailoIsakov/StainedGlass](https://github.com/MihailoIsakov/StainedGlass) | Polygonizes images for a stained-glass visual effect. | Generates an image treatment; it does not audit physical piece geometry. |
| [proceduraljigsaw/ImpactPuzzle](https://github.com/proceduraljigsaw/ImpactPuzzle) | Generates broken-glass-style laser-cut jigsaws and checks its own tab geometry. | Domain and manufacturing process differ; it does not preflight arbitrary stained-glass SVG pieces. |
| [geri1701/freecut](https://github.com/geri1701/freecut) | Optimizes rectangular and nested stock-sheet layouts. | Solves sheet utilization, not score-and-break feasibility inside a pattern. |
| [rodrigorc/papercraft](https://github.com/rodrigorc/papercraft) | Unwraps 3D models into printable/cuttable paper parts. | Produces papercraft layouts and overlap checks, not stained-glass piece review. |
| [Kerfline](https://www.kerfline.build/) | Open-source image-to-laser-cut pattern pipeline. | Generates laser-ready patterns; the target process and core job are different. |

Commercial and closed tools such as ArtPatt, VArtGlass, Diafane, and the recently shared community generator confirm that stained-glass drawing and cuttability assistance exist. GrozeCheck's narrower open-source gap is an offline, non-generative, deterministic auditor with a documented report contract.

## Local overlap check

The local workspace contains maker tools for vinyl/plotter wet-ink paths, knitting, 3D-print filament allocation, typography inventory, furniture motion planning, and other constraint workflows. Keyword and README inspection found no local stained-glass cut-feasibility project. GrozeCheck therefore adds a new craft domain and algorithm rather than renaming an existing repository.

## Popularity hypothesis

Stars cannot be guaranteed. Discoverability is plausible because the output is visual, the pain is easy to demonstrate with a good/bad SVG pair, and the repository offers a missing open-source building block rather than another editor. The launch should lead with the annotated failure image and exact acceptance command, not generic claims.
