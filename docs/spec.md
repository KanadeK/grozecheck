# Specification: GrozeCheck v0.1.0

## Objective

GrozeCheck is a local-first CLI for stained-glass pattern authors and tool builders. It preflights actual-size SVG pieces using transparent geometry heuristics and produces reviewable evidence before a physical test cut.

The v0.1.0 job is complete when a user can install the wheel, analyze the committed clean and risky examples, inspect four deterministic artifacts, receive stable exit codes, and follow a repair procedure for every supported failure mode.

## Assumptions

1. Each visible closed filled SVG shape represents one intended glass piece; compound paths may contain holes or multiple outer rings.
2. SVG dimensions are physical. `mm`, `cm`, `in`, `pt`, and `pc` are accepted. Unitless or pixel dimensions require `--mm-per-unit`.
3. Findings are conservative review prompts, not physical guarantees or professional approval.
4. The user's request grants autonomous product and routine release decisions, so this written contract is the implementation authority unless runtime evidence contradicts it.

## Tech stack

- Python 3.12+
- `svgelements` 1.x for standards-aware SVG shape parsing and transform reification
- Shapely 2.1.x for polygon validity and inward-buffer topology
- Standard-library `argparse`, `csv`, `html`, `json`, and XML preflight
- Hatchling build backend managed by `uv`
- Pytest, Ruff, and mypy for verification

Primary source references:

- SVG parsing and `reify=True`: <https://github.com/meerk40t/svgelements#parsing>
- Shapely polygon orientation and geometry operations: <https://shapely.readthedocs.io/en/stable/manual.html>
- uv lock/sync behavior: <https://docs.astral.sh/uv/concepts/projects/sync/>
- uv package builds: <https://docs.astral.sh/uv/guides/package/>
- PyPA package layout: <https://packaging.python.org/en/latest/tutorials/packaging-projects/>

## Public commands

```powershell
uv sync --all-groups
uv run grozecheck analyze examples/clean-panel.svg --out build/clean
uv run grozecheck analyze examples/risky-panel.svg --out build/risky
uv run grozecheck explain G003
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv build --no-sources
```

### Analyze

```text
grozecheck analyze INPUT.svg --out DIRECTORY
    [--min-feature-mm 8.0]
    [--notch-angle-deg 75.0]
    [--tip-angle-deg 30.0]
    [--flatness-mm 0.20]
    [--mm-per-unit VALUE]
```

`--out` must not be a non-empty directory. GrozeCheck does not overwrite or merge prior evidence.

Exit codes:

- `0`: analysis completed and no review findings were produced.
- `1`: analysis completed and one or more review findings were produced.
- `2`: input, SVG contract, resource budget, configuration, or output error.

### Explain

```text
grozecheck explain RULE_ID
```

Prints the rule meaning, evidence, and repair guidance. Unknown rule IDs exit `2`.

## SVG input contract

Supported drawable elements: `path`, `polygon`, closed `polyline`, `rect`, `circle`, and `ellipse`. Group and element transforms are reified before analysis. Hidden elements and elements with `fill="none"` are ignored.

Rejected at the input boundary:

- XML declarations with `DOCTYPE` or entities;
- `script`, `foreignObject`, raster `image`, or external references;
- unclosed contours, invalid/self-intersecting polygons, and non-finite coordinates;
- documents larger than 10 MiB, more than 2,000 drawable shapes, or more than 200,000 flattened points;
- missing or non-uniform physical scale unless `--mm-per-unit` supplies it.

## Rule contract

| Rule | Severity | Trigger | Meaning |
| --- | --- | --- | --- |
| `G001` | critical | A piece contains one or more enclosed holes. | Ordinary score-and-break cannot release a fully enclosed internal cut without a specialized process. |
| `G002` | review | A concave vertex has a notch angle below `--notch-angle-deg`. | A sharp re-entrant notch deserves redesign or an explicit cutting plan. |
| `G003` | review | Inward buffering by half `--min-feature-mm` splits a connected piece into multiple regions. | The piece contains a neck narrower than the declared review width. |
| `G004` | review | A convex tip angle is below `--tip-angle-deg`. | The tip may chip or break during cutting, grinding, or assembly. |
| `G005` | review | Inward buffering by half `--min-feature-mm` removes the piece completely. | No part of the piece reaches the declared review width. |

Rule thresholds are reported verbatim. Geometry is flattened with a maximum chord error of `--flatness-mm`. G003 and G005 are mutually exclusive for one piece.

## Output contract

Each successful analysis writes exactly:

- `report.json`: schema version, tool version, input digest, thresholds, normalized piece metrics, findings, and summary.
- `findings.csv`: one row per finding with spreadsheet-formula-safe text fields.
- `annotated.svg`: flattened, generated-only geometry with stable colors, piece labels, and finding markers; no source markup or scripts are copied.
- `report.html`: self-contained, script-free escaped report embedding the generated annotation.

Ordering is deterministic by piece ID, rule ID, and coordinate. Numbers are rounded to six decimal places. Re-running with the same bytes and options produces byte-identical artifacts.

## Project structure

```text
src/grozecheck/       CLI, SVG boundary, geometry analysis, reports
tests/                unit and end-to-end tests
examples/             invented clean, risky, and invalid SVG fixtures
docs/                 idea, research, contracts, decisions, troubleshooting
tasks/                implementation plan and checklist
scripts/check.py      release-equivalent local gate
.github/workflows/    cross-platform CI and tag release
```

## Code style

```python
def analyze_piece(piece: Piece, policy: Policy) -> tuple[Finding, ...]:
    findings: list[Finding] = []
    if piece.hole_count:
        findings.append(Finding(rule_id="G001", piece_id=piece.id, ...))
    return tuple(sorted(findings, key=Finding.sort_key))
```

Use explicit immutable dataclasses, total functions for geometry rules, `Path` for local files, and fast failure at external boundaries. Do not add fallback parsers or silently repair invalid shapes.

## Testing strategy

- Unit tests: scale parsing, contour flattening, angle classification, erosion rules, deterministic serialization, CSV neutralization.
- Integration tests: full CLI runs for clean, risky, invalid, and occupied-output fixtures with exact exit codes and artifacts.
- Packaging test: wheel/sdist inspection plus isolated wheel install and execution.
- Coverage gate: at least 90% branch coverage for `src/grozecheck`.
- No skipped tests or weakened assertions.

## Boundaries

Always:

- Treat SVG and labels as untrusted input.
- Preserve the source file unchanged.
- Record every threshold and limitation in the report.
- Keep artifacts deterministic and reports script-free.

Ask first only if a later change would:

- add automatic design mutation;
- claim physical certification;
- publish to a package registry beyond the requested GitHub Release;
- introduce telemetry, upload, or network access at runtime.

Never:

- execute or embed source SVG scripts or external resources;
- invent missing dimensions;
- overwrite a non-empty evidence directory;
- hide parser errors or return a clean result after partial analysis.

## Success criteria

- Clean fixture exits `0`; risky fixture exits `1` and produces G001-G005 evidence; invalid fixture exits `2` without a partial report.
- JSON, CSV, SVG, and HTML are byte-stable across repeated runs.
- Full local gate passes formatting, lint, strict typing, >=90% branch coverage, dependency audit, build, archive inspection, and isolated install smoke.
- GitHub `main` and tag CI pass on Windows and Linux.
- Public non-draft `v0.1.0` Release contains wheel, sdist, example pack, and `SHA256SUMS`.
- A fresh public download installs and executes the risky fixture with the documented exit code.
- Git history and public contributor list contain only the user's intended identity and no co-author trailers.
- Gmail notification is sent only after remote verification completes.

## Open questions

None block v0.1.0. Empirical threshold profiles remain intentionally deferred.
