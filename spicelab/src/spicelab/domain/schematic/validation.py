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
from .graph import Endpoint, NetRef, Sheet, TerminalRef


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
    validate_placement(sheet, geometry)
    leads = lead_regions(geometry)
    for wire in geometry.wires:
        if any(intersection(wire.bounds, area) is not None for area in geometry.label_obstacles):
            raise SchematicValidationError("Wire intersects a reserved label region")
        for child, symbol in zip(sheet.children, geometry.symbols, strict=True):
            if intersection(wire.bounds, symbol.body) is not None:
                raise SchematicValidationError(f"Wire enters symbol body {child.path!r}")
            if intersection(wire.bounds, symbol.body.inflated(geometry.clearance)) is None:
                continue
            allowed = any(
                endpoint in anchors
                and isinstance(anchors[endpoint][0], TerminalRef)
                and anchors[endpoint][0].occurrence == child.path
                and _escapes(endpoint, neighbor, anchors[endpoint][1])
                for endpoint, neighbor in ((wire.start, wire.end), (wire.end, wire.start))
            )
            if not allowed:
                raise SchematicValidationError(f"Wire enters symbol clearance at {child.path!r}")
        for anchor, lead in leads:
            contact = intersection(wire.bounds, lead)
            if contact is not None and contact != Bounds(anchor, anchor):
                raise SchematicValidationError("Wire intersects a symbol lead")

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

    expected = {frozenset(net.endpoints): net.ref for net in sheet.nets}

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
    net_by_node: dict[tuple[Point, bool | None], NetRef] = {}
    for start in neighbors_by_node:
        if start in seen:
            continue
        pending = [start]
        endpoints: set[Endpoint] = set()
        loose: list[Point] = []
        component: list[tuple[Point, bool | None]] = []
        while pending:
            track = pending.pop()
            if track in seen:
                continue
            seen.add(track)
            component.append(track)
            pending.extend(neighbors_by_node[track] - seen)
            position, _ = track
            if position in anchors:
                endpoints.add(anchors[position][0])
            elif len(tracks[position]) == 1:
                loose.append(position)
        net = expected.pop(frozenset(endpoints), None)
        if net is None:
            raise SchematicValidationError("Wire connectivity differs from local nets")
        net_by_node.update((track, net) for track in component)
        if len(endpoints) == 1 and len(loose) == 1:
            stubs.append((loose[0], net.name))
        elif loose or len(endpoints) == 1:
            raise SchematicValidationError("Unexpected dangling wire or missing singleton stub")
    if expected:
        raise SchematicValidationError("Missing local net geometry")
    if geometry.wire_nets is not None and (
        len(geometry.wire_nets) != len(geometry.wires)
        or any(
            net != net_by_node[node(wire.start, wire.end)]
            for wire, net in zip(geometry.wires, geometry.wire_nets)
        )
    ):
        raise SchematicValidationError("Wire net provenance differs from local nets")
    wires = tuple(
        WireSegment(start, end)
        for start, neighbors in sorted(tracks.items())
        for end in sorted(neighbors)
        if start < end
    )
    return SchematicDocument(
        replace(
            geometry,
            wires=wires,
            opens=tuple(open_points),
            stubs=tuple(sorted(stubs)),
            wire_nets=tuple(net_by_node[node(wire.start, wire.end)] for wire in wires),
        ),
        _VALIDATED,
    )


def validate_placement(sheet: Sheet, geometry: SheetGeometry) -> None:
    if type(geometry.clearance) is not int or geometry.clearance < 0:
        raise SchematicValidationError("Clearance must be a nonnegative integer")
    for (a, left), (b, right) in combinations(zip(sheet.children, geometry.symbols), 2):
        if intersection(left.body.inflated(geometry.clearance), right.body) is not None:
            raise SchematicValidationError(
                f"Overlapping symbol bodies or clearance: {a.path!r}, {b.path!r}"
            )


def lead_regions(geometry: SheetGeometry) -> tuple[tuple[Point, Bounds], ...]:
    regions = []
    for symbol in geometry.symbols:
        for anchor in symbol.anchors:
            p = anchor.position
            minimum, maximum = symbol.body.minimum, symbol.body.maximum
            edge = Point(
                min(max(p.x, minimum.x), maximum.x),
                min(max(p.y, minimum.y), maximum.y),
            )
            if p != edge:
                regions.append(
                    (
                        p,
                        Bounds(
                            Point(min(p.x, edge.x), min(p.y, edge.y)),
                            Point(max(p.x, edge.x), max(p.y, edge.y)),
                        ),
                    )
                )
    return tuple(regions)
