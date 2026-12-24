from dataclasses import replace

import pytest
from spicelab_schematic import project
from spicelab_schematic.adapters.catalog import resolve_symbol
from spicelab_schematic.domain.geometry import Direction, Placement, Point, Rotation
from spicelab_schematic.domain.graph import Occurrence, TerminalRef
from spicelab_schematic.domain.symbols import UnsupportedSymbolError

from circuit import (
    BlockBuilder,
    CeramicCapacitorSpec,
    DiodeSpec,
    InductorSpec,
    NPNTransistorSpec,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
)
from dimensional import kOhm, mH, uF


def occurrence(definition, *paths):
    scope = object()
    return Occurrence(
        ("ROOT", "U1"),
        tuple(TerminalRef(("ROOT", "U1"), (path,), scope) for path in paths),
        definition,
        False,
    )


@pytest.mark.parametrize(
    ("definition", "paths"),
    [
        (ResistorSpec(10 * kOhm), ("a", "b")),
        (CeramicCapacitorSpec(2 * uF), ("a", "b")),
        (PolarizedElectrolyticCapacitorSpec(2 * uF), ("positive", "negative")),
        (DiodeSpec(), ("anode", "cathode")),
        (NPNTransistorSpec(), ("base", "collector", "emitter")),
        (PNPTransistorSpec(), ("base", "collector", "emitter")),
    ],
)
def test_catalog_preserves_terminal_identity_under_rotations(definition, paths):
    part = occurrence(definition, *paths)
    symbol = resolve_symbol(part)
    for rotation in Rotation:
        transformed = symbol.place(Placement(Point(0, 0), rotation))
        assert tuple(anchor.path for anchor in transformed.anchors) == tuple((p,) for p in paths)
        assert transformed.place(Placement(Point(0, 0), Rotation(-rotation % 4))) == symbol
    with pytest.raises(ValueError, match="orientation"):
        symbol.place(Placement(Point(0, 0), reflected=True))


def test_transistor_orientation_and_labels():
    symbol = resolve_symbol(occurrence(NPNTransistorSpec("2N3904"), "base", "collector", "emitter"))
    transformed = symbol.place(Placement(Point(1, 2), Rotation.CLOCKWISE_90))
    assert [(anchor.path, anchor.position, anchor.outward) for anchor in transformed.anchors] == [
        (("base",), Point(1, -2), Direction.UP),
        (("collector",), Point(8, 5), Direction.RIGHT),
        (("emitter",), Point(-6, 5), Direction.LEFT),
    ]
    assert transformed.labels[1].text == "2N3904"


def test_value_label_invalid_anchor_sets_and_unsupported_definition():
    part = occurrence(ResistorSpec(10 * kOhm), "a", "b")
    symbol = resolve_symbol(part)
    assert symbol.labels[1].text == "10000.0 Ω"
    a, b = symbol.anchors
    for anchors in ((a,), (a, b, a), (a, replace(b, position=a.position))):
        with pytest.raises(ValueError, match="anchors"):
            replace(symbol, anchors=anchors).validate_for(part)
    with pytest.raises(UnsupportedSymbolError, match="U1.*InductorSpec"):
        resolve_symbol(occurrence(InductorSpec(1 * mH), "a", "b"))


def test_block_symbol_has_one_anchor_per_alias():
    with BlockBuilder() as builder:
        resistor = builder.instantiate("R", ResistorSpec(10 * kOhm))
        n = builder.net("n", resistor.ports.a)
        builder.no_connect(resistor.ports.b)
        child = builder.build(ports=(builder.expose(n), builder.expose(n)))
    with BlockBuilder() as builder:
        nested = builder.instantiate("child", child)
        builder.no_connect(nested.ports[0])
        n = builder.net("n", nested.ports[1])
        root = builder.build(ports=builder.expose(n))
    symbol = resolve_symbol(project(root.instantiate("X")).root.children[0])
    assert tuple(anchor.path for anchor in symbol.anchors) == ((0,), (1,))
    assert tuple(label.text for label in symbol.labels) == ("child", "0", "1")
