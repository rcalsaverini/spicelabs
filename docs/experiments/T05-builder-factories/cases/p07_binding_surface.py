from typing import assert_type

from dimensional import kOhm

from t05_dsl import (
    BlockBuilder,
    DividerPorts,
    Net,
    Port,
    ResistorSpec,
)


def bindings_and_handles(b: BlockBuilder) -> None:
    r1 = b.instantiate("R1", ResistorSpec(10 * kOhm))
    r2 = b.instantiate("R2", ResistorSpec(10 * kOhm))
    vin = b.net("vin", r1.ports.a)
    out = b.net("out", r1.ports.b, r2.ports.a)
    gnd = b.net("gnd", r2.ports.b)

    assert_type(vin, Net)
    assert_type(out, Net)
    assert_type(gnd, Net)
    assert_type(r1.ports.a, Port)
    assert_type(r1.ports.b, Port)

    exported = b.expose(out)
    assert_type(exported, Port)

    ports = DividerPorts(
        vin=b.expose(vin),
        out=b.expose(out),
        gnd=b.expose(gnd),
    )
    assert_type(ports, DividerPorts)
    assert_type(ports.out, Port)

    # Section 5.2 / 16.2 use one common nominal Port annotation. The type
    # system therefore accepts an export handle wherever a Port is expected:
    # this call type-checks although passing an export handle as a local net
    # endpoint is a runtime role violation owned by T07. No stronger static
    # separation is claimed by the v0.1 public surface.
    b.net("alias", exported)
