"""Candidate geometry and immutable validated schematic output."""

from collections.abc import Mapping
from dataclasses import InitVar, dataclass

from .geometry import Bounds, Direction, Placement, Point, WireSegment
from .graph import BoundaryTerminal, NetRef, OccurrencePath
from .symbols import SymbolDefinition


class InvalidLayoutConstraintError(ValueError):
    """The supplied layout does not cover the requested sheet."""


class SchematicValidationError(ValueError):
    """The candidate geometry fails a schematic invariant."""


@dataclass(frozen=True, slots=True)
class BoundaryPlacement:
    position: Point
    outward: Direction


@dataclass(frozen=True, slots=True)
class ExplicitLayout:
    placements: Mapping[OccurrencePath, Placement]
    boundary_positions: Mapping[BoundaryTerminal, BoundaryPlacement]
    wires: tuple[WireSegment, ...]
    junctions: frozenset[Point] = frozenset()
    clearance: int = 0
    crossings: frozenset[Point] = frozenset()
    label_obstacles: tuple[Bounds, ...] = ()


@dataclass(frozen=True, slots=True)
class SheetGeometry:
    path: OccurrencePath
    symbols: tuple[SymbolDefinition, ...]
    boundary: tuple[tuple[BoundaryTerminal, BoundaryPlacement], ...]
    wires: tuple[WireSegment, ...]
    junctions: frozenset[Point]
    opens: tuple[Point, ...]
    stubs: tuple[tuple[Point, str], ...]
    crossings: frozenset[Point] = frozenset()
    clearance: int = 0
    label_obstacles: tuple[Bounds, ...] = ()
    wire_nets: tuple[NetRef, ...] | None = None
    search_expansions: int = 0


_VALIDATED = object()


@dataclass(frozen=True, slots=True)
class SchematicDocument:
    geometry: SheetGeometry
    _validation: InitVar[object]

    def __post_init__(self, _validation: object) -> None:
        if _validation is not _VALIDATED:
            raise TypeError("Schematic documents must be validated before construction")
