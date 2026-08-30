import csv
import io
import json
from pathlib import Path
from xml.etree import ElementTree

import pytest
from shapely.geometry import Polygon

from grozecheck.models import Analysis, Finding, Pattern, Piece, Policy
from grozecheck.reports import ARTIFACT_NAMES, ReportError, write_reports
from grozecheck.rules import analyze_pattern
from grozecheck.svg_input import load_pattern

EXAMPLES = Path(__file__).parents[1] / "examples"
POLICY = Policy(8.0, 75.0, 30.0, 0.2)


def risky_analysis() -> Analysis:
    pattern = load_pattern(EXAMPLES / "risky-panel.svg", flatness_mm=POLICY.flatness_mm)
    return analyze_pattern(pattern, POLICY)


def test_writes_the_complete_artifact_contract(tmp_path: Path) -> None:
    output = tmp_path / "report"

    written = write_reports(risky_analysis(), output)

    assert tuple(path.name for path in written) == ARTIFACT_NAMES
    assert tuple(sorted(path.name for path in output.iterdir())) == tuple(sorted(ARTIFACT_NAMES))
    payload = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["status"] == "REVIEW"
    assert payload["summary"]["piece_count"] == 5
    assert {finding["rule_id"] for finding in payload["findings"]} == {
        "G001",
        "G002",
        "G003",
        "G004",
        "G005",
    }
    ElementTree.parse(output / "annotated.svg")
    assert "<script" not in (output / "report.html").read_text(encoding="utf-8").lower()


def test_reports_are_byte_stable_across_independent_directories(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"

    write_reports(risky_analysis(), first)
    write_reports(risky_analysis(), second)

    assert {name: (first / name).read_bytes() for name in ARTIFACT_NAMES} == {
        name: (second / name).read_bytes() for name in ARTIFACT_NAMES
    }


def test_csv_neutralizes_formula_like_piece_ids(tmp_path: Path) -> None:
    polygon = Polygon([(0, 0), (20, 0), (20, 20), (0, 20)])
    piece = Piece(id="=HYPERLINK", polygon=polygon, fill="#000", source_index=1)
    pattern = Pattern("formula.svg", "0" * 64, 20, 20, (piece,))
    finding = Finding("G001", "critical", piece.id, "review", 10, 10, 1, 0)
    analysis = Analysis(pattern, POLICY, (finding,))
    output = tmp_path / "formula"

    write_reports(analysis, output)

    rows = list(csv.DictReader(io.StringIO((output / "findings.csv").read_text("utf-8"))))
    assert rows[0]["piece_id"] == "'=HYPERLINK"
    assert json.loads((output / "report.json").read_text("utf-8"))["pieces"][0]["id"] == piece.id


def test_generated_markup_escapes_untrusted_piece_labels(tmp_path: Path) -> None:
    polygon = Polygon([(0, 0), (20, 0), (20, 20), (0, 20)])
    piece = Piece(id="<bad&label>", polygon=polygon, fill="#000", source_index=1)
    pattern = Pattern("unsafe.svg", "0" * 64, 20, 20, (piece,))
    analysis = Analysis(pattern, POLICY, ())
    output = tmp_path / "escaped"

    write_reports(analysis, output)

    svg = (output / "annotated.svg").read_text("utf-8")
    report_html = (output / "report.html").read_text("utf-8")
    ElementTree.fromstring(svg)
    assert "<bad&label>" not in svg
    assert "<bad&label>" not in report_html
    assert "&lt;bad&amp;label&gt;" in svg
    assert "&lt;bad&amp;label&gt;" in report_html


def test_refuses_to_mix_with_existing_evidence(tmp_path: Path) -> None:
    output = tmp_path / "occupied"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("preserve", encoding="utf-8")

    with pytest.raises(ReportError, match="not empty"):
        write_reports(risky_analysis(), output)

    assert marker.read_text(encoding="utf-8") == "preserve"
    assert tuple(path.name for path in output.iterdir()) == ("keep.txt",)
