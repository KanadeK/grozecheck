"""Internal immutable geometry contracts."""

from dataclasses import dataclass
from typing import Literal

from shapely.geometry import Polygon


@dataclass(frozen=True, slots=True)
class Piece:
    """One normalized glass piece in millimeters."""

    id: str
    polygon: Polygon
    fill: str
    source_index: int

    @property
    def hole_count(self) -> int:
        return len(self.polygon.interiors)


@dataclass(frozen=True, slots=True)
class Pattern:
    """A fully parsed, bounded SVG pattern."""

    source_name: str
    source_sha256: str
    width_mm: float
    height_mm: float
    pieces: tuple[Piece, ...]


@dataclass(frozen=True, slots=True)
class Policy:
    """Declared screening thresholds recorded in every analysis."""

    min_feature_mm: float
    notch_angle_deg: float
    tip_angle_deg: float
    flatness_mm: float


@dataclass(frozen=True, slots=True)
class Finding:
    """One evidence-backed geometry review prompt."""

    rule_id: str
    severity: Literal["critical", "review"]
    piece_id: str
    message: str
    x_mm: float
    y_mm: float
    measured: float
    threshold: float

    def sort_key(self) -> tuple[str, str, float, float]:
        return self.piece_id, self.rule_id, self.x_mm, self.y_mm


@dataclass(frozen=True, slots=True)
class Analysis:
    """A pattern, its explicit policy, and all ordered findings."""

    pattern: Pattern
    policy: Policy
    findings: tuple[Finding, ...]

    @property
    def status(self) -> Literal["NO_FINDINGS", "REVIEW"]:
        return "REVIEW" if self.findings else "NO_FINDINGS"
