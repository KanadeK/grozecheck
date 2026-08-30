# Troubleshooting

GrozeCheck exits `2` for every error below and does not publish a partial evidence set.

## Command and threshold errors

| Message contains | Repair |
| --- | --- |
| `required` or `unrecognized arguments` | Run `grozecheck --help` or `grozecheck analyze --help`, then supply the documented command and options. |
| `finite number greater than zero` | Use a positive finite value for minimum feature, flatness, or millimeters per unit. |
| `finite angle between 0 and 180` | Set notch and tip thresholds strictly between 0 and 180 degrees. |
| `unknown rule ID` | Choose `G001`, `G002`, `G003`, `G004`, or `G005`. |

## File and document errors

| Message contains | Repair |
| --- | --- |
| `cannot read SVG` | Check that the path exists, names a readable file, and is not locked by another program. |
| `exceeds the ... input budget` | Reduce the file below 10 MiB before analysis. |
| `invalid SVG XML` or `root must be an SVG element` | Export a valid standalone SVG document. |
| `DOCTYPE and entities` | Export without XML DTDs or entities. GrozeCheck intentionally rejects them. |
| `unsupported SVG element` | Convert artwork to supported paths/basic shapes or remove scripts, images, and foreign objects. |
| `external SVG references` or `URL paint` | Embed geometry as supported local shapes and replace resource-backed fills with plain fills. |
| `width is required` or `height is required` | Add both root dimensions. |
| `unsupported length` or `must both use physical or unitless units` | Use one unit family for both dimensions: physical units, or unitless/px with an explicit scale. |
| `must be positive` or `must be finite` | Export finite dimensions greater than zero. |
| `require --mm-per-unit` | Supply the physical millimeters represented by one unit, or export physical root dimensions. |
| `cannot override physical SVG dimensions` | Remove `--mm-per-unit`; the document already declares a physical size. |
| `non-uniform SVG scale` | Correct the SVG dimensions/view box so X and Y use the same physical scale. |
| `SVG parser rejected` | Open and re-export the document as standards-compliant SVG without unsupported parser syntax. |

## Piece geometry errors

| Message contains | Repair |
| --- | --- |
| `drawable-shape budget` or `flattened-point budget` | Split the pattern into review batches or simplify curves before export. |
| `duplicate piece id` | Give every drawable shape a unique SVG `id`, or remove duplicate IDs. |
| `must contain a closed contour` or `has no closed contour` | Close the intended outline before export. |
| `non-finite coordinates` | Remove NaN/infinite values and re-export finite geometry. |
| `invalid polygon` or `invalid contour nesting` | Remove self-intersections, overlapping rings, touching holes, and other invalid contour relationships. |
| `no supported visible filled pieces` | Add at least one visible, filled, supported closed shape. Strokes and `fill="none"` do not define pieces. |

## Output errors

| Message contains | Repair |
| --- | --- |
| `exists and is not a directory` | Choose a new directory path after `--out`. |
| `directory is not empty` | Choose a new or empty directory. Existing evidence is preserved intentionally. |
| `cannot prepare output directory` or `cannot publish report artifacts` | Choose a writable local location and check available space and file locks. |

Do not treat `REVIEW` and exit `1` as an execution failure. It means all four artifacts were published and at least one geometry item requires judgment. Open `report.html`, inspect the marked location, and use `grozecheck explain RULE_ID` for repair guidance.
