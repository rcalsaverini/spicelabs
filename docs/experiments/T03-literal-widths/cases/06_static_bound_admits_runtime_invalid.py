"""T03 observation: N: int statically admits bool, zero and negative widths.

These type annotations are accepted by all six checkers. Runtime construction
still rejects the corresponding values in PortVector.__post_init__ (see
runtime_probe.py). Static fixtures are never executed.
"""

from typing import Literal, assert_type

from t03_widths import Block, DACPorts, Port, PortVector, accepts_any_dac


def accepts_bool(block: Block[DACPorts[bool]]) -> None:
    assert_type(accepts_any_dac(block), bool)


def accepts_literal_true(block: Block[DACPorts[Literal[True]]]) -> None:
    assert_type(accepts_any_dac(block), Literal[True])


def accepts_zero(block: Block[DACPorts[Literal[0]]]) -> None:
    assert_type(accepts_any_dac(block), Literal[0])


def admits_bool_vector(value: PortVector[Port, bool]) -> PortVector[Port, bool]:
    assert_type(value, PortVector[Port, bool])
    return value


def admits_zero_vector(
    value: PortVector[Port, Literal[0]],
) -> PortVector[Port, Literal[0]]:
    assert_type(value, PortVector[Port, Literal[0]])
    return value


def admits_negative_vector(
    value: PortVector[Port, Literal[-1]],
) -> PortVector[Port, Literal[-1]]:
    assert_type(value, PortVector[Port, Literal[-1]])
    return value
