"""Voltage divider example using the scoped circuit DSL.

The intended circuit is vin -- R1 -- out -- R2 -- gnd.
Milestone 2B supports the local electrical connections and public bindings.
Block finalization is an upcoming capability.
"""

from typing import assert_type

from circuit import BlockBuilder, Net, Resistor, ResistorSpec
from dimensional import kOhm


def voltage_divider(
    spec: ResistorSpec,
) -> tuple[Resistor, Resistor, Net, Net, Net]:
    """Register two resistor occurrences and wire their three local nets."""

    with BlockBuilder() as b:
        r1 = b.instantiate("R1", spec)
        r2 = b.instantiate("R2", spec)

        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)

        b.expose(vin)
        b.expose(out)
        b.expose(gnd)

    return r1, r2, vin, out, gnd


def check_circuit(
    r1: Resistor,
    r2: Resistor,
    vin: Net,
    out: Net,
    gnd: Net,
) -> None:
    """Check the registered resistor occurrences and local net membership."""
    assert_type(r1, Resistor)
    assert_type(r2, Resistor)
    assert (r1.name, r2.name) == ("R1", "R2")
    assert all(isinstance(r.definition, ResistorSpec) for r in (r1, r2))
    assert r1.definition.resistance == 10 * kOhm
    assert r2.definition.resistance == 10 * kOhm
    assert r1.identity != r2.identity
    assert r1.ports.b.identity != r2.ports.a.identity
    assert (vin.name, out.name, gnd.name) == ("vin", "out", "gnd")
    assert vin.endpoints == (r1.ports.a,)
    assert out.endpoints == (r1.ports.b, r2.ports.a)
    assert gnd.endpoints == (r2.ports.b,)


def main() -> None:
    r10k = ResistorSpec(10 * kOhm)
    r1, r2, vin, out, gnd = voltage_divider(r10k)
    check_circuit(r1, r2, vin, out, gnd)
    for net in (vin, out, gnd):
        print(net.name, [port.address for port in net.endpoints])


if __name__ == "__main__":
    main()
