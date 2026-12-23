"""Compare the literal section 14.9 body with explicit-width annotations.

Excluded from cases/*.py; records which checkers need a sound annotation for
``PortVector(width=n_bits, ...)`` inside the generic factory.
"""

from typing import Literal

from dimensional import Resistance, kOhm

from t05_dsl import Block, BlockBuilder, DACPorts, Net, Port, PortVector, ResistorSpec, r2r_ladder


def r2r_ladder_exact_spec_body[N: int](
    n_bits: N, resistance: Resistance
) -> Block[DACPorts[N]]:
    if type(n_bits) is not int or n_bits < 1:
        raise ValueError("At least one bit is required")
    r = ResistorSpec(resistance)
    r2 = ResistorSpec(2 * resistance)

    with BlockBuilder() as b:
        horizontal = [b.instantiate(f"R_{i}", r) for i in range(n_bits - 1)]
        vertical = [b.instantiate(f"2R_{i}", r2) for i in range(n_bits)]
        termination = b.instantiate("TERM", r2)

        ladder_nets: list[Net] = []
        for i in range(n_bits):
            endpoints: list[Port] = [vertical[i].ports.a]

            if i > 0:
                endpoints.append(horizontal[i - 1].ports.b)
            if i < n_bits - 1:
                endpoints.append(horizontal[i].ports.a)
            if i == n_bits - 1:
                endpoints.append(termination.ports.a)

            ladder_nets.append(b.net(f"LADDER_{i}", *endpoints))

        bit_nets = [b.net(f"BIT_{i}", branch.ports.b) for i, branch in enumerate(vertical)]
        gnd = b.net("gnd", termination.ports.b)

        bits = PortVector(
            width=n_bits,
            ports=tuple(b.expose(net) for net in bit_nets),
        )
        ports: DACPorts[N] = DACPorts(
            bits=bits,
            out=b.expose(ladder_nets[0]),
            gnd=b.expose(gnd),
        )
        return b.build(ports=ports)


def reference_call() -> None:
    width8: Literal[8] = 8
    dac8: Block[DACPorts[Literal[8]]] = r2r_ladder_exact_spec_body(width8, 10 * kOhm)
    _ = dac8
    expected: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10 * kOhm)
    _ = expected
