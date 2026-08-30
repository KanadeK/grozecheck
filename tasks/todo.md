# GrozeCheck v0.1.0 tasks

- [x] Task 1: Package and fixture foundation
  - Acceptance: package imports, version prints, clean/risky/invalid SVG fixtures are invented and licensed.
  - Verify: focused version and fixture tests fail first, then pass.
  - Files: `pyproject.toml`, `src/grozecheck/__init__.py`, `tests/test_version.py`, `examples/*`.

- [x] Task 2: Secure actual-size SVG boundary
  - Acceptance: supported shapes become stable millimeter polygons; unsafe, ambiguous-scale, unclosed, invalid, and over-budget inputs fail fast.
  - Verify: parser unit/integration tests pass with transformed and compound fixtures.
  - Files: `src/grozecheck/models.py`, `src/grozecheck/svg_input.py`, `tests/test_svg_input.py`.

- [x] Task 3: Geometry rules G001-G005
  - Acceptance: each rule has a minimal positive and negative test; G003/G005 remain mutually exclusive.
  - Verify: `uv run pytest tests/test_rules.py`.
  - Files: `src/grozecheck/rules.py`, `tests/test_rules.py`.

- [x] Task 4: Deterministic evidence reports
  - Acceptance: JSON, CSV, generated SVG, and script-free HTML are escaped, ordered, formula-safe, and byte-stable.
  - Verify: renderer tests compare two independent runs and parse every artifact.
  - Files: `src/grozecheck/reports.py`, `tests/test_reports.py`.

- [ ] Task 5: CLI vertical slice
  - Acceptance: clean/risky/invalid/occupied-output paths return 0/1/2 exactly and `explain` covers every rule.
  - Verify: `uv run pytest tests/test_cli.py` plus documented manual commands.
  - Files: `src/grozecheck/cli.py`, `src/grozecheck/__main__.py`, `tests/test_cli.py`.

- [ ] Task 6: Release-equivalent gate and CI
  - Acceptance: >=90% branch coverage, lint, format, typing, audit, deterministic build, archive inspection, and isolated install pass on Windows and Linux.
  - Verify: `uv run python scripts/check.py` and remote CI.
  - Files: `scripts/check.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, configuration files.

- [ ] Task 7: User and contributor documentation
  - Acceptance: README shows real clean/risky output, troubleshooting maps every failure to a repair, and contribution/security/release boundaries are explicit.
  - Verify: fresh-reader command rehearsal from the built wheel.
  - Files: `README.md`, `docs/troubleshooting.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`.

- [ ] Task 8: Public v0.1.0 closure
  - Acceptance: public repo, green main/tag CI, annotated tag, exact Release assets/checksums, public-download smoke, single intended contributor, and Gmail notification.
  - Verify: public API/CLI inspection and recorded message ID.
  - Files: Git/GitHub/Gmail state only.
