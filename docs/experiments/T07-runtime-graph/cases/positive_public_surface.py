"""Positive static API-surface fixtures for the T07 runtime model.

This file is only type-checked; it is not the runtime probe.  It exercises the
typed public surface promised by the experiment: exact occurrence inference,
composite interface preservation, PortVector literal widths, structural
Connectable/Definition protocols and generic builder inference.
"""

from typing import Literal, assert_type

from runtime_model import (
    AmplifierPorts,
    Block,
    BlockBuilder,
    BlockInstance,
    ComparatorPorts,
    Connectable,
    DACPorts,
    Definition,
    DividerPorts,
    IdealComparatorSpec,
    InvertingAmplifierSpec,
    Net,
    NonPolarizedPorts,
    PassThroughPorts,
    Port,
    PortVector,
    Reified,
    Resistor,
    ResistorSpec,
    SingletonPorts,
    Timer555Ports,
    Timer555Spec,
    feedback_loop,
    pass_through_resistor,
    r2r_ladder,
    voltage_divider,
)


def requires_connectable[P](value: Connectable[P]) -> P:
    return value.ports


def instantiate_resistor(definition: Definition[Resistor]) -> Resistor:
    return definition.instantiate("R")


def instantiate_divider(
    definition: Definition[BlockInstance[DividerPorts]],
) -> BlockInstance[DividerPorts]:
    return definition.instantiate("DIVIDER")


def primitive_and_composite_inference() -> None:
    spec = ResistorSpec(10.0)
    with BlockBuilder(label="inference") as b:
        r1 = b.instantiate("R1", spec)
        assert_type(r1, Resistor)
        assert_type(r1.definition, ResistorSpec)
        assert_type(r1.ports, NonPolarizedPorts)
        assert_type(r1.ports.a, Port)
        assert_type(r1.ports.b, Port)

        divider = voltage_divider(spec, spec)
        assert_type(divider, Block[DividerPorts])
        left = b.instantiate("LEFT", divider)
        assert_type(left, BlockInstance[DividerPorts])
        assert_type(left.definition, Block[DividerPorts])
        assert_type(left.ports, DividerPorts)
        assert_type(left.ports.vin, Port)
        assert_type(left.ports.out, Port)
        assert_type(left.ports.gnd, Port)

        vin = b.net("vin", r1.ports.a, left.ports.vin)
        assert_type(vin, Net)
        out = b.net("out", r1.ports.b, left.ports.out)
        assert_type(out, Net)
        gnd = b.net("gnd", left.ports.gnd)
        assert_type(gnd, Net)
        built = b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )
        assert_type(built, Block[DividerPorts])


def factory_signatures() -> None:
    spec = ResistorSpec(10.0)
    divider = voltage_divider(spec, spec)
    assert_type(divider, Block[DividerPorts])

    width4: Literal[4] = 4
    width8: Literal[8] = 8
    # Pyright/basedpyright widen an unconstrained generic call to int; an
    # explicit expected type preserves literal widths in all six checkers.
    dac4: Block[DACPorts[Literal[4]]] = r2r_ladder(width4, 10.0)
    dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10.0)
    assert_type(dac4, Block[DACPorts[Literal[4]]])
    assert_type(dac8, Block[DACPorts[Literal[8]]])
    dac4_occ = dac4.instantiate("DAC")
    assert_type(dac4_occ, BlockInstance[DACPorts[Literal[4]]])
    assert_type(dac4_occ.ports.bits.width, Literal[4])
    dac8_occ = dac8.instantiate("DAC")
    assert_type(dac8_occ.ports.bits, PortVector[Port, Literal[8]])
    assert_type(dac8_occ.ports.bits.width, Literal[8])
    assert_type(dac8_occ.ports.bits.ports, tuple[Port, ...])
    assert_type(dac8_occ.ports.out, Port)
    assert_type(dac8_occ.ports.gnd, Port)

    passthrough = pass_through_resistor()
    assert_type(passthrough, Block[PassThroughPorts])
    loop = feedback_loop()
    assert_type(loop, Block[AmplifierPorts])


def abstract_definitions() -> None:
    with BlockBuilder(label="abstract") as b:
        comparator = b.instantiate("COMP", IdealComparatorSpec())
        assert_type(comparator, Reified[IdealComparatorSpec, ComparatorPorts])
        assert_type(comparator.ports, ComparatorPorts)
        timer = b.instantiate("TIMER", Timer555Spec())
        assert_type(timer, Reified[Timer555Spec, Timer555Ports])
        assert_type(timer.ports, Timer555Ports)
        amplifier = b.instantiate("AMP", InvertingAmplifierSpec())
        assert_type(
            amplifier, Reified[InvertingAmplifierSpec, AmplifierPorts]
        )
        assert_type(amplifier.ports, AmplifierPorts)
        _ = (comparator, timer, amplifier)


def structural_protocols() -> None:
    spec = ResistorSpec(10.0)
    resistor = instantiate_resistor(spec)
    assert_type(resistor, Resistor)
    ports = requires_connectable(resistor)
    assert_type(ports, NonPolarizedPorts)

    divider = voltage_divider(spec, spec)
    divider_occ = instantiate_divider(divider)
    assert_type(divider_occ, BlockInstance[DividerPorts])
    divider_ports = requires_connectable(divider_occ)
    assert_type(divider_ports, DividerPorts)


def roles_are_runtime_enforced() -> None:
    """An endpoint and an export handle share the nominal Port surface."""
    with BlockBuilder(label="roles") as b:
        r1 = b.instantiate("R1", ResistorSpec(10.0))
        node = b.net("node", r1.ports.a)
        exported = b.expose(node)
        b.no_connect(r1.ports.b)
        assert_type(r1.ports.a, Port)
        assert_type(exported, Port)
        built = b.build(ports=SingletonPorts(only=exported))
        assert_type(built, Block[SingletonPorts])
