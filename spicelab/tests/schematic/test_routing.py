from dataclasses import replace
from xml.etree import ElementTree

import pytest
from spicelab.domain.schematic.geometry import Bounds
from spicelab.schematic import (
    BoundaryPlacement,
    Direction,
    ExplicitLayout,
    LayoutFailure,
    Placement,
    Point,
    Rotation,
    RoutingConfig,
    SchematicValidationError,
    build_document,
    project,
    render_svg,
    route,
    save_svg,
)
from test_explicit_svg import divider as divider  # pytest fixture
from test_explicit_svg import wire
from test_projection import taps

from circuit import BlockBuilder, ResistorSpec
from dimensional import kOhm


def test_route_divider_and_report_budget_exhaustion(divider):
    graph, layout = divider
    fixed = replace(layout, wires=(), junctions=frozenset())
    document = route(graph, fixed)
    assert document.geometry.wires
    assert render_svg(document) == render_svg(route(graph, fixed))
    with pytest.raises(LayoutFailure) as error:
        route(graph, fixed, config=RoutingConfig(max_expansions=0))
    assert error.value.exhausted
    assert error.value.stage == "routing"
    assert error.value.path == graph.root.path


def test_route_perpendicular_tracks_in_tight_bounds(tmp_path):
    with BlockBuilder() as builder:
        # Two nets whose boundary pairs alternate around the routing region.
        h = builder.instantiate("H", ResistorSpec(10 * kOhm))
        v = builder.instantiate("V", ResistorSpec(10 * kOhm))
        builder.no_connect(h.ports.a)
        builder.no_connect(v.ports.a)
        root = builder.build(
            ports=(
                builder.expose(builder.net("h", h.ports.b)),
                builder.expose(builder.net("v", v.ports.b)),
            )
        )
    graph = project(root.instantiate("X"))
    a, b = graph.root.children
    h, v = graph.root.boundary
    fixed = ExplicitLayout(
        {
            a.path: Placement(Point(-4, 5)),
            b.path: Placement(Point(5, -4), rotation=Rotation.CLOCKWISE_90),
        },
        {
            h: BoundaryPlacement(Point(10, 5), Direction.LEFT),
            v: BoundaryPlacement(Point(5, 10), Direction.UP),
        },
        (),
    )
    config = RoutingConfig(bounds=Bounds(Point(-8, -8), Point(10, 10)))
    document = route(graph, fixed, config=config)
    assert document.geometry.crossings == frozenset({Point(5, 5)})
    assert not document.geometry.junctions
    xml = ElementTree.fromstring(render_svg(document))
    save_svg(document, tmp_path / "crossing.svg")
    svg_ns = {"svg": "http://www.w3.org/2000/svg"}
    assert len([line for line in xml.findall(".//svg:line", svg_ns) if line.get("x1") == "5"]) == 2
    with pytest.raises(LayoutFailure):
        route(
            graph,
            fixed,
            config=replace(
                config, bounds=Bounds(Point(0, 0), Point(10, 10)), allow_crossings=False
            ),
        )

    manual = replace(
        fixed,
        wires=(wire(0, 5, 10, 5), wire(5, 0, 5, 10)),
        crossings=frozenset({Point(5, 5)}),
    )
    assert build_document(graph, manual).geometry.crossings == manual.crossings
    with pytest.raises(SchematicValidationError, match="connectivity"):
        build_document(
            graph, replace(manual, crossings=frozenset(), junctions=frozenset({Point(5, 5)}))
        )
    with pytest.raises(SchematicValidationError, match="continuous"):
        build_document(graph, replace(manual, crossings=frozenset({Point(5, 4)})))


def test_route_multiple_taps_and_singleton():
    graph = project(taps(3).instantiate("TAPS"))
    sheet = graph.root
    document = route(
        graph,
        ExplicitLayout(
            {child.path: Placement(Point(i * 16, 0)) for i, child in enumerate(sheet.children)},
            {
                ref: BoundaryPlacement(Point(8 + i * 16, 10), Direction.UP)
                for i, ref in enumerate(sheet.boundary)
            },
            (),
        ),
    )
    assert len(document.geometry.junctions) == 3
    assert document.geometry.opens == (Point(-4, 0),)
    assert {name for _, name in document.geometry.stubs} == {"stub"}
