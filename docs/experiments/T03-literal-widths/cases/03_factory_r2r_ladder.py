"""Positive T03 contract: r2r_ladder literal-width returns and dynamic widths."""

from typing import Final, Literal, assert_type

from dimensional import kOhm
from t03_widths import (
    Block,
    DACPorts,
    Port,
    PortVector,
    accepts_any_dac,
    r2r_ladder,
)

FINAL_WIDTH: Final = 8
FINAL_LITERAL_WIDTH: Final[Literal[8]] = 8


def rebind[N: int](block: Block[DACPorts[N]]) -> Block[DACPorts[N]]:
    return block


def positive(
    width1: Literal[1],
    width4: Literal[4],
    width8: Literal[8],
    dynamic: int,
) -> None:
    block1 = r2r_ladder(width1, 10 * kOhm)
    assert_type(block1, Block[DACPorts[Literal[1]]])

    block4 = r2r_ladder(width4, 10 * kOhm)
    assert_type(block4, Block[DACPorts[Literal[4]]])

    block8 = r2r_ladder(width8, 10 * kOhm)
    assert_type(block8, Block[DACPorts[Literal[8]]])
    assert_type(block8.ports, DACPorts[Literal[8]])
    assert_type(block8.ports.bits, PortVector[Port, Literal[8]])
    assert_type(block8.ports.bits.width, Literal[8])
    assert_type(block8.ports.bits.ports, tuple[Port, ...])
    assert_type(block8.ports.out, Port)
    assert_type(block8.ports.gnd, Port)
    assert_type(block8.occurrence_names, tuple[str, ...])
    assert_type(rebind(block8), Block[DACPorts[Literal[8]]])
    assert_type(accepts_any_dac(block8), Literal[8])

    # Bare literals, module Final, Final[Literal] and local Final all select
    # the literal overloads in the six tested tools.
    assert_type(r2r_ladder(1, 10 * kOhm), Block[DACPorts[Literal[1]]])
    assert_type(r2r_ladder(4, 10 * kOhm), Block[DACPorts[Literal[4]]])
    assert_type(r2r_ladder(8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(r2r_ladder(FINAL_WIDTH, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(r2r_ladder(FINAL_LITERAL_WIDTH, 10 * kOhm), Block[DACPorts[Literal[8]]])
    local_final8: Final = 8
    assert_type(r2r_ladder(local_final8, 10 * kOhm), Block[DACPorts[Literal[8]]])

    # Unknown int stays unknown through the generic fallback.
    unknown_block = r2r_ladder(dynamic, 10 * kOhm)
    assert_type(unknown_block, Block[DACPorts[int]])
    assert_type(unknown_block.ports, DACPorts[int])
    assert_type(unknown_block.ports.bits, PortVector[Port, int])
    assert_type(unknown_block.ports.bits.width, int)
    assert_type(accepts_any_dac(unknown_block), int)
    assert_type(rebind(unknown_block), Block[DACPorts[int]])
