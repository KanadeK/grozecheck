"""Deterministic, generated-only evidence artifacts."""

from __future__ import annotations

import csv
import html
import io
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from shapely.geometry import Polygon

from grozecheck import __version__
from grozecheck.models import Analysis, Finding, Piece

ARTIFACT_NAMES = ("report.json", "findings.csv", "annotated.svg", "report.html")
LIMITATIONS = (
    "Findings are geometry screening prompts, not professional approval or a safety guarantee.",
    "Glass type, grain, tools, technique, grinding, and cutting sequence are not modeled.",
    "The analysis applies only to the supplied SVG bytes and the thresholds recorded here.",
)


class ReportError(RuntimeError):
    """The evidence set could not be published atomically."""


def write_reports(analysis: Analysis, output: Path) -> tuple[Path, ...]:
    """Write the four-artifact contract without mixing prior evidence."""

    if output.exists():
        if not output.is_dir():
            raise ReportError(f"output path exists and is not a directory: {output}")
        if any(output.iterdir()):
            raise ReportError(f"output directory is not empty: {output}")
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    except OSError as exc:
        raise ReportError(f"cannot prepare output directory: {exc}") from exc

    rendered = {
        "report.json": _render_json(analysis),
        "findings.csv": _render_csv(analysis.findings),
        "annotated.svg": _render_svg(analysis),
    }
    rendered["report.html"] = _render_html(analysis, rendered["annotated.svg"])

    try:
        for name in ARTIFACT_NAMES:
            (temporary / name).write_text(rendered[name], encoding="utf-8", newline="\n")
        if output.exists():
            output.rmdir()
        temporary.replace(output)
    except OSError as exc:
        shutil.rmtree(temporary, ignore_errors=True)
        raise ReportError(f"cannot publish report artifacts: {exc}") from exc

    return tuple(output / name for name in ARTIFACT_NAMES)


def _render_json(analysis: Analysis) -> str:
    critical_count = sum(finding.severity == "critical" for finding in analysis.findings)
    payload = {
        "schema_version": 1,
        "tool": {"name": "grozecheck", "version": __version__},
        "status": analysis.status,
        "source": {
            "name": analysis.pattern.source_name,
            "sha256": analysis.pattern.source_sha256,
            "width_mm": _number(analysis.pattern.width_mm),
            "height_mm": _number(analysis.pattern.height_mm),
        },
        "policy": {
            "min_feature_mm": _number(analysis.policy.min_feature_mm),
            "notch_angle_deg": _number(analysis.policy.notch_angle_deg),
            "tip_angle_deg": _number(analysis.policy.tip_angle_deg),
            "flatness_mm": _number(analysis.policy.flatness_mm),
        },
        "summary": {
            "piece_count": len(analysis.pattern.pieces),
            "finding_count": len(analysis.findings),
            "critical_count": critical_count,
            "review_count": len(analysis.findings) - critical_count,
        },
        "pieces": [_piece_payload(piece) for piece in analysis.pattern.pieces],
        "findings": [_finding_payload(finding) for finding in analysis.findings],
        "limitations": list(LIMITATIONS),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _piece_payload(piece: Piece) -> dict[str, Any]:
    min_x, min_y, max_x, max_y = piece.polygon.bounds
    return {
        "id": piece.id,
        "source_index": piece.source_index,
        "fill": piece.fill,
        "area_mm2": _number(piece.polygon.area),
        "perimeter_mm": _number(piece.polygon.length),
        "bounds_mm": [_number(value) for value in (min_x, min_y, max_x, max_y)],
        "hole_count": piece.hole_count,
    }


def _finding_payload(finding: Finding) -> dict[str, Any]:
    return {
        "rule_id": finding.rule_id,
        "severity": finding.severity,
        "piece_id": finding.piece_id,
        "message": finding.message,
        "location_mm": [_number(finding.x_mm), _number(finding.y_mm)],
        "measured": _number(finding.measured),
        "threshold": _number(finding.threshold),
    }


def _render_csv(findings: tuple[Finding, ...]) -> str:
    buffer = io.StringIO(newline="")
    fieldnames = [
        "rule_id",
        "severity",
        "piece_id",
        "message",
        "x_mm",
        "y_mm",
        "measured",
        "threshold",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()
    for finding in findings:
        writer.writerow(
            {
                "rule_id": finding.rule_id,
                "severity": finding.severity,
                "piece_id": _csv_text(finding.piece_id),
                "message": _csv_text(finding.message),
                "x_mm": _format_number(finding.x_mm),
                "y_mm": _format_number(finding.y_mm),
                "measured": _format_number(finding.measured),
                "threshold": _format_number(finding.threshold),
            }
        )
    return buffer.getvalue()


def _render_svg(analysis: Analysis) -> str:
    findings_by_piece: dict[str, list[Finding]] = {}
    for finding in analysis.findings:
        findings_by_piece.setdefault(finding.piece_id, []).append(finding)

    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{_format_number(analysis.pattern.width_mm)}mm" '
        f'height="{_format_number(analysis.pattern.height_mm)}mm" '
        f'viewBox="0 0 {_format_number(analysis.pattern.width_mm)} '
        f'{_format_number(analysis.pattern.height_mm)}">',
        "  <title>GrozeCheck annotated geometry review</title>",
        (
            "  <desc>Generated-only flattened geometry. Red is critical, amber needs review, "
            "blue has no findings.</desc>"
        ),
        '  <rect width="100%" height="100%" fill="#f8fafc"/>',
        '  <g stroke="#0f172a" stroke-width="0.45" vector-effect="non-scaling-stroke">',
    ]
    for piece in analysis.pattern.pieces:
        piece_findings = findings_by_piece.get(piece.id, [])
        fill = _piece_status_color(piece_findings)
        lines.append(
            f'    <path d="{_polygon_path(piece.polygon)}" fill="{fill}" fill-rule="evenodd" '
            'fill-opacity="0.72"/>'
        )
    lines.append("  </g>")
    lines.append('  <g font-family="sans-serif" font-size="2.6" fill="#0f172a">')
    for piece in analysis.pattern.pieces:
        marker = piece.polygon.representative_point()
        lines.append(
            f'    <text x="{_format_number(marker.x)}" y="{_format_number(marker.y)}" '
            f'text-anchor="middle">{html.escape(piece.id)}</text>'
        )
    lines.append("  </g>")
    lines.append('  <g stroke="#ffffff" stroke-width="0.5" vector-effect="non-scaling-stroke">')
    for finding in analysis.findings:
        color = "#dc2626" if finding.severity == "critical" else "#d97706"
        label = html.escape(f"{finding.rule_id}:{finding.piece_id}")
        lines.append(
            f'    <circle cx="{_format_number(finding.x_mm)}" '
            f'cy="{_format_number(finding.y_mm)}" r="1.8" fill="{color}">'
            f"<title>{label}</title></circle>"
        )
    lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _render_html(analysis: Analysis, annotation: str) -> str:
    rows = []
    for finding in analysis.findings:
        rows.append(
            "<tr>"
            f"<td><code>{html.escape(finding.rule_id)}</code></td>"
            f"<td>{html.escape(finding.severity)}</td>"
            f"<td>{html.escape(finding.piece_id)}</td>"
            f"<td>{html.escape(finding.message)}</td>"
            f"<td>{_format_number(finding.measured)}</td>"
            f"<td>{_format_number(finding.threshold)}</td>"
            "</tr>"
        )
    finding_rows = "\n".join(rows) or '<tr><td colspan="6">No geometry findings.</td></tr>'
    limitations = "".join(f"<li>{html.escape(item)}</li>" for item in LIMITATIONS)
    source_summary = (
        f"Source: {analysis.pattern.source_name} | Pieces: {len(analysis.pattern.pieces)} | "
        f"Findings: {len(analysis.findings)}"
    )
    policy_summary = (
        f"Policy: minimum feature {_format_number(analysis.policy.min_feature_mm)} mm; "
        f"notch {_format_number(analysis.policy.notch_angle_deg)} deg; "
        f"tip {_format_number(analysis.policy.tip_angle_deg)} deg; "
        f"flatness {_format_number(analysis.policy.flatness_mm)} mm."
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>GrozeCheck report - {html.escape(analysis.pattern.source_name)}</title>
  <style>
    :root {{
      color-scheme: light;
      font-family: system-ui, sans-serif;
      background: #f1f5f9;
      color: #0f172a;
    }}
    body {{ max-width: 1100px; margin: 0 auto; padding: 2rem; }}
    header, section {{
      background: white;
      border: 1px solid #cbd5e1;
      border-radius: 12px;
      padding: 1rem;
      margin-bottom: 1rem;
    }}
    .status {{ font-weight: 800; color: {"#b91c1c" if analysis.findings else "#0369a1"}; }}
    svg {{ width: 100%; height: auto; border: 1px solid #cbd5e1; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{
      border-bottom: 1px solid #e2e8f0;
      padding: 0.55rem;
      text-align: left;
      vertical-align: top;
    }}
    code {{ font-family: ui-monospace, monospace; }}
  </style>
</head>
<body>
  <header>
    <h1>GrozeCheck geometry review</h1>
    <p class="status">{analysis.status}</p>
    <p><code>{html.escape(source_summary)}</code></p>
    <p>{html.escape(policy_summary)}</p>
  </header>
  <section>
    <h2>Annotated pattern</h2>
{annotation}
  </section>
  <section>
    <h2>Findings</h2>
    <table>
      <thead>
        <tr>
          <th>Rule</th><th>Severity</th><th>Piece</th>
          <th>Evidence</th><th>Measured</th><th>Threshold</th>
        </tr>
      </thead>
      <tbody>{finding_rows}</tbody>
    </table>
  </section>
  <section>
    <h2>Limits</h2>
    <ul>{limitations}</ul>
  </section>
</body>
</html>
"""


def _piece_status_color(findings: list[Finding]) -> str:
    if any(finding.severity == "critical" for finding in findings):
        return "#fecaca"
    if findings:
        return "#fde68a"
    return "#bae6fd"


def _polygon_path(polygon: Polygon) -> str:
    rings = [polygon.exterior, *polygon.interiors]
    commands: list[str] = []
    for ring in rings:
        coordinates = list(ring.coords)
        commands.append(
            "M "
            + " L ".join(f"{_format_number(x)} {_format_number(y)}" for x, y in coordinates[:-1])
            + " Z"
        )
    return " ".join(commands)


def _csv_text(value: str) -> str:
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def _number(value: float) -> int | float:
    rounded = round(float(value), 6)
    return int(rounded) if rounded.is_integer() else rounded


def _format_number(value: float) -> str:
    return f"{float(value):.6f}".rstrip("0").rstrip(".") or "0"
