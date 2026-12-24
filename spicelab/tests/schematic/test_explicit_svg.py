from dataclasses import replace
from xml.etree import ElementTree

import pytest
from circuits.voltage_divider import voltage_divider
from spicelab.schematic import (
    BoundaryPlacement,
    Direction,
    ExplicitLayout,
    InvalidLayoutConstraintError,
    Placement,
    Point,
    SchematicValidationError,
    WireSegment,
    build_document,
    project,
    render_svg,
    save_svg,
)
from test_projection import taps

from circuit import ResistorSpec
from dimensional import kOhm


def wire(x: int, y: int, end_x: int, end_y: int) -> WireSegment:
    return WireSegment(Point(x, y), Point(end_x, end_y))


@pytest.fixture
def divider():
    graph = project(voltage_divider(ResistorSpec(10 * kOhm)).instantiate("<VD&>"))
    a, b = graph.root.children
    vin, out, gnd = graph.root.boundary
    layout = ExplicitLayout(
        {a.path: Placement(Point(6, 0)), b.path: Placement(Point(22, 0))},
        {
            vin: BoundaryPlacement(Point(-4, 0), Direction.RIGHT),
            out: BoundaryPlacement(Point(14, 9), Direction.UP),
            gnd: BoundaryPlacement(Point(33, 0), Direction.LEFT),
        },
        (wire(-4, 0, 2, 0), wire(10, 0, 18, 0), wire(14, 0, 14, 9), wire(26, 0, 33, 0)),
        frozenset({Point(14, 0)}),
    )
    return graph, layout


def test_divider_svg_and_normalized_branch(divider, tmp_path):
    graph, layout = divider
    document = build_document(graph, layout)
    assert len(document.geometry.wires) == 5
    svg = render_svg(document)
    assert svg == render_svg(build_document(graph, layout))
    target = tmp_path / "divider.svg"
    save_svg(document, target)
    assert target.read_text() == svg
    with pytest.raises(OSError):
        save_svg(document, tmp_path / "missing" / "divider.svg")
    xml = ElementTree.fromstring(svg)
    assert xml.attrib["viewBox"] == "-9 -9 47 24"
    assert "&lt;VD&amp;&gt;" in svg
    ns = {"svg": "http://www.w3.org/2000/svg"}
    assert {node.text for node in xml.findall(".//svg:text", ns)} == {
        "R1",
        "R2",
        "vin",
        "out",
        "gnd",
        "10000.0 Ω",
    }
    assert len(xml.findall(".//svg:circle", ns)) == 4
    with pytest.raises((TypeError, ValueError)):
        replace(document, geometry=replace(document.geometry, wires=()))


@pytest.mark.parametrize("mutation", ["junction", "missing", "extra", "body", "wrong-anchor"])
def test_geometry_mutations_rejected(divider, mutation):
    graph, layout = divider
    if mutation == "junction":
        layout = replace(layout, junctions=frozenset())
    elif mutation == "missing":
        layout = replace(layout, wires=layout.wires[1:])
    elif mutation == "extra":
        layout = replace(layout, wires=(*layout.wires, wire(0, 20, 3, 20)))
    elif mutation == "body":
        layout = replace(layout, wires=(*layout.wires, wire(6, -5, 6, 5)))
    else:
        layout = replace(layout, wires=(wire(-4, 0, 1, 0), *layout.wires[1:]))
    with pytest.raises(SchematicValidationError):
        build_document(graph, layout)


def test_explicit_tapped_chain_preserves_open_and_singleton(tmp_path):
    graph = project(taps(3).instantiate("TAPS"))
    layout = ExplicitLayout(
        {child.path: Placement(Point(16 * i, 0)) for i, child in enumerate(graph.root.children)},
        {
            terminal: BoundaryPlacement(Point(8 + 16 * i, 10), Direction.UP)
            for i, terminal in enumerate(graph.root.boundary)
        },
        (
            wire(4, 0, 12, 0),
            wire(8, 0, 8, 10),
            wire(20, 0, 28, 0),
            wire(24, 0, 24, 10),
            wire(36, 0, 44, 0),
            wire(40, 0, 40, 10),
            wire(52, 0, 56, 0),
        ),
        frozenset({Point(8, 0), Point(24, 0), Point(40, 0)}),
    )
    document = build_document(graph, layout)
    assert document.geometry.opens == (Point(-4, 0),)
    assert document.geometry.stubs == ((Point(56, 0), "stub"),)
    assert "stub" in render_svg(document)
    save_svg(document, tmp_path / "taps.svg")


def test_cross_projection_boundary_placement_is_rejected(divider):
    graph, layout = divider
    other = project(voltage_divider(ResistorSpec(10 * kOhm)).instantiate("<VD&>"))
    with pytest.raises(InvalidLayoutConstraintError, match="Boundary"):
        build_document(other, layout)
