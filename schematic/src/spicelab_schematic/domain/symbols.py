"""Symbol geometry and its correspondence to projected terminals."""

from __future__ import annotations

from dataclasses import dataclass

from .geometry import Bounds, Direction, Placement, Point, Rotation
from .graph import InterfacePath, Occurrence


class UnsupportedSymbolError(ValueError):
    """The occurrence has no symbol in the supported profile."""


@dataclass(frozen=True, slots=True)
class Anchor:
    path: InterfacePath
    position: Point
    outward: Direction


@dataclass(frozen=True, slots=True)
class GlyphText:
    position: Point
    text: str


@dataclass(frozen=True, slots=True)
class SymbolDefinition:
    body: Bounds
    strokes: tuple[tuple[Point, ...], ...]
    anchors: tuple[Anchor, ...]
    labels: tuple[GlyphText, ...]
    rotations: tuple[Rotation, ...] = tuple(Rotation)
    reflection_allowed: bool = False

    def validate_for(self, occurrence: Occurrence) -> None:
        paths = {anchor.path for anchor in self.anchors}
        positions = {anchor.position for anchor in self.anchors}
        if (
            len(paths) != len(self.anchors)
            or len(positions) != len(self.anchors)
            or paths != {ref.interface for ref in occurrence.terminals}
        ):
            raise ValueError(f"{occurrence.path!r}: symbol anchors do not match terminals")

    def place(self, placement: Placement) -> SymbolDefinition:
        if placement.rotation not in self.rotations or (
            placement.reflected and not self.reflection_allowed
        ):
            raise ValueError("Unsupported symbol orientation")
        return SymbolDefinition(
            placement.bounds(self.body),
            tuple(tuple(map(placement.point, stroke)) for stroke in self.strokes),
            tuple(
                Anchor(
                    anchor.path,
                    placement.point(anchor.position),
                    placement.direction(anchor.outward),
                )
                for anchor in self.anchors
            ),
            tuple(GlyphText(placement.point(label.position), label.text) for label in self.labels),
            self.rotations,
            self.reflection_allowed,
        )
