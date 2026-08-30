# Contributing

Issues, synthetic fixtures, rule discussions, and focused pull requests are welcome.

## Before proposing a change

- Search existing issues and describe the observed pattern behavior, not only the desired implementation.
- For a geometry rule, provide a minimal invented SVG that should trigger and a nearby case that should not. Do not submit copyrighted pattern packs without permission.
- Separate measured craft evidence from assumptions. A green software test is not proof that glass will cut safely.
- Keep one authoritative path. Do not add fallback parsers, silent geometry repair, or old/new report formats in parallel.

## Development setup

Requirements: Git, [uv](https://docs.astral.sh/uv/), and Python 3.12 or newer.

```powershell
git clone https://github.com/KanadeK/grozecheck.git
Set-Location grozecheck
uv sync --locked --all-groups
uv run python scripts/check.py
```

Add a failing test first for behavior changes. The complete gate must retain at least 90% branch coverage and pass its dependency audit, reproducible build, archive inspection, and isolated-install smoke test.

## Pull requests

- Keep changes scoped to one problem and explain the root cause.
- Update the stable specification or an ADR when changing a public contract or architectural decision.
- Update `CHANGELOG.md` for user-visible behavior.
- Do not commit generated virtual environments, reports, build products, secrets, or source patterns you cannot license.
- State which checks ran and distinguish automated evidence from physical maker testing.
