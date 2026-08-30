"""Fail-closed SVG boundary and geometry normalization."""

from __future__ import annotations

import hashlib
import io
import math
import re
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from shapely.geometry import Polygon
from shapely.validation import explain_validity
from svgelements import SVG, Close, Line, Move, Shape
from svgelements import Path as SvgPath

from grozecheck.models import Pattern, Piece

MAX_INPUT_BYTES = 10 * 1024 * 1024
MAX_SHAPES = 2_000
MAX_POINTS = 200_000
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
ALLOWED_SVG_ELEMENTS = {
    "svg",
    "g",
    "defs",
    "title",
    "desc",
    "metadata",
    "use",
    "path",
    "polygon",
    "polyline",
    "rect",
    "circle",
    "ellipse",
}
UNSAFE_ELEMENTS = {"script", "foreignObject", "image"}
LENGTH_RE = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(mm|cm|in|pt|pc|px)?\s*$"
)
MM_PER_UNIT = {
    "mm": 1.0,
    "cm": 10.0,
    "in": 25.4,
    "pt": 25.4 / 72.0,
    "pc": 25.4 / 6.0,
}


class PatternInputError(ValueError):
    """The SVG cannot be analyzed completely under the public contract."""


def load_pattern(
    source: Path,
    *,
    flatness_mm: float,
    mm_per_unit: float | None = None,
) -> Pattern:
    """Load supported visible SVG shapes as valid millimeter polygons."""

    if not math.isfinite(flatness_mm) or flatness_mm <= 0:
        raise PatternInputError("flatness must be a finite positive number")
    if mm_per_unit is not None and (not math.isfinite(mm_per_unit) or mm_per_unit <= 0):
        raise PatternInputError("--mm-per-unit must be a finite positive number")

    raw = _read_bounded(source)
    root = _preflight_xml(raw)
    width_mm, height_mm, uses_override = _physical_size(root, mm_per_unit)

    try:
        svg = SVG.parse(io.BytesIO(raw), reify=True, ppi=96.0, on_error="raise")
    except Exception as exc:
        raise PatternInputError(f"SVG parser rejected the document: {exc}") from exc

    parsed_width = float(svg.width)
    parsed_height = float(svg.height)
    if parsed_width <= 0 or parsed_height <= 0:
        raise PatternInputError("SVG width and height must be positive")
    scale_x = width_mm / parsed_width
    scale_y = height_mm / parsed_height
    if not math.isclose(scale_x, scale_y, rel_tol=1e-6, abs_tol=1e-9):
        origin = "--mm-per-unit" if uses_override else "physical dimensions"
        raise PatternInputError(f"{origin} produces non-uniform SVG scale")

    tolerance = flatness_mm / scale_x
    pieces: list[Piece] = []
    element_ids: set[str] = set()
    point_count = 0
    shape_index = 0

    for element in svg.elements():
        if not isinstance(element, Shape) or not _is_visible_filled(element):
            continue
        shape_index += 1
        if shape_index > MAX_SHAPES:
            raise PatternInputError(f"SVG exceeds the {MAX_SHAPES} drawable-shape budget")

        element_id = str(element.id or f"piece-{shape_index:04d}")
        if element_id in element_ids:
            raise PatternInputError(f"duplicate piece id: {element_id}")
        element_ids.add(element_id)

        rings: list[Polygon] = []
        path = SvgPath(element)
        for subpath in path.as_subpaths():
            points = _flatten_subpath(subpath, tolerance)
            if len(points) < 4 or not _same_point(points[0], points[-1]):
                raise PatternInputError(f"piece {element_id!r} must contain a closed contour")
            mm_points = tuple((x * scale_x, y * scale_x) for x, y in points)
            if not all(math.isfinite(value) for point in mm_points for value in point):
                raise PatternInputError(f"piece {element_id!r} contains non-finite coordinates")
            point_count += len(mm_points)
            if point_count > MAX_POINTS:
                raise PatternInputError(f"SVG exceeds the {MAX_POINTS} flattened-point budget")
            ring = Polygon(mm_points)
            if ring.is_empty or ring.area <= 1e-9 or not ring.is_valid:
                detail = explain_validity(ring)
                raise PatternInputError(f"piece {element_id!r} has an invalid polygon: {detail}")
            rings.append(ring)

        if not rings:
            raise PatternInputError(f"piece {element_id!r} has no closed contour")
        polygons = _assemble_polygons(element_id, rings)
        fill = str(element.fill)
        for outer_index, polygon in enumerate(polygons, start=1):
            piece_id = element_id if len(polygons) == 1 else f"{element_id}:{outer_index}"
            pieces.append(
                Piece(
                    id=piece_id,
                    polygon=polygon,
                    fill=fill,
                    source_index=shape_index,
                )
            )

    if not pieces:
        raise PatternInputError("SVG contains no supported visible filled pieces")

    return Pattern(
        source_name=source.name,
        source_sha256=hashlib.sha256(raw).hexdigest(),
        width_mm=width_mm,
        height_mm=height_mm,
        pieces=tuple(pieces),
    )


def _read_bounded(source: Path) -> bytes:
    try:
        with source.open("rb") as handle:
            raw = handle.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise PatternInputError(f"cannot read SVG: {exc}") from exc
    if len(raw) > MAX_INPUT_BYTES:
        raise PatternInputError(f"SVG exceeds the {MAX_INPUT_BYTES}-byte input budget")
    return raw


def _preflight_xml(raw: bytes) -> ElementTree.Element:
    upper = raw.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise PatternInputError("SVG DOCTYPE and entities are not supported")
    try:
        root = ElementTree.fromstring(raw)
    except ElementTree.ParseError as exc:
        raise PatternInputError(f"invalid SVG XML: {exc}") from exc
    if _local_name(root.tag) != "svg":
        raise PatternInputError("document root must be an SVG element")

    for element in root.iter():
        namespace, local_name = _split_tag(element.tag)
        if local_name in UNSAFE_ELEMENTS:
            raise PatternInputError(f"unsupported SVG element: {local_name}")
        if namespace in {"", SVG_NAMESPACE} and local_name not in ALLOWED_SVG_ELEMENTS:
            raise PatternInputError(f"unsupported SVG element: {local_name}")
        for attribute, value in element.attrib.items():
            if _local_name(attribute) == "href" and value and not value.startswith("#"):
                raise PatternInputError("external SVG references are not supported")
            if "url(" in value.lower():
                raise PatternInputError("SVG URL paint and resource references are not supported")
    return root


def _physical_size(
    root: ElementTree.Element, mm_per_unit: float | None
) -> tuple[float, float, bool]:
    width_value, width_unit = _parse_length(root.get("width"), "width")
    height_value, height_unit = _parse_length(root.get("height"), "height")
    width_factor = MM_PER_UNIT.get(width_unit or "")
    height_factor = MM_PER_UNIT.get(height_unit or "")
    physical = width_factor is not None and height_factor is not None
    unitless = width_unit in {None, "px"} and height_unit in {None, "px"}

    if physical:
        if mm_per_unit is not None:
            raise PatternInputError("--mm-per-unit cannot override physical SVG dimensions")
        assert width_factor is not None
        assert height_factor is not None
        width_mm = width_value * width_factor
        height_mm = height_value * height_factor
        uses_override = False
    elif unitless:
        if mm_per_unit is None:
            raise PatternInputError("unitless or pixel SVG dimensions require --mm-per-unit")
        width_mm = width_value * mm_per_unit
        height_mm = height_value * mm_per_unit
        uses_override = True
    else:
        raise PatternInputError("SVG width and height must both use physical or unitless units")

    if width_mm <= 0 or height_mm <= 0:
        raise PatternInputError("SVG width and height must be positive")
    return width_mm, height_mm, uses_override


def _parse_length(value: str | None, name: str) -> tuple[float, str | None]:
    if value is None:
        raise PatternInputError(f"SVG {name} is required")
    match = LENGTH_RE.fullmatch(value)
    if match is None:
        raise PatternInputError(f"SVG {name} has an unsupported length: {value!r}")
    number = float(match.group(1))
    if not math.isfinite(number):
        raise PatternInputError(f"SVG {name} must be finite")
    return number, match.group(2)


def _is_visible_filled(element: Shape) -> bool:
    fill = getattr(element, "fill", None)
    if fill is None or getattr(fill, "value", None) is None or getattr(fill, "alpha", 255) == 0:
        return False
    values = getattr(element, "values", {})
    return (
        not _zero_opacity(values.get("opacity"))
        and values.get("display") != "none"
        and values.get("visibility") not in {"hidden", "collapse"}
    )


def _zero_opacity(raw: object) -> bool:
    if not isinstance(raw, str):
        return False
    value = raw.strip()
    if value.endswith("%"):
        value = value[:-1]
    try:
        return float(value) == 0
    except ValueError:
        return False


def _flatten_subpath(subpath: Any, tolerance: float) -> tuple[tuple[float, float], ...]:
    points: list[tuple[float, float]] = []
    closed = False
    for segment in subpath.segments(transformed=True):
        if isinstance(segment, Move):
            points.append(_xy(segment.end))
        elif isinstance(segment, Close):
            closed = True
        elif isinstance(segment, Line):
            points.append(_xy(segment.end))
        else:
            points.extend(_flatten_curve(segment, tolerance))
    if closed and points and not _same_point(points[0], points[-1]):
        points.append(points[0])
    return tuple(_deduplicate_adjacent(points))


def _flatten_curve(segment: Any, tolerance: float) -> list[tuple[float, float]]:
    result: list[tuple[float, float]] = []

    def visit(
        t0: float,
        p0: tuple[float, float],
        t1: float,
        p1: tuple[float, float],
        depth: int,
    ) -> None:
        span = t1 - t0
        samples = [
            _xy(segment.point(t0 + span * 0.25)),
            _xy(segment.point(t0 + span * 0.5)),
            _xy(segment.point(t0 + span * 0.75)),
        ]
        if (
            depth >= 20
            or max(_point_line_distance(point, p0, p1) for point in samples) <= tolerance
        ):
            result.append(p1)
            return
        midpoint_t = (t0 + t1) / 2
        midpoint = samples[1]
        visit(t0, p0, midpoint_t, midpoint, depth + 1)
        visit(midpoint_t, midpoint, t1, p1, depth + 1)

    visit(0.0, _xy(segment.point(0.0)), 1.0, _xy(segment.point(1.0)), 0)
    return result


def _assemble_polygons(element_id: str, rings: list[Polygon]) -> tuple[Polygon, ...]:
    ordered = sorted(rings, key=lambda polygon: (-polygon.area, polygon.bounds))
    parents: list[int | None] = []
    for index, ring in enumerate(ordered):
        containers = [
            candidate
            for candidate in range(index)
            if ordered[candidate].contains(ring.representative_point())
        ]
        parent = (
            min(containers, key=lambda candidate: ordered[candidate].area) if containers else None
        )
        parents.append(parent)

    depths = [_ring_depth(index, parents) for index in range(len(ordered))]
    polygons: list[Polygon] = []
    for index, outer in enumerate(ordered):
        if depths[index] % 2:
            continue
        holes = [
            list(ordered[child].exterior.coords)
            for child, parent in enumerate(parents)
            if parent == index and depths[child] == depths[index] + 1
        ]
        polygon = Polygon(outer.exterior.coords, holes)
        if not polygon.is_valid:
            detail = explain_validity(polygon)
            raise PatternInputError(f"piece {element_id!r} has invalid contour nesting: {detail}")
        polygons.append(polygon)
    return tuple(polygons)


def _ring_depth(index: int, parents: list[int | None]) -> int:
    depth = 0
    parent = parents[index]
    while parent is not None:
        depth += 1
        parent = parents[parent]
    return depth


def _xy(point: Any) -> tuple[float, float]:
    return float(point.x), float(point.y)


def _point_line_distance(
    point: tuple[float, float], start: tuple[float, float], end: tuple[float, float]
) -> float:
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    if dx == 0 and dy == 0:
        return math.hypot(point[0] - start[0], point[1] - start[1])
    return abs(dy * point[0] - dx * point[1] + end[0] * start[1] - end[1] * start[0]) / math.hypot(
        dx, dy
    )


def _deduplicate_adjacent(
    points: list[tuple[float, float]],
) -> list[tuple[float, float]]:
    deduplicated: list[tuple[float, float]] = []
    for point in points:
        if not deduplicated or not _same_point(point, deduplicated[-1]):
            deduplicated.append(point)
    return deduplicated


def _same_point(left: tuple[float, float], right: tuple[float, float]) -> bool:
    return math.isclose(left[0], right[0], abs_tol=1e-9) and math.isclose(
        left[1], right[1], abs_tol=1e-9
    )


def _split_tag(tag: str) -> tuple[str, str]:
    if tag.startswith("{"):
        namespace, local_name = tag[1:].split("}", 1)
        return namespace, local_name
    return "", tag


def _local_name(tag: str) -> str:
    return _split_tag(tag)[1]
