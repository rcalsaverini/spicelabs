from __future__ import annotations

from typing import Final, Literal, assert_type

from dimensional import kOhm
from t03_widths import (
    Block,
    DACPorts,
    Port,
    PortVector,
    accepts_any_dac,
    make_checked_port_vector,
    make_port_vector,
    r2r_ladder,
)

FINAL_WIDTH: Final = 8
FINAL_LITERAL_WIDTH: Final[Literal[8]] = 8


def factory_cases(
    width1: Literal[1],
    width4: Literal[4],
    width8: Literal[8],
    width16: Literal[16],
    dynamic: int,
) -> None:
    assert_type(r2r_ladder(width1, 10 * kOhm), Block[DACPorts[Literal[1]]])
    assert_type(r2r_ladder(width4, 10 * kOhm), Block[DACPorts[Literal[4]]])
    assert_type(r2r_ladder(width8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(r2r_ladder(1, 10 * kOhm), Block[DACPorts[Literal[1]]])
    assert_type(r2r_ladder(4, 10 * kOhm), Block[DACPorts[Literal[4]]])
    assert_type(r2r_ladder(8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(r2r_ladder(FINAL_WIDTH, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(r2r_ladder(FINAL_LITERAL_WIDTH, 10 * kOhm), Block[DACPorts[Literal[8]]])
    local_final8: Final = 8
    assert_type(r2r_ladder(local_final8, 10 * kOhm), Block[DACPorts[Literal[8]]])
    assert_type(r2r_ladder(dynamic, 10 * kOhm), Block[DACPorts[int]])
    block16 = r2r_ladder(width16, 10 * kOhm)
    assert_type(block16, Block[DACPorts[int]])


def constructor_cases(p: Port, width8: Literal[8], dynamic: int) -> None:
    ports8 = (p,) * 8
    local_final8: Final = 8
    annotated: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=ports8)
    assert_type(annotated, PortVector[Port, Literal[8]])
    bare_typed = PortVector(width=width8, ports=ports8)
    assert_type(bare_typed, PortVector[Port, Literal[8]])
    bare_literal = PortVector(width=8, ports=ports8)
    assert_type(bare_literal, PortVector[Port, Literal[8]])
    final_typed = PortVector(width=FINAL_LITERAL_WIDTH, ports=ports8)
    assert_type(final_typed, PortVector[Port, Literal[8]])
    final_bare = PortVector(width=local_final8, ports=ports8)
    assert_type(final_bare, PortVector[Port, Literal[8]])
    helper = make_port_vector(width8, ports8)
    assert_type(helper, PortVector[Port, Literal[8]])
    dynamic_vector = PortVector(width=dynamic, ports=ports8)
    assert_type(dynamic_vector, PortVector[Port, int])


def helper_cases(p: Port, width1: Literal[1], width4: Literal[4], width8: Literal[8], dynamic: int) -> None:
    ports8 = (p,) * 8
    ports4 = (p,) * 4
    assert_type(make_checked_port_vector(width1, (p,)), PortVector[Port, Literal[1]])
    assert_type(make_checked_port_vector(width4, ports4), PortVector[Port, Literal[4]])
    assert_type(make_checked_port_vector(width8, ports8), PortVector[Port, Literal[8]])
    assert_type(make_checked_port_vector(8, ports8), PortVector[Port, Literal[8]])
    assert_type(make_checked_port_vector(dynamic, ports8), PortVector[Port, int])


def generic_n_cases(block8: Block[DACPorts[Literal[8]]], dynamic: int, p: Port) -> None:
    def rebind[N: int](block: Block[DACPorts[N]]) -> Block[DACPorts[N]]:
        return block

    def get_width[N: int](dac: DACPorts[N]) -> N:
        return dac.bits.width

    assert_type(accepts_any_dac(block8), Literal[8])
    assert_type(get_width(block8.ports), Literal[8])
    rebound = rebind(block8)
    assert_type(rebound, Block[DACPorts[Literal[8]]])
    assert_type(rebound.ports.bits.width, Literal[8])
    dynamic_block = r2r_ladder(dynamic, 10 * kOhm)
    assert_type(accepts_any_dac(dynamic_block), int)
    assert_type(get_width(dynamic_block.ports), int)
    assert_type(rebind(dynamic_block), Block[DACPorts[int]])
    known_vec = PortVector(width=8, ports=(p,) * 8)
    assert_type(known_vec, PortVector[Port, Literal[8]])


def static_invalid_widths(p: Port) -> None:
    def check_vector(v: PortVector[Port, bool]) -> None:
        accepts_any_dac(Block(ports=DACPorts(bits=v, out=p, gnd=p)))

    def check_zero(v: PortVector[Port, Literal[0]]) -> None:
        accepts_any_dac(Block(ports=DACPorts(bits=v, out=p, gnd=p)))

    def check_negative(v: PortVector[Port, Literal[-1]]) -> None:
        accepts_any_dac(Block(ports=DACPorts(bits=v, out=p, gnd=p)))

    def check_true(v: PortVector[Port, Literal[True]]) -> None:
        accepts_any_dac(Block(ports=DACPorts(bits=v, out=p, gnd=p)))

    def check_bool_block(block: Block[DACPorts[bool]]) -> None:
        assert_type(accepts_any_dac(block), bool)

    def check_true_block(block: Block[DACPorts[Literal[True]]]) -> None:
        assert_type(accepts_any_dac(block), Literal[True])

    def check_zero_block(block: Block[DACPorts[Literal[0]]]) -> None:
        assert_type(accepts_any_dac(block), Literal[0])

    _ = (check_vector, check_zero, check_negative, check_true, check_bool_block, check_true_block, check_zero_block)


def tuple_cases(p: Port, width8: Literal[8]) -> None:
    ports7 = (p,) * 7
    ports8 = (p,) * 8
    wrong_annotation: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=ports7)
    assert_type(wrong_annotation, PortVector[Port, Literal[8]])
    helper_wrong = make_checked_port_vector(width8, ports7)
    assert_type(helper_wrong, PortVector[Port, Literal[8]])
    plain_wrong = make_port_vector(width8, ports7)
    assert_type(plain_wrong, PortVector[Port, Literal[8]])
    # element type errors are independent of tuple length
    _ = PortVector(width=width8, ports=("a",) * 8)
    _ = PortVector(width=width8, ports=[p] * 8)
    _ = PortVector(width=width8, ports=ports8)
