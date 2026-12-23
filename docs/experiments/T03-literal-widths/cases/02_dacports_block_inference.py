"""Positive T03 contract: DACPorts, Block, generic N and literal consumers."""

from typing import Literal, assert_type

from t03_widths import (
    Block,
    DACPorts,
    Port,
    PortVector,
    accepts_any_dac,
    requires_4bits,
    requires_8bits,
)


def rebind_dac[N: int](dac: DACPorts[N]) -> DACPorts[N]:
    return dac


def width_of[N: int](dac: DACPorts[N]) -> N:
    return dac.bits.width


def positive(
    p: Port,
    width4: Literal[4],
    width8: Literal[8],
    dynamic: int,
) -> None:
    bits8: PortVector[Port, Literal[8]] = PortVector(
        width=width8,
        ports=(p, p, p, p, p, p, p, p),
    )
    dac8 = DACPorts(bits=bits8, out=p, gnd=p)
    assert_type(dac8, DACPorts[Literal[8]])
    assert_type(dac8.bits, PortVector[Port, Literal[8]])
    assert_type(dac8.bits.width, Literal[8])
    assert_type(dac8.out, Port)
    assert_type(dac8.gnd, Port)
    assert_type(rebind_dac(dac8), DACPorts[Literal[8]])
    assert_type(width_of(dac8), Literal[8])

    block8 = Block(ports=dac8)
    assert_type(block8, Block[DACPorts[Literal[8]]])
    assert_type(block8.ports, DACPorts[Literal[8]])
    assert_type(block8.ports.bits, PortVector[Port, Literal[8]])
    assert_type(block8.ports.bits.width, Literal[8])
    requires_8bits(block8)
    assert_type(accepts_any_dac(block8), Literal[8])

    bits4: PortVector[Port, Literal[4]] = PortVector(
        width=width4,
        ports=(p, p, p, p),
    )
    dac4 = DACPorts(bits=bits4, out=p, gnd=p)
    assert_type(dac4, DACPorts[Literal[4]])
    block4 = Block(ports=dac4)
    assert_type(block4, Block[DACPorts[Literal[4]]])
    requires_4bits(block4)
    assert_type(accepts_any_dac(block4), Literal[4])

    unknown_bits = PortVector(width=dynamic, ports=(p, p, p, p, p, p, p, p))
    assert_type(unknown_bits, PortVector[Port, int])
    unknown_dac = DACPorts(bits=unknown_bits, out=p, gnd=p)
    assert_type(unknown_dac, DACPorts[int])
    unknown_block = Block(ports=unknown_dac)
    assert_type(unknown_block, Block[DACPorts[int]])
    assert_type(width_of(unknown_dac), int)
    assert_type(accepts_any_dac(unknown_block), int)
