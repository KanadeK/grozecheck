# GrozeCheck

[![CI](https://github.com/KanadeK/grozecheck/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/grozecheck/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB.svg)](pyproject.toml)

Offline, evidence-first SVG preflight for stained-glass patterns.

GrozeCheck catches geometry that deserves review before you spend glass: enclosed cuts, sharp inward notches, narrow necks, fragile tips, and pieces with no sufficiently wide core. It reads an actual-size SVG, never changes the source, and writes four deterministic artifacts that explain every finding.

It is a screening tool, not professional approval. Glass type, grain, tools, technique, grinding, and cutting sequence still require physical judgment and a test cut.

## Why this exists

Drawing tools help create patterns, image tools stylize pictures, and nesting tools save sheet material. GrozeCheck has one different job: audit piece geometry created elsewhere and leave reviewable evidence. The bounded [opportunity and overlap review](docs/research.md) records the community problem and representative adjacent projects; it does not claim that no similar tool exists anywhere.

## Quick start

### From a GitHub Release

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), download the wheel and example pack from the latest Release, then:

```powershell
uv tool install .\grozecheck-0.1.0-py3-none-any.whl
Expand-Archive .\grozecheck-examples-v0.1.0.zip
grozecheck analyze .\grozecheck-examples-v0.1.0\risky-panel.svg --out .\risky-report
```

The risky example completes successfully with exit code `1` because it found review items:

```text
REVIEW: 6 findings across 5 pieces. Rules: G001, G002, G003, G004, G005. Wrote 4 artifacts to risky-report
```

The clean example exits `0`:

```powershell
grozecheck analyze .\grozecheck-examples-v0.1.0\clean-panel.svg --out .\clean-report
```

```text
NO_FINDINGS: 0 findings across 2 pieces. Wrote 4 artifacts to clean-report
```

### From source

```powershell
git clone https://github.com/KanadeK/grozecheck.git
Set-Location grozecheck
uv sync --locked --all-groups
uv run grozecheck analyze examples/clean-panel.svg --out build/clean
uv run grozecheck analyze examples/risky-panel.svg --out build/risky
```

The second command intentionally returns `1`; that means analysis completed and produced findings.

## Command line

```text
grozecheck analyze INPUT.svg --out DIRECTORY
    [--min-feature-mm 8.0]
    [--notch-angle-deg 75.0]
    [--tip-angle-deg 30.0]
    [--flatness-mm 0.20]
    [--mm-per-unit VALUE]

grozecheck explain RULE_ID
grozecheck --version
```

`--out` may be absent or an empty directory. GrozeCheck refuses to overwrite or merge a non-empty directory, so evidence from separate runs cannot be confused.

Exit codes are part of the public contract:

| Code | Meaning |
| --- | --- |
| `0` | Analysis completed with no findings. |
| `1` | Analysis completed with one or more findings. |
| `2` | Input, configuration, resource-budget, or output error. |

## Review rules

| Rule | What triggers it | Why review it |
| --- | --- | --- |
| `G001` | A piece contains an enclosed hole. | Ordinary score-and-break cannot release a fully enclosed internal cut. |
| `G002` | A concave angle is below `--notch-angle-deg`. | A tight inward corner is difficult to break cleanly. |
| `G003` | Half-width erosion splits the piece. | The connecting neck is narrower than `--min-feature-mm`. |
| `G004` | A convex tip is below `--tip-angle-deg`. | A sharp tip can chip during cutting, grinding, or assembly. |
| `G005` | Half-width erosion removes the entire piece. | No part reaches the declared minimum feature width. |

Use `grozecheck explain G003` for the meaning and repair direction of any rule. Thresholds are transparent screening policy, not universal physical constants.

## SVG input contract

- The root must be SVG with positive `width` and `height`.
- Physical units `mm`, `cm`, `in`, `pt`, and `pc` are accepted. Unitless or `px` dimensions require `--mm-per-unit`.
- Supported visible filled shapes are `path`, `polygon`, closed `polyline`, `rect`, `circle`, and `ellipse`.
- Each closed filled outer contour becomes one intended glass piece. Compound paths may contain holes or multiple outer contours.
- Group and element transforms are applied before analysis.
- Scripts, external references, images, foreign objects, URL paint resources, open contours, invalid polygons, duplicate IDs, and ambiguous scale fail closed.
- Inputs are limited to 10 MiB, 2,000 drawable shapes, and 200,000 flattened points.

## Evidence artifacts

Every successful analysis writes exactly:

- `report.json` — schema version, tool version, source SHA-256, physical size, policy, piece metrics, findings, and summary.
- `findings.csv` — one formula-safe row per finding for spreadsheet review.
- `annotated.svg` — generated-only flattened geometry, stable labels, and finding markers. Source markup is never copied.
- `report.html` — self-contained, script-free, escaped report with the generated annotation embedded.

Artifacts are byte-stable for the same input bytes, tool version, and policy. See [troubleshooting](docs/troubleshooting.md) for every public failure family and [the complete specification](docs/spec.md) for the stable v0.1 contract.

## Development

```powershell
uv sync --locked --all-groups
uv run python scripts/check.py
```

The release-equivalent gate runs lint, formatting, strict typing, at least 90% branch coverage, dependency audit, two byte-compared builds, archive inspection, isolated wheel installation, and end-to-end exit-code checks. CI runs it on Windows and Linux with Python 3.12, plus Python 3.13 on Linux.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [CHANGELOG.md](CHANGELOG.md). The project is MIT licensed.
