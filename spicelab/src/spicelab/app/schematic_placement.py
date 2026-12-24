"""Deterministic placement for the supported schematic profile."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field

from circuit import (
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitorSpec,
    FilmCapacitorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
)
from spicelab.domain.schematic.document import (
    BoundaryPlacement,
    ExplicitLayout,
    InvalidLayoutConstraintError,
)
from spicelab.domain.schematic.geometry import Bounds, Direction, Placement, Point, Rotation
from spicelab.domain.schematic.graph import (
    BoundaryTerminal,
    InterfacePath,
    OccurrencePath,
    Sheet,
    TerminalRef,
)
from spicelab.domain.schematic.routing import LayoutFailure, RoutingConfig
from spicelab.domain.schematic.symbols import SymbolDefinition

_PASSIVE = (
    ResistorSpec,
    CeramicCapacitorSpec,
    FilmCapacitorSpec,
    BipolarElectrolyticCapacitorSpec,
    PolarizedElectrolyticCapacitorSpec,
)


@dataclass(frozen=True, slots=True)
class LayoutConstraints:
    placements: Mapping[OccurrencePath, Point | Placement] = field(default_factory=dict)
    boundary_positions: Mapping[tuple[OccurrencePath, InterfacePath], BoundaryPlacement] = field(
        default_factory=dict
    )
    label_obstacles: Mapping[OccurrencePath, tuple[Bounds, ...]] = field(default_factory=dict)
    clearance: int = 0
    routing: RoutingConfig = RoutingConfig()


def place(
    sheet: Sheet,
    constraints: LayoutConstraints,
    symbols: Mapping[OccurrencePath, SymbolDefinition],
    *,
    spacing: int = 20,
) -> ExplicitLayout:
    """Place connected acyclic passive circuits or honor a complete fixed layout."""
    paths = {child.path for child in sheet.children}
    if not constraints.placements.keys() <= paths:
        raise InvalidLayoutConstraintError(f"{sheet.path!r}: unknown occurrence placement")
    boundary_paths = {(ref.occurrence, ref.interface): ref for ref in sheet.boundary}
    if not constraints.boundary_positions.keys() <= boundary_paths.keys():
        raise InvalidLayoutConstraintError(f"{sheet.path!r}: unknown boundary placement")
    fixed = {
        path: value if isinstance(value, Placement) else Placement(value)
        for path, value in constraints.placements.items()
    }
    if fixed.keys() == paths:
        placements = fixed
    elif any(child.composite for child in sheet.children):
        placements = _place_blocks(sheet, spacing, fixed, symbols)
    else:
        placements = _passive_tree(sheet, spacing, fixed, symbols)
    boundary_positions = {
        boundary_paths[key]: value for key, value in constraints.boundary_positions.items()
    }
    boundaries = _place_boundaries(sheet, placements, boundary_positions, symbols)
    return ExplicitLayout(
        placements,
        boundaries,
        (),
        clearance=constraints.clearance,
        label_obstacles=constraints.label_obstacles.get(sheet.path, ()),
    )


def _place_blocks(
    sheet: Sheet,
    spacing: int,
    fixed: Mapping[OccurrencePath, Placement],
    symbols: Mapping[OccurrencePath, SymbolDefinition],
) -> dict[OccurrencePath, Placement]:
    placements = dict(fixed)
    right = 0
    for child in sheet.children:
        symbol = symbols[child.path]
        if child.path not in fixed:
            placements[child.path] = Placement(Point(right - symbol.body.minimum.x, 0))
        position = placements[child.path]
        right = max(right, position.bounds(symbol.body).maximum.x) + spacing
    return placements


def _passive_tree(
    sheet: Sheet,
    spacing: int,
    fixed: dict[OccurrencePath, Placement],
    symbols: Mapping[OccurrencePath, SymbolDefinition],
) -> dict[OccurrencePath, Placement]:
    nets = {endpoint: index for index, net in enumerate(sheet.nets) for endpoint in net.endpoints}
    nets.update((terminal, len(sheet.nets) + i) for i, terminal in enumerate(sheet.opens))
    adjacency: dict[int, list[tuple[int, TerminalRef]]] = defaultdict(list)
    for child in sheet.children:
        if not isinstance(child.definition, _PASSIVE) or len(child.terminals) != 2:
            raise LayoutFailure(
                "placement",
                child.path,
                "automatic placement requires a passive tree",
                exhausted=False,
            )
        a, b = child.terminals
        adjacency[nets[a]].append((nets[b], a))
        adjacency[nets[b]].append((nets[a], b))

    leaves = {node for node, edges in adjacency.items() if len(edges) == 1}
    if not leaves:
        raise LayoutFailure("placement", sheet.path, "no passive tree leaf", exhausted=False)
    start = next((nets[ref] for ref in sheet.boundary if nets[ref] in leaves), min(leaves))
    pending: list[tuple[int, OccurrencePath | None, int, int]] = [(start, None, 0, 0)]
    visited: set[int] = set()
    placements: dict[OccurrencePath, Placement] = {}
    next_row = 0
    while pending:
        node, parent, depth, row = pending.pop()
        if node in visited:
            raise LayoutFailure("placement", sheet.path, "cyclic passive topology", exhausted=False)
        visited.add(node)
        children = []
        for i, (other, terminal) in enumerate(
            sorted(
                ((other, term) for other, term in adjacency[node] if term.occurrence != parent),
                key=lambda item: item[1].occurrence,
            )
        ):
            if i:
                next_row += 1
            child_row = next_row if i else row
            symbol = symbols[terminal.occurrence]
            rotation = (
                Rotation.ZERO
                if symbol.anchors[0].path == terminal.interface
                else Rotation.CLOCKWISE_180
            )
            placements[terminal.occurrence] = fixed.get(
                terminal.occurrence,
                Placement(Point(depth * spacing, child_row * spacing), rotation),
            )
            children.append((other, terminal.occurrence, depth + 1, child_row))
        pending.extend(reversed(children))
    if len(placements) != len(sheet.children):
        raise LayoutFailure(
            "placement", sheet.path, "disconnected passive topology", exhausted=False
        )
    return placements


def _place_boundaries(
    sheet: Sheet,
    placements: Mapping[OccurrencePath, Placement],
    fixed: Mapping[BoundaryTerminal, BoundaryPlacement],
    symbols: Mapping[OccurrencePath, SymbolDefinition],
) -> dict[BoundaryTerminal, BoundaryPlacement]:
    anchors: dict[TerminalRef, tuple[Point, Direction]] = {}
    for child in sheet.children:
        symbol = symbols[child.path].place(placements[child.path])
        by_path = {anchor.path: anchor for anchor in symbol.anchors}
        for terminal in child.terminals:
            anchor = by_path[terminal.interface]
            anchors[terminal] = (anchor.position, anchor.outward)

    result = dict(fixed)
    used = {point for point, _ in anchors.values()} | {p.position for p in fixed.values()}
    top = min((p.y for p, _ in anchors.values()), default=0)
    bottom = max((p.y for p, _ in anchors.values()), default=0)
    for net in sheet.nets:
        ends = [anchors[ref] for ref in net.endpoints if isinstance(ref, TerminalRef)]
        for index, boundary in enumerate(
            ref for ref in net.endpoints if isinstance(ref, BoundaryTerminal)
        ):
            if boundary in fixed:
                continue
            if len(ends) == 1 and index == 0:
                p, direction = ends[0]
                delta = direction.value
                candidate = Point(p.x + 8 * delta.x, p.y + 8 * delta.y)
                reverse = Direction(Point(-delta.x, -delta.y))
            else:
                center = sum(point.x for point, _ in ends) // max(1, len(ends))
                candidate = Point(center + 4 * index, bottom + 12)
                reverse = Direction.UP
            if candidate in used or (reverse.step(candidate) in used):
                candidate = Point(candidate.x + 4, top - 12)
                reverse = Direction.DOWN
                while candidate in used or reverse.step(candidate) in used:
                    candidate = Point(candidate.x + 4, candidate.y)
            used.add(candidate)
            result[boundary] = BoundaryPlacement(candidate, reverse)
    return result
