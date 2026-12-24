"""Bounded orthogonal grid routing for positioned schematic sheets."""

from collections import defaultdict
from dataclasses import dataclass, replace
from heapq import heappop, heappush
from itertools import count, pairwise

from .document import SheetGeometry
from .geometry import Bounds, Direction, Point, WireSegment
from .graph import Endpoint, NetRef, Sheet
from .validation import lead_regions, terminal_positions, validate_placement


class LayoutFailure(ValueError):
    """A layout stage could not satisfy its constraints within its search budget."""

    def __init__(self, stage: str, path: tuple[str, ...], detail: str, *, exhausted: bool):
        self.stage = stage
        self.path = path
        self.exhausted = exhausted
        super().__init__(f"{stage} at {path!r}: {detail}")


@dataclass(frozen=True, slots=True)
class RoutingConfig:
    bounds: Bounds | None = None
    margin: int = 12
    max_expansions: int = 60_000
    allow_crossings: bool = True
    bend_cost: int = 3
    crossing_cost: int = 8

    def __post_init__(self) -> None:
        if any(
            type(value) is not int or value < 0
            for value in (self.margin, self.max_expansions, self.bend_cost, self.crossing_cost)
        ):
            raise ValueError("Routing limits and costs must be nonnegative integers")


@dataclass(slots=True)
class _SearchBudget:
    remaining: int


type _Track = dict[Point, set[Point]]
type _State = tuple[Point, Direction | None]


def _axis(a: Point, b: Point) -> bool:
    return a.x == b.x


def _path(
    start: Point,
    goals: set[Point],
    bounds: Bounds,
    blocked: set[Point],
    obstacles: tuple[Bounds, ...],
    reserved: _Track,
    config: RoutingConfig,
    budget: _SearchBudget,
) -> list[Point] | None:
    serial = count()
    source: _State = (start, None)
    queue: list[tuple[int, int, _State]] = [(0, next(serial), source)]
    costs: dict[_State, int] = {source: 0}
    previous: dict[_State, _State] = {}
    while queue and budget.remaining:
        cost, _, state = heappop(queue)
        if costs[state] != cost:
            continue
        budget.remaining -= 1
        point, incoming = state
        if point in goals:
            path = [point]
            while state in previous:
                state = previous[state]
                path.append(state[0])
            return path[::-1]
        for direction in Direction:
            neighbor = direction.step(point)
            if point in reserved and direction is not incoming:
                continue
            if (
                not bounds.contains(neighbor)
                or neighbor in blocked
                or any(area.contains(neighbor) for area in obstacles)
            ):
                continue
            tracks = reserved.get(neighbor)
            if tracks and (
                not config.allow_crossings
                or len(tracks) != 2
                or any(_axis(neighbor, end) == _axis(point, neighbor) for end in tracks)
            ):
                continue
            target = (neighbor, direction)
            total = cost + 1
            if incoming is not None and incoming is not direction:
                total += config.bend_cost
            if tracks:
                total += config.crossing_cost
            if target not in costs or total < costs[target]:
                costs[target] = total
                previous[target] = state
                heappush(queue, (total, next(serial), target))
    return None


def _segments(path: list[Point]) -> list[WireSegment]:
    if len(path) < 2:
        return []
    start = path[0]
    vertical = _axis(start, path[1])
    wires = []
    for left, right in pairwise(path):
        next_vertical = _axis(left, right)
        if next_vertical != vertical:
            wires.append(WireSegment(start, left))
            start, vertical = left, next_vertical
    wires.append(WireSegment(start, path[-1]))
    return wires


def route_sheet(sheet: Sheet, geometry: SheetGeometry, config: RoutingConfig) -> SheetGeometry:
    """Route the local nets of a fixed sheet, producing unvalidated geometry."""
    validate_placement(sheet, geometry)
    positions = terminal_positions(sheet, geometry)
    if not positions:
        return geometry
    endpoints = {ref: point for point, (ref, _) in positions.items()}
    c = geometry.clearance
    obstacles = (
        tuple(symbol.body.inflated(c) for symbol in geometry.symbols)
        + tuple(lead for _, lead in lead_regions(geometry))
        + geometry.label_obstacles
    )
    xs, ys = [p.x for p in positions], [p.y for p in positions]
    for area in obstacles:
        xs.extend((area.minimum.x, area.maximum.x))
        ys.extend((area.minimum.y, area.maximum.y))
    m = config.margin
    bounds = config.bounds or Bounds(
        Point(min(xs) - m, min(ys) - m), Point(max(xs) + m, max(ys) + m)
    )
    if any(not bounds.contains(point) for point in positions) or any(
        not bounds.contains(symbol.body.minimum) or not bounds.contains(symbol.body.maximum)
        for symbol in geometry.symbols
    ):
        raise LayoutFailure(
            "routing", sheet.path, "a symbol or anchor lies outside bounds", exhausted=False
        )
    budget = _SearchBudget(config.max_expansions)
    nets = [(net.ref, tuple(endpoints[ref] for ref in net.endpoints)) for net in sheet.nets]
    orders = (nets, sorted(nets, key=lambda item: (-len(item[1]), item[1])), nets[::-1])
    for ordered in orders:
        routed = _route_order(ordered, positions, bounds, obstacles, config, budget)
        if routed is not None:
            wires, junctions, crossings = routed
            return replace(
                geometry,
                wires=tuple(wire for wire, _ in wires),
                junctions=junctions,
                crossings=crossings,
                wire_nets=tuple(net for _, net in wires),
                search_expansions=config.max_expansions - budget.remaining,
            )
        if not budget.remaining:
            break
    raise LayoutFailure(
        "routing",
        sheet.path,
        f"no complete route after {config.max_expansions - budget.remaining} "
        "search expansions under the configured bounds and routing orders",
        exhausted=True,
    )


def _route_order(
    nets: list[tuple[NetRef, tuple[Point, ...]]],
    positions: dict[Point, tuple[Endpoint, Point]],
    bounds: Bounds,
    obstacles: tuple[Bounds, ...],
    config: RoutingConfig,
    budget: _SearchBudget,
) -> tuple[list[tuple[WireSegment, NetRef]], frozenset[Point], frozenset[Point]] | None:
    reserved: _Track = {}
    wires: list[tuple[WireSegment, NetRef]] = []
    junctions: set[Point] = set()
    crossings: set[Point] = set()
    for net, terminals in nets:
        if len(terminals) == 2:
            a, b = terminals
            if positions[a][1] == b and positions[b][1] == a:
                wires.append((WireSegment(a, b), net))
                reserved[a], reserved[b] = {b}, {a}
                continue
        tree: _Track = defaultdict(set)
        for anchor in terminals:
            outward = positions[anchor][1]
            if (
                not bounds.contains(outward)
                or outward in positions
                or outward in reserved
                or any(area.contains(outward) for area in obstacles)
            ):
                return None
            if tree:
                goals = set(tree).difference(positions, reserved)
                if not goals:
                    return None
                path = _path(
                    outward, goals, bounds, set(positions), obstacles, reserved, config, budget
                )
                if path is None:
                    return None
                crossings.update(set(path).intersection(reserved))
            else:
                path = [outward]
            path.insert(0, anchor)
            for a, b in pairwise(path):
                tree[a].add(b)
                tree[b].add(a)
            wires.extend((wire, net) for wire in _segments(path))
        for point, neighbors in tree.items():
            if len(neighbors) >= 3:
                junctions.add(point)
            if point in reserved:
                reserved[point].update(neighbors)
            else:
                reserved[point] = neighbors
    return wires, frozenset(junctions), frozenset(crossings)
