"""Transparent stained-glass geometry screening rules."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient

from grozecheck.models import Analysis, Finding, Pattern, Piece, Policy


@dataclass(frozen=True, slots=True)
class RuleDefinition:
    id: str
    severity: Literal["critical", "review"]
    title: str
    meaning: str
    repair: str


RULES = {
    "G001": RuleDefinition(
        id="G001",
        severity="critical",
        title="Enclosed internal cut",
        meaning=(
            "The piece contains a fully enclosed hole that ordinary score-and-break cannot release."
        ),
        repair=(
            "Split or open the contour, redesign the piece, or document a specialized "
            "cutting process."
        ),
    ),
    "G002": RuleDefinition(
        id="G002",
        severity="review",
        title="Sharp inward notch",
        meaning="A re-entrant corner is sharper than the declared notch-angle threshold.",
        repair=(
            "Round, widen, or split the inward corner and confirm the new cutting sequence "
            "physically."
        ),
    ),
    "G003": RuleDefinition(
        id="G003",
        severity="review",
        title="Narrow neck",
        meaning="The piece disconnects when eroded by half the declared minimum feature width.",
        repair="Widen the connecting neck or split the design into independently cut pieces.",
    ),
    "G004": RuleDefinition(
        id="G004",
        severity="review",
        title="Fragile outward tip",
        meaning="A convex point is sharper than the declared tip-angle threshold.",
        repair="Round or widen the point, then test it with the intended glass and process.",
    ),
    "G005": RuleDefinition(
        id="G005",
        severity="review",
        title="No declared-width core",
        meaning="The entire piece disappears under half-width erosion.",
        repair=(
            "Widen the piece, enlarge the pattern, merge it, or choose a documented specialized "
            "process."
        ),
    ),
}


def analyze_pattern(pattern: Pattern, policy: Policy) -> Analysis:
    """Apply every v0.1 rule and return stable evidence ordering."""

    findings = [finding for piece in pattern.pieces for finding in _analyze_piece(piece, policy)]
    return Analysis(
        pattern=pattern,
        policy=policy,
        findings=tuple(sorted(findings, key=Finding.sort_key)),
    )


def _analyze_piece(piece: Piece, policy: Policy) -> tuple[Finding, ...]:
    findings: list[Finding] = []
    polygon = orient(piece.polygon, sign=1.0)

    for interior in polygon.interiors:
        marker = Polygon(interior).representative_point()
        findings.append(
            _finding(
                "G001",
                piece.id,
                marker.x,
                marker.y,
                measured=1.0,
                threshold=0.0,
                detail="enclosed hole detected",
            )
        )

    for point, angle, convex in _vertex_angles(polygon):
        if not convex and angle < policy.notch_angle_deg:
            findings.append(
                _finding(
                    "G002",
                    piece.id,
                    point[0],
                    point[1],
                    measured=angle,
                    threshold=policy.notch_angle_deg,
                    detail=f"notch angle {angle:.2f} deg",
                )
            )
        elif convex and angle < policy.tip_angle_deg:
            findings.append(
                _finding(
                    "G004",
                    piece.id,
                    point[0],
                    point[1],
                    measured=angle,
                    threshold=policy.tip_angle_deg,
                    detail=f"tip angle {angle:.2f} deg",
                )
            )

    erosion_radius = policy.min_feature_mm / 2.0
    eroded = polygon.buffer(-erosion_radius, join_style="mitre")
    marker = polygon.representative_point()
    if eroded.is_empty:
        findings.append(
            _finding(
                "G005",
                piece.id,
                marker.x,
                marker.y,
                measured=0.0,
                threshold=policy.min_feature_mm,
                detail=f"empty after {erosion_radius:.2f} mm inward buffer",
            )
        )
    elif isinstance(eroded, MultiPolygon) and len(eroded.geoms) > 1:
        findings.append(
            _finding(
                "G003",
                piece.id,
                marker.x,
                marker.y,
                measured=float(len(eroded.geoms)),
                threshold=policy.min_feature_mm,
                detail=f"split into {len(eroded.geoms)} cores after inward buffer",
            )
        )

    return tuple(findings)


def _vertex_angles(polygon: Polygon) -> tuple[tuple[tuple[float, float], float, bool], ...]:
    coordinates = list(polygon.exterior.coords)[:-1]
    angles: list[tuple[tuple[float, float], float, bool]] = []
    for index, current in enumerate(coordinates):
        previous = coordinates[index - 1]
        following = coordinates[(index + 1) % len(coordinates)]
        incoming = (current[0] - previous[0], current[1] - previous[1])
        outgoing = (following[0] - current[0], following[1] - current[1])
        incoming_length = math.hypot(*incoming)
        outgoing_length = math.hypot(*outgoing)
        if incoming_length == 0 or outgoing_length == 0:
            continue
        cross = incoming[0] * outgoing[1] - incoming[1] * outgoing[0]
        if math.isclose(cross, 0.0, abs_tol=1e-12):
            continue
        rays_dot = (-incoming[0]) * outgoing[0] + (-incoming[1]) * outgoing[1]
        cosine = max(-1.0, min(1.0, rays_dot / (incoming_length * outgoing_length)))
        angle = math.degrees(math.acos(cosine))
        angles.append(((float(current[0]), float(current[1])), angle, cross > 0))
    return tuple(angles)


def _finding(
    rule_id: str,
    piece_id: str,
    x_mm: float,
    y_mm: float,
    *,
    measured: float,
    threshold: float,
    detail: str,
) -> Finding:
    definition = RULES[rule_id]
    return Finding(
        rule_id=rule_id,
        severity=definition.severity,
        piece_id=piece_id,
        message=f"{definition.title}: {detail}.",
        x_mm=float(x_mm),
        y_mm=float(y_mm),
        measured=float(measured),
        threshold=float(threshold),
    )
