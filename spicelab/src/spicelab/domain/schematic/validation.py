"""Recover connectivity from wire geometry and compare it with local nets."""

from collections import defaultdict
from dataclasses import replace
from itertools import combinations, pairwise

from .document import (
    _VALIDATED,
    SchematicDocument,
    SchematicValidationError,
    SheetGeometry,
)
from .geometry import Bounds, Point, WireSegment, intersection
from .graph import Endpoint, Sheet


def terminal_positions(
    sheet: Sheet, geometry: SheetGeometry
) -> dict[Point, tuple[Endpoint, Point]]:
    anchors: list[tuple[Point, tuple[Endpoint, Point]]] = []
    for child, symbol in zip(sheet.children, geometry.symbols, strict=True):
        symbol.validate_for(child)
        terminals = {terminal.interface: terminal for terminal in child.terminals}
        anchors.extend(
            (a.position, (terminals[a.path], a.outward.step(a.position))) for a in symbol.anchors
        )
    anchors.extend(
        (p.position, (terminal, p.outward.step(p.position))) for terminal, p in geometry.boundary
    )
    if len(dict(anchors)) != len(anchors):
        raise SchematicValidationError("Coincident terminal anchors")
    return dict(anchors)


def _tracks(wires: tuple[WireSegment, ...], anchors: set[Point]) -> dict[Point, set[Point]]:
    cuts = [{segment.start, segment.end} for segment in wires]
    bounds = tuple(segment.bounds for segment in wires)
    for index, area in enumerate(bounds):
        cuts[index].update(point for point in anchors if area.contains(point))
    for i, j in combinations(range(len(wires)), 2):
        contact = intersection(bounds[i], bounds[j])
        if contact is None:
            continue
        if contact.minimum != contact.maximum:
            raise SchematicValidationError("Overlapping wire segments")
        cuts[i].add(contact.minimum)
        cuts[j].add(contact.minimum)
    tracks: dict[Point, set[Point]] = defaultdict(set)
    for points in cuts:
        for a, b in pairwise(sorted(points)):
            tracks[a].add(b)
            tracks[b].add(a)
    return tracks


def _escapes(point: Point, neighbor: Point, outward: Point) -> bool:
    if outward.x == point.x:
        return neighbor.x == point.x and (neighbor.y - point.y) * (outward.y - point.y) > 0
    return neighbor.y == point.y and (neighbor.x - point.x) * (outward.x - point.x) > 0


def validate_document(sheet: Sheet, geometry: SheetGeometry) -> SchematicDocument:
    """Validate manual geometry and normalize its connected wire segments."""
    if (
        sheet.path != geometry.path
        or len(sheet.children) != len(geometry.symbols)
        or tuple(terminal for terminal, _ in geometry.boundary) != sheet.boundary
    ):
        raise SchematicValidationError("Geometry does not represent the requested sheet")
    anchors = terminal_positions(sheet, geometry)
    if type(geometry.clearance) is not int or geometry.clearance < 0:
        raise SchematicValidationError("Clearance must be a nonnegative integer")
    bodies = [symbol.body for symbol in geometry.symbols]
    clearance = geometry.clearance
    for a, b in combinations(bodies, 2):
        expanded = Bounds(
            Point(a.minimum.x - clearance, a.minimum.y - clearance),
            Point(a.maximum.x + clearance, a.maximum.y + clearance),
        )
        if intersection(expanded, b) is not None:
            raise SchematicValidationError("Overlapping symbol bodies or clearance")
    for wire in geometry.wires:
        if any(intersection(wire.bounds, body) is not None for body in bodies):
            raise SchematicValidationError("Wire enters a symbol body")

    tracks = _tracks(geometry.wires, set(anchors))
    for point in geometry.crossings:
        if point in anchors or len(tracks.get(point, ())) != 4:
            raise SchematicValidationError("Crossing requires two continuous perpendicular tracks")
    branches = {point for point, neighbors in tracks.items() if len(neighbors) >= 3}
    if branches - geometry.crossings != geometry.junctions:
        raise SchematicValidationError("Missing or spurious junction")

    opens = set(sheet.opens)
    open_points = []
    for point, (terminal, outward) in anchors.items():
        neighbors = tracks.get(point, set())
        if terminal in opens:
            if neighbors:
                raise SchematicValidationError("Wire attached to an open terminal")
            open_points.append(point)
        elif len(neighbors) != 1 or not _escapes(point, next(iter(neighbors)), outward):
            raise SchematicValidationError(f"Invalid wire attachment at {terminal!r}")

    expected = {frozenset(net.endpoints): net.ref.name for net in sheet.nets}

    def node(point: Point, neighbor: Point) -> tuple[Point, bool | None]:
        vertical = point.x == neighbor.x
        return point, vertical if point in geometry.crossings else None

    neighbors_by_node: dict[tuple[Point, bool | None], set[tuple[Point, bool | None]]] = (
        defaultdict(set)
    )
    for point, neighbors in tracks.items():
        for neighbor in neighbors:
            neighbors_by_node[node(point, neighbor)].add(node(neighbor, point))

    seen: set[tuple[Point, bool | None]] = set()
    stubs: list[tuple[Point, str]] = []
    for start in neighbors_by_node:
        if start in seen:
            continue
        pending = [start]
        endpoints: set[Endpoint] = set()
        loose: list[Point] = []
        while pending:
            track = pending.pop()
            if track in seen:
                continue
            seen.add(track)
            pending.extend(neighbors_by_node[track] - seen)
            position, _ = track
            if position in anchors:
                endpoints.add(anchors[position][0])
            elif len(tracks[position]) == 1:
                loose.append(position)
        name = expected.pop(frozenset(endpoints), None)
        if name is None:
            raise SchematicValidationError("Wire connectivity differs from local nets")
        if len(endpoints) == 1 and len(loose) == 1:
            stubs.append((loose[0], name))
        elif loose or len(endpoints) == 1:
            raise SchematicValidationError("Unexpected dangling wire or missing singleton stub")
    if expected:
        raise SchematicValidationError("Missing local net geometry")
    wires = tuple(
        WireSegment(start, end)
        for start, neighbors in sorted(tracks.items())
        for end in sorted(neighbors)
        if start < end
    )
    return SchematicDocument(
        replace(geometry, wires=wires, opens=tuple(open_points), stubs=tuple(sorted(stubs))),
        _VALIDATED,
    )
