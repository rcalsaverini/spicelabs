"""A reusable voltage divider declaration using the circuit DSL."""

from dataclasses import dataclass
from typing import assert_type

from circuit import Block, BlockBuilder, BlockInstance, NonPolarizedPorts, Port, ResistorSpec
from dimensional import kOhm


@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port


def voltage_divider(spec: ResistorSpec) -> Block[DividerPorts]:
    """Build a reusable voltage divider from two equal resistors."""
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", spec)
        r2 = b.instantiate("R2", spec)

        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)

        return b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def check_circuit(instance: BlockInstance[DividerPorts]) -> None:
    """Check the materialized resistor occurrences and local connectivity."""
    assert_type(instance, BlockInstance[DividerPorts])
    assert len(instance.children) == 2
    children = {child.name: child for child in instance.children}
    assert children.keys() == {"R1", "R2"}

    r1, r2 = children["R1"], children["R2"]
    for resistor in (r1, r2):
        assert isinstance(resistor.definition, ResistorSpec)
        assert resistor.definition.resistance == 10 * kOhm

    assert isinstance(r1.ports, NonPolarizedPorts)
    assert isinstance(r2.ports, NonPolarizedPorts)
    assert r1.identity != r2.identity
    assert r1.ports.b.identity != r2.ports.a.identity

    nets = {net.name: net for net in instance.nets}
    assert nets.keys() == {"vin", "out", "gnd"}
    assert nets["vin"].endpoints == (r1.ports.a,)
    assert nets["out"].endpoints == (r1.ports.b, r2.ports.a)
    assert nets["gnd"].endpoints == (r2.ports.b,)
    assert dict(instance.port_bindings) == {
        ("vin",): "vin",
        ("out",): "out",
        ("gnd",): "gnd",
    }
    assert not instance.opens


def main() -> None:
    divider = voltage_divider(ResistorSpec(10 * kOhm))
    assert_type(divider, Block[DividerPorts])

    first = divider.instantiate("VD")
    second = divider.instantiate("VD")
    check_circuit(first)
    check_circuit(second)
    assert first.identity != second.identity
    assert first.ports.out.identity != second.ports.out.identity

    for net in first.nets:
        print(net.name, [port.address for port in net.endpoints])


if __name__ == "__main__":
    main()
