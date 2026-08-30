import hashlib
from pathlib import Path
from xml.etree import ElementTree

import pytest

import grozecheck.svg_input as svg_input
from grozecheck.svg_input import PatternInputError, load_pattern

EXAMPLES = Path(__file__).parents[1] / "examples"


def test_loads_actual_size_shapes_as_millimeter_pieces() -> None:
    pattern = load_pattern(EXAMPLES / "clean-panel.svg", flatness_mm=0.2)

    assert pattern.width_mm == pytest.approx(80.0)
    assert pattern.height_mm == pytest.approx(40.0)
    assert [piece.id for piece in pattern.pieces] == ["clear-sky", "round-sun"]
    assert pattern.pieces[0].polygon.area > 800
    assert pattern.pieces[1].polygon.area == pytest.approx(706.9, rel=0.01)


def test_preserves_compound_path_hole_topology() -> None:
    pattern = load_pattern(EXAMPLES / "risky-panel.svg", flatness_mm=0.2)

    hole_piece = pattern.pieces[0]
    assert hole_piece.id == "enclosed-hole"
    assert hole_piece.hole_count == 1
    assert len(hole_piece.polygon.interiors) == 1


def test_unitless_dimensions_require_an_explicit_scale() -> None:
    with pytest.raises(PatternInputError, match="--mm-per-unit"):
        load_pattern(EXAMPLES / "invalid-scale.svg", flatness_mm=0.2)

    pattern = load_pattern(EXAMPLES / "invalid-scale.svg", flatness_mm=0.2, mm_per_unit=0.5)
    assert pattern.width_mm == pytest.approx(50.0)
    assert pattern.height_mm == pytest.approx(25.0)
    assert pattern.pieces[0].polygon.bounds == pytest.approx((2.5, 2.5, 47.5, 22.5))


def test_reifies_group_transforms_before_scaling(tmp_path: Path) -> None:
    source = tmp_path / "transformed.svg"
    source.write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" width="40mm" height="20mm" viewBox="0 0 40 20">
        <g transform="translate(10 5)">
          <rect id="moved" x="0" y="0" width="20" height="10" fill="#000"/>
        </g>
        </svg>""",
        encoding="utf-8",
    )

    pattern = load_pattern(source, flatness_mm=0.2)

    assert pattern.pieces[0].polygon.bounds == pytest.approx((10.0, 5.0, 30.0, 15.0))


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (
            '<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///secret">]>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm"/>',
            "DOCTYPE and entities",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            "<script>1</script></svg>",
            "unsupported SVG element",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<path id="open" d="M0 0 L10 0" fill="#000"/></svg>',
            "closed contour",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<path id="bow" d="M0 0 L10 10 L0 10 L10 0 Z" fill="#000"/></svg>',
            "invalid polygon",
        ),
    ],
)
def test_rejects_unsafe_or_partial_svg_inputs(tmp_path: Path, body: str, message: str) -> None:
    source = tmp_path / "bad.svg"
    source.write_text(body, encoding="utf-8")

    with pytest.raises(PatternInputError, match=message):
        load_pattern(source, flatness_mm=0.2)


def test_rejects_duplicate_piece_ids(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.svg"
    source.write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" width="30mm" height="10mm">
        <rect id="same" x="0" y="0" width="10" height="10" fill="#000"/>
        <rect id="same" x="20" y="0" width="10" height="10" fill="#000"/>
        </svg>""",
        encoding="utf-8",
    )

    with pytest.raises(PatternInputError, match="duplicate piece id"):
        load_pattern(source, flatness_mm=0.2)


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("<not-svg/>", "root must be"),
        ("<svg>", "invalid SVG XML"),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<use href="https://example.invalid/piece.svg#x"/></svg>',
            "external SVG references",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<rect width="10" height="10" fill="url(#paint)"/></svg>',
            "URL paint",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<rect width="10" height="10" fill="none"/></svg>',
            "no supported visible filled pieces",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<rect width="10" height="10" fill="#000" opacity="0"/></svg>',
            "no supported visible filled pieces",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
            '<rect width="10" height="10" fill="#000" fill-opacity="0"/></svg>',
            "no supported visible filled pieces",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" height="10mm"/>',
            "width is required",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10px"/>',
            "must both use physical or unitless units",
        ),
    ],
)
def test_rejects_other_unsupported_svg_boundaries(tmp_path: Path, body: str, message: str) -> None:
    source = tmp_path / "unsupported.svg"
    source.write_text(body, encoding="utf-8")

    with pytest.raises(PatternInputError, match=message):
        load_pattern(source, flatness_mm=0.2)


def test_rejects_missing_file_and_physical_scale_override(tmp_path: Path) -> None:
    with pytest.raises(PatternInputError, match="cannot read SVG"):
        load_pattern(tmp_path / "missing.svg", flatness_mm=0.2)

    with pytest.raises(PatternInputError, match="cannot override physical"):
        load_pattern(EXAMPLES / "clean-panel.svg", flatness_mm=0.2, mm_per_unit=1.0)


def test_analysis_uses_the_same_bytes_that_passed_preflight(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "changing.svg"
    original = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
        b'<rect id="original" width="10" height="10" fill="#000"/></svg>'
    )
    replacement = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm">'
        '<rect id="replacement" width="10" height="10" fill="#000"/></svg>'
    )
    source.write_bytes(original)
    preflight = svg_input._preflight_xml

    def replace_after_preflight(raw: bytes) -> ElementTree.Element:
        root = preflight(raw)
        source.write_text(replacement, encoding="utf-8")
        return root

    monkeypatch.setattr(svg_input, "_preflight_xml", replace_after_preflight)

    pattern = load_pattern(source, flatness_mm=0.2)

    assert pattern.source_sha256 == hashlib.sha256(original).hexdigest()
    assert [piece.id for piece in pattern.pieces] == ["original"]
