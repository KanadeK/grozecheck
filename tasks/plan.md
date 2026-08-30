# Implementation Plan: GrozeCheck v0.1.0

## Overview

Build the highest-risk path first: safely turn supported actual-size SVG pieces into valid millimeter polygons. Then add pure geometry rules, deterministic evidence renderers, the CLI, and finally release automation and documentation.

## Architecture decisions

- Use `svgelements` only at the SVG boundary; the rest of the program consumes small internal dataclasses.
- Use Shapely inward buffers for declared-width topology instead of inventing a raster score.
- Generate reports from normalized geometry; never copy untrusted source markup into HTML or annotated SVG.
- Keep one authoritative implementation and one versioned JSON contract; there is no fallback parser or alternate report path.

## Dependency graph

```text
secure SVG preflight -> physical scale -> flattened pieces
                                      -> pure geometry rules
                                      -> normalized analysis result
                                      -> JSON/CSV/SVG/HTML renderers
                                      -> CLI and release gate
```

## Phases

### Phase 1: Contract and parsing foundation

- Establish package metadata, immutable models, and invented fixtures.
- Prove actual-size parsing, transforms, closed-contour extraction, holes, and invalid-input rejection.

Checkpoint: focused parser tests pass and the risky fixture yields millimeter polygons without writing reports.

### Phase 2: End-to-end analysis

- Implement G001-G005 with synthetic geometry tests.
- Implement deterministic reports and CLI exit behavior.

Checkpoint: clean/risky/invalid commands produce the specified exit codes and artifacts twice byte-identically.

### Phase 3: Delivery

- Add full release gate, CI, tag release workflow, docs, example outputs, and security review.
- Build and inspect wheel/sdist; smoke-test a clean isolated install.

Checkpoint: local release gate passes with a clean worktree and documented rollback/repair path.

### Phase 4: Publication

- Create public GitHub repository, push `main`, wait for CI, tag `v0.1.0`, verify Release assets and checksums, perform a public-download smoke, audit contributors, then email the user.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| SVG semantics are broader than v0.1 can safely model. | False or partial analysis. | Explicit supported-element contract and fail-fast rejection; no fallback rendering. |
| Curve flattening changes angle findings. | Unstable findings. | Chord-error option recorded in reports and deterministic fixture tests around thresholds. |
| Heuristics are mistaken for certification. | Unsafe interpretation. | Use `review` language, record limitations in every artifact, and never emit `SAFE`. |
| Native Shapely wheels vary by platform. | CI/install failure. | Windows and Linux CI plus isolated public-wheel install before completion. |
| GitHub or Gmail authorization changes. | Remote lifecycle incomplete. | Use only official auth flows and previously validated CLI/connector routes; do not claim release until verified. |

## Rollback

Before the tag, revert the last atomic commit or delete the unpublished new repository. After publication, do not move `v0.1.0`; fix material defects in a new patch release and mark the affected release notes clearly.
