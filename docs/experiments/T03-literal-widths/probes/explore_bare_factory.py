"""T03 observation: the bare §14.9 generic signature without literal overloads.

This file is exploratory evidence only. Positive fixtures use the overloaded
r2r_ladder in t03_widths.py.
"""

from __future__ import annotations

from typing import Final, Literal, assert_type

from dimensional import Resistance, kOhm
from t03_widths import Block, DACPorts, Port, PortVector

FINAL_WIDTH: Final = 8
FINAL_LITERAL_WIDTH: Final[Literal[8]] = 8


def bare_r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    horizontal = tuple(f"R_{i}" for i in range(n_bits - 1))
    vertical = tuple(f"2R_{i}" for i in range(n_bits))
    occurrence_names = (*horizontal, *vertical, "TERM")
    bit_ports = tuple(Port(f"BIT_{i}") for i in range(n_bits))
    bits: PortVector[Port, N] = PortVector(width=n_bits, ports=bit_ports)
    dac_ports: DACPorts[N] = DACPorts(bits=bits, out=Port("LADDER_0"), gnd=Port("gnd"))
    return Block(ports=dac_ports, occurrence_names=occurrence_names)


def cases(
    width4: Literal[4],
    width8: Literal[8],
    dynamic: int,
) -> None:
    assert_type(bare_r2r_ladder(width4, 10 * kOhm), Block[DACPorts[Literal[4]]])
    assert_type(bare_r2r_ladder(width8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(bare_r2r_ladder(8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(bare_r2r_ladder(FINAL_WIDTH, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(bare_r2r_ladder(FINAL_LITERAL_WIDTH, 10 * kOhm), Block[DACPorts[Literal[8]]])
    local_final8: Final = 8
    assert_type(bare_r2r_ladder(local_final8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(bare_r2r_ladder(dynamic, 10 * kOhm), Block[DACPorts[int]])
