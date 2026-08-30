from shapely.geometry import Polygon

from grozecheck.models import Pattern, Piece, Policy
from grozecheck.rules import analyze_pattern

POLICY = Policy(
    min_feature_mm=8.0,
    notch_angle_deg=75.0,
    tip_angle_deg=30.0,
    flatness_mm=0.2,
)


def make_pattern(*polygons: Polygon) -> Pattern:
    pieces = tuple(
        Piece(id=f"piece-{index}", polygon=polygon, fill="#000000", source_index=index)
        for index, polygon in enumerate(polygons, start=1)
    )
    return Pattern(
        source_name="synthetic.svg",
        source_sha256="0" * 64,
        width_mm=200.0,
        height_mm=100.0,
        pieces=pieces,
    )


def rule_ids(polygon: Polygon) -> set[str]:
    analysis = analyze_pattern(make_pattern(polygon), POLICY)
    return {finding.rule_id for finding in analysis.findings}


def test_clean_rectangle_has_no_findings() -> None:
    assert rule_ids(Polygon([(0, 0), (30, 0), (30, 20), (0, 20)])) == set()


def test_g001_reports_each_enclosed_hole() -> None:
    polygon = Polygon(
        [(0, 0), (40, 0), (40, 40), (0, 40)],
        [
            [(5, 5), (10, 5), (10, 10), (5, 10)],
            [(25, 25), (35, 25), (35, 35), (25, 35)],
        ],
    )

    findings = analyze_pattern(make_pattern(polygon), POLICY).findings

    assert [finding.rule_id for finding in findings].count("G001") == 2
    assert all(finding.severity == "critical" for finding in findings if finding.rule_id == "G001")


def test_g002_reports_a_sharp_inward_notch() -> None:
    polygon = Polygon([(0, 0), (40, 0), (40, 30), (24, 30), (20, 10), (16, 30), (0, 30)])

    findings = analyze_pattern(make_pattern(polygon), POLICY).findings
    notch = next(finding for finding in findings if finding.rule_id == "G002")

    assert notch.measured < POLICY.notch_angle_deg
    assert notch.x_mm == 20
    assert notch.y_mm == 10


def test_g003_reports_a_neck_that_disconnects_under_erosion() -> None:
    polygon = Polygon(
        [
            (0, 0),
            (20, 0),
            (20, 13),
            (40, 13),
            (40, 0),
            (60, 0),
            (60, 30),
            (40, 30),
            (40, 17),
            (20, 17),
            (20, 30),
            (0, 30),
        ]
    )

    ids = rule_ids(polygon)

    assert "G003" in ids
    assert "G005" not in ids


def test_g004_reports_a_fragile_convex_tip() -> None:
    polygon = Polygon([(0, 44), (10, 0), (20, 44)])

    findings = analyze_pattern(make_pattern(polygon), POLICY).findings
    tip = next(finding for finding in findings if finding.rule_id == "G004")

    assert tip.measured < POLICY.tip_angle_deg
    assert (tip.x_mm, tip.y_mm) == (10, 0)


def test_g005_reports_a_piece_with_no_declared_width_core() -> None:
    polygon = Polygon([(0, 0), (6, 0), (6, 30), (0, 30)])

    ids = rule_ids(polygon)

    assert "G005" in ids
    assert "G003" not in ids


def test_findings_are_stably_sorted_by_piece_rule_and_location() -> None:
    thin = Polygon([(0, 0), (6, 0), (6, 30), (0, 30)])
    hole = Polygon(
        [(0, 0), (30, 0), (30, 30), (0, 30)],
        [[(10, 10), (20, 10), (20, 20), (10, 20)]],
    )

    findings = analyze_pattern(make_pattern(thin, hole), POLICY).findings

    assert list(findings) == sorted(findings, key=lambda finding: finding.sort_key())
