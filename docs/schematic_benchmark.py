"""Release corpus for schematic layout.

From the workspace root, run with the reference fixtures on the import path:

    PYTHONPATH=circuit/tests/unit:spicelab/tests/schematic uv run --locked \
        python docs/schematic_benchmark.py
"""

from collections import defaultdict
from platform import python_version
from time import perf_counter

from reference_circuits import common_emitter, rc_lowpass, voltage_divider, wheatstone_bridge
from spicelab.schematic import (
    BoundaryPlacement,
    Direction,
    HierarchyMode,
    LayoutConstraints,
    LayoutFailure,
    Placement,
    Point,
    Rotation,
    RoutingConfig,
    SchematicValidationError,
    UnsupportedSymbolError,
    draw,
)
from test_projection import taps

from circuit import (
    BlockBuilder,
    CeramicCapacitorSpec,
    InductorSpec,
    NPNTransistorSpec,
    ResistorSpec,
)
from dimensional import kOhm, mH, uF


def main() -> None:
    resistor = ResistorSpec(10 * kOhm)
    capacitor = CeramicCapacitorSpec(1 * uF)
    divider = voltage_divider(resistor, resistor)

    with BlockBuilder() as builder:
        a = builder.instantiate("L", divider)
        b = builder.instantiate("R", divider)
        builder.net("left_to_right", a.ports.out, b.ports.vin)
        builder.net("right_to_left", b.ports.out, a.ports.vin)
        builder.net("reference", a.ports.gnd, b.ports.gnd)
        feedback = builder.build(ports=())

    with BlockBuilder() as builder:
        inductor = builder.instantiate("L", InductorSpec(mH))
        builder.no_connect(inductor.ports.b)
        unsupported = builder.build(ports=builder.expose(builder.net("n", inductor.ports.a)))

    bjt = common_emitter(
        NPNTransistorSpec("2N3904"), resistor, resistor, resistor, resistor, capacitor, capacitor
    )
    bjt_placements = {
        ("BJT", "BIAS"): Placement(Point(-32, -10)),
        ("BJT", "Q1"): Placement(Point(0, 0)),
        ("BJT", "RC"): Placement(Point(4, -27), Rotation.CLOCKWISE_90),
        ("BJT", "RE"): Placement(Point(4, 28), Rotation.CLOCKWISE_90),
        ("BJT", "CIN"): Placement(Point(-24, 12)),
        ("BJT", "COUT"): Placement(Point(26, -10)),
    }
    corpus = [
        ("divider", divider, LayoutConstraints()),
        *((f"taps{width}", taps(width), LayoutConstraints()) for width in (1, 3, 8, 32)),
        ("RC", rc_lowpass(resistor, capacitor), LayoutConstraints()),
        ("bridge", wheatstone_bridge(*(resistor,) * 4), LayoutConstraints()),
        (
            "BJT",
            bjt,
            LayoutConstraints(
                placements=bjt_placements,
                boundary_positions={
                    (("BJT",), ("vin",)): BoundaryPlacement(Point(-44, 12), Direction.RIGHT),
                    (("BJT",), ("out",)): BoundaryPlacement(Point(43, -10), Direction.LEFT),
                    (("BJT",), ("vcc",)): BoundaryPlacement(Point(-45, -31), Direction.RIGHT),
                    (("BJT",), ("gnd",)): BoundaryPlacement(Point(-45, 32), Direction.RIGHT),
                },
                routing=RoutingConfig(max_expansions=180_000),
            ),
        ),
        ("feedback", feedback, LayoutConstraints()),
        ("inductor", unsupported, LayoutConstraints()),
    ]
    print(f"Python {python_version()}")
    print("case | status | sheets | expansions | crossings | bends | length | area | ms")
    unexpected = 0
    for name, block, constraints in corpus:
        root = block.instantiate(name)
        start = perf_counter()
        try:
            result = draw(root, constraints=constraints, hierarchy=HierarchyMode.SHEETS)
        except (LayoutFailure, SchematicValidationError, UnsupportedSymbolError) as failure:
            print(f"{name} | {type(failure).__name__}: {failure}")
            unexpected += int(name != "inductor" or not isinstance(failure, UnsupportedSymbolError))
            continue
        unexpected += int(name == "inductor")
        elapsed = (perf_counter() - start) * 1000
        crossings = sum(len(d.geometry.crossings) for d in result.documents)
        expansions = sum(d.geometry.search_expansions for d in result.documents)
        bends = length = area = 0
        for document in result.documents:
            incident: dict[Point, list[bool]] = defaultdict(list)
            points = []
            for segment in document.geometry.wires:
                a, b = segment.start, segment.end
                points.extend((a, b))
                length += abs(a.x - b.x) + abs(a.y - b.y)
                incident[a].append(a.x == b.x)
                incident[b].append(a.x == b.x)
            for symbol in document.geometry.symbols:
                points.extend((symbol.body.minimum, symbol.body.maximum))
            bends += sum(len(axes) == 2 and axes[0] != axes[1] for axes in incident.values())
            if points:
                area += (max(p.x for p in points) - min(p.x for p in points)) * (
                    max(p.y for p in points) - min(p.y for p in points)
                )
        print(
            f"{name} | success | {len(result.documents)} | {expansions} | {crossings} | "
            f"{bends} | {length} | {area} | {elapsed:.1f}"
        )

    if unexpected:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
