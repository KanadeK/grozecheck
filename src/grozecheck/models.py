"""Internal immutable geometry contracts."""

from dataclasses import dataclass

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
