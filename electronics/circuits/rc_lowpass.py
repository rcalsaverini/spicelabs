"""A reusable first-order RC low-pass circuit."""

from circuit import Block, BlockBuilder, CeramicCapacitorSpec, Port, ResistorSpec


def rc_lowpass(
    resistor: ResistorSpec, capacitor: CeramicCapacitorSpec
) -> Block[tuple[Port, Port, Port]]:
    """Expose the input, output, and return, in that order."""
    with BlockBuilder() as builder:
        r1 = builder.instantiate("R1", resistor)
        c1 = builder.instantiate("C1", capacitor)
        vin = builder.expose(builder.net("vin", r1.ports.a))
        out = builder.expose(builder.net("out", r1.ports.b, c1.ports.a))
        gnd = builder.expose(builder.net("gnd", c1.ports.b))
        return builder.build(ports=(vin, out, gnd))
