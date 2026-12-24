import pytest
from circuits.voltage_divider import voltage_divider
from spicelab.schematic import (
    InvalidLayoutConstraintError,
    LayoutConstraints,
    LayoutFailure,
    Placement,
    Point,
    Rotation,
    draw,
    place,
    project,
)
from test_projection import taps

from circuit import BlockBuilder, CeramicCapacitorSpec, ResistorSpec
from dimensional import kOhm, uF


def test_draw_passive_chain_is_deterministic_and_saveable(tmp_path):
    root = voltage_divider(ResistorSpec(10 * kOhm)).instantiate("D")
    result = draw(root)
    assert result.svg == draw(root).svg
    assert len(result.document.geometry.junctions) == 1
    result.save(tmp_path / "divider.svg")
    assert (tmp_path / "divider.svg").read_text() == result.svg


@pytest.mark.parametrize("width", [1, 3, 8, 32])
def test_draw_tapped_chain(width):
    result = draw(taps(width).instantiate("T"))
    assert len(result.document.geometry.symbols) == width + 1
    assert len(result.document.geometry.boundary) == width
    assert not result.document.geometry.crossings


def test_rc_and_simple_branch_draw():
    with BlockBuilder() as builder:
        r1 = builder.instantiate("R1", ResistorSpec(1 * kOhm))
        capacitor = builder.instantiate("C1", CeramicCapacitorSpec(1 * uF))
        vin = builder.net("in", r1.ports.a)
        vout = builder.net("out", r1.ports.b, capacitor.ports.a)
        gnd = builder.net("gnd", capacitor.ports.b)
        lowpass = builder.build(
            ports=(builder.expose(vin), builder.expose(vout), builder.expose(gnd))
        )
    assert len(draw(lowpass.instantiate("RC")).document.geometry.symbols) == 2

    with BlockBuilder() as builder:
        a, b, c = [builder.instantiate(name, ResistorSpec(1 * kOhm)) for name in ("R1", "R2", "R3")]
        input_net = builder.net("in", a.ports.a)
        common = builder.net("common", a.ports.b, b.ports.a, c.ports.a)
        branch1 = builder.net("one", b.ports.b)
        branch2 = builder.net("two", c.ports.b)
        tree = builder.build(
            ports=tuple(builder.expose(net) for net in (input_net, common, branch1, branch2))
        )
    result = draw(tree.instantiate("B"))
    assert len(result.document.geometry.symbols) == 3


def test_fixed_placements_and_unsupported_parallel_topology():
    root = voltage_divider(ResistorSpec(1 * kOhm)).instantiate("D")
    placement = Placement(Point(0, 0), Rotation.CLOCKWISE_180)
    constraints = LayoutConstraints(placements={("D", "R1"): placement})
    assert place(project(root).root, constraints).placements[("D", "R1")] == placement
    result = draw(root, constraints=constraints)
    assert result.document.geometry.symbols[0].anchors[0].position == Point(4, 0)
    with pytest.raises(InvalidLayoutConstraintError, match="unknown occurrence"):
        draw(root, constraints=LayoutConstraints(placements={("D", "R3"): Point(0, 0)}))

    with BlockBuilder() as builder:
        a, b = [builder.instantiate(name, ResistorSpec(1 * kOhm)) for name in ("R1", "R2")]
        vin = builder.net("in", a.ports.a, b.ports.a)
        out = builder.net("out", a.ports.b, b.ports.b)
        parallel = builder.build(ports=(builder.expose(vin), builder.expose(out)))
    with pytest.raises(LayoutFailure) as error:
        draw(parallel.instantiate("P"))
    assert error.value.stage == "placement"
    assert not error.value.exhausted
