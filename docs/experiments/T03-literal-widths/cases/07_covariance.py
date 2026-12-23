"""Positive T03 contract: covariance of PortVector, DACPorts and Block.

Explicit covariant type variables keep all six checkers consistent. Literal[4]
still does not satisfy Literal[8]; see the negative consumer fixtures.
"""

from typing import Literal, assert_type

from t03_widths import (
    Block,
    Connectable,
    DACPorts,
    Port,
    PortVector,
    accepts_any_dac,
)


class SpecialPort(Port):
    pass


def narrow_vector_ports(value: PortVector[Port, Literal[8]]) -> None:
    pass


def narrow_vector_special_width(value: PortVector[SpecialPort, int]) -> None:
    pass


def wide_vector_ports(value: PortVector[Port, int]) -> tuple[Port, ...]:
    return value.ports


def accept_unknown_dac(dac: DACPorts[int]) -> int:
    return dac.bits.width


def accept_unknown_connectable(dac: Connectable[DACPorts[int]]) -> int:
    return accepts_any_dac(dac)


def accept_wide_block(block: Block[DACPorts[int]]) -> DACPorts[int]:
    return block.ports


def portvector_covariance(value: PortVector[SpecialPort, Literal[8]]) -> None:
    narrow_vector_ports(value)
    narrow_vector_special_width(value)
    assert_type(wide_vector_ports(value), tuple[Port, ...])


def dacports_covariance(value: DACPorts[Literal[8]]) -> None:
    assert_type(accept_unknown_dac(value), int)
    assert_type(accept_unknown_connectable(Block(ports=value)), int)


def block_covariance(
    block: Block[DACPorts[Literal[8]]],
    connectable: Connectable[DACPorts[Literal[8]]],
) -> None:
    accept_wide_block(block)
    assert_type(accept_unknown_connectable(connectable), int)
    assert_type(accepts_any_dac(connectable), Literal[8])
