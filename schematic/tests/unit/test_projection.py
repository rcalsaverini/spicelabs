import sys
from itertools import pairwise

from circuits.voltage_divider import voltage_divider
from spicelab_schematic import project
from spicelab_schematic.domain.graph import BoundaryTerminal, Endpoint, TerminalRef

from circuit import Block, BlockBuilder, Port, PortVector, ResistorSpec
from dimensional import kOhm


def test_voltage_divider_projection():
    source = voltage_divider(ResistorSpec(10 * kOhm)).instantiate("VD")
    root = project(source).root
    assert root.path == ("VD",)
    assert tuple(ref.interface for ref in root.boundary) == (("vin",), ("out",), ("gnd",))
    assert {
        net.ref.name: tuple((ref.occurrence, ref.interface) for ref in net.endpoints)
        for net in root.nets
    } == {
        "vin": ((("VD", "R1"), ("a",)), (("VD",), ("vin",))),
        "out": ((("VD", "R1"), ("b",)), (("VD", "R2"), ("a",)), (("VD",), ("out",))),
        "gnd": ((("VD", "R2"), ("b",)), (("VD",), ("gnd",))),
    }
    assert len(source.nets[0].endpoints) == 1
    assert root.children[0].definition is source.children[0].definition
    assert not root.opens
    assert root.boundary != project(source).root.boundary


def taps[N: int](width: N) -> Block[PortVector[Port, N]]:
    with BlockBuilder() as builder:
        resistors = [
            builder.instantiate(f"R{i}", ResistorSpec(10 * kOhm)) for i in range(width + 1)
        ]
        builder.no_connect(resistors[0].ports.a)
        builder.net("stub", resistors[-1].ports.b)
        exports = tuple(
            builder.expose(builder.net(f"T{i}", left.ports.b, right.ports.a))
            for i, (left, right) in enumerate(pairwise(resistors))
        )
        return builder.build(ports=PortVector(width, exports))


def test_ordered_taps_and_explicit_open():
    for width in (1, 3, 12):
        root = project(taps(width).instantiate("TAPS")).root
        assert len(root.children) == width + 1
        assert tuple(ref.interface for ref in root.boundary) == tuple((i,) for i in range(width))
        assert len(root.nets[0].endpoints) == 1
        assert root.nets[0].ref.name == "stub"
        assert root.opens == (root.children[0].terminals[0],)


def test_aliases_preserve_local_nets_and_parent_opens():
    with BlockBuilder() as builder:
        resistor = builder.instantiate("R", ResistorSpec(10 * kOhm))
        net = builder.net("n", resistor.ports.a)
        builder.no_connect(resistor.ports.b)
        alias = builder.build(ports=(builder.expose(net), builder.expose(net)))
    with BlockBuilder() as builder:
        left = builder.instantiate("L", alias)
        right = builder.instantiate("R", alias)
        builder.no_connect(right.ports[1])
        midpoint = builder.net("mid", left.ports[1], right.ports[0])
        outer = builder.net("in", left.ports[0])
        block = builder.build(ports=(builder.expose(outer), builder.expose(midpoint)))

    graph = project(block.instantiate("X"))
    root, left_sheet, right_sheet = graph.sheets
    assert left_sheet.nets[0].ref != right_sheet.nets[0].ref
    assert root.opens == (root.children[1].terminals[1],)
    assert {endpoint for endpoint in root.nets[0].endpoints}.isdisjoint(root.nets[1].endpoints)

    # Traverse only projected local memberships and explicit hierarchy links.
    adjacency: dict[Endpoint, set[Endpoint]] = {}
    for sheet in graph.sheets:
        for local_net in sheet.nets:
            for endpoint in local_net.endpoints:
                adjacency.setdefault(endpoint, set()).update(local_net.endpoints)
        for endpoint in sheet.opens:
            adjacency.setdefault(endpoint, set())
    for link in graph.links:
        adjacency[link.parent].add(link.child)
        adjacency[link.child].add(link.parent)

    def key(endpoint: Endpoint):
        return type(endpoint), endpoint.occurrence[1:], endpoint.interface

    groups = set()
    while adjacency:
        queue = [next(iter(adjacency))]
        group = set()
        while queue:
            endpoint = queue.pop()
            if endpoint in adjacency:
                group.add(key(endpoint))
                queue.extend(adjacency.pop(endpoint))
        groups.add(frozenset(group))

    assert groups == {
        frozenset(
            [
                (BoundaryTerminal, (), (0,)),
                (BoundaryTerminal, (), (1,)),
                (TerminalRef, ("L", "R"), ("a",)),
                (TerminalRef, ("R", "R"), ("a",)),
            ]
            + [(BoundaryTerminal, (child,), (i,)) for child in ("L", "R") for i in (0, 1)]
            + [(TerminalRef, (child,), (i,)) for child in ("L", "R") for i in (0, 1)]
        ),
        frozenset({(TerminalRef, ("L", "R"), ("b",))}),
        frozenset({(TerminalRef, ("R", "R"), ("b",))}),
    }


def test_deep_hierarchy_has_a_sheet_for_every_block():
    with BlockBuilder() as builder:
        resistor = builder.instantiate("R", ResistorSpec(10 * kOhm))
        builder.no_connect(resistor.ports.b)
        block = builder.build(ports=builder.expose(builder.net("n", resistor.ports.a)))
    for _ in range(130):
        with BlockBuilder() as builder:
            inner = builder.instantiate("child", block)
            block = builder.build(ports=builder.expose(builder.net("n", inner.ports)))
    instance = block.instantiate("root")
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(100)
        graph = project(instance)
    finally:
        sys.setrecursionlimit(previous)
    assert len(graph.sheets) == 131
    assert len(graph.links) == 130
