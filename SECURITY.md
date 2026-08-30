# Security policy

## Supported versions

Security fixes are applied to the latest published release. The project is pre-1.0, so users should update to the newest version before reporting a fixed issue as reproducible.

## Reporting a vulnerability

Please use the repository's private **Security** tab and open a draft security advisory. Include the affected version, operating system, a minimal synthetic SVG or command, observed impact, and reproduction steps. Do not put exploitable payloads, secrets, or private pattern files in a public issue.

## Security boundaries

SVG input and labels are untrusted. GrozeCheck rejects DTDs/entities, scripts, images, foreign objects, external references, URL resources, unsupported elements, invalid contours, ambiguous scale, and inputs beyond explicit byte/shape/point budgets. Reports are generated from normalized geometry, escape labels, neutralize spreadsheet formulas, and contain no scripts or copied source markup.

GrozeCheck reads one local SVG and writes one new evidence directory. It makes no network requests during analysis and never modifies the input. Dependency auditing in `scripts/check.py` is a release/development operation and does access the OSV service.
