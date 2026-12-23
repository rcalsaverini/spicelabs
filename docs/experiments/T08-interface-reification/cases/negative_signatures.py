"""Negative fixtures: every expected diagnostic is at its offending expression."""

from typing import Literal

from interface_fixtures import (
    DacPorts,
    OtherPorts,
    accept_bits4,
    accept_dac4,
    accept_dac8,
)
from interface_model import Port, PortVector, Scope, reify_interface


def wrong_concrete_interface(
    value: DacPorts[Literal[4]], scope: Scope
) -> OtherPorts:
    return reify_interface(value, scope=scope)  # expect-error


def wrong_literal_width(
    value: DacPorts[Literal[4]], scope: Scope
) -> None:
    result = reify_interface(value, scope=scope)
    accept_dac8(result)  # expect-error


def widened_width_is_not_literal(value: DacPorts[int], scope: Scope) -> None:
    result = reify_interface(value, scope=scope)
    accept_dac4(result)  # expect-error


def nominal_other_is_not_dac4(value: OtherPorts) -> None:
    accept_dac4(value)  # expect-error


def dynamic_width_is_not_structural(value: DacPorts[int]) -> None:
    accept_bits4(value)  # expect-error


def wrong_vector_element() -> None:
    PortVector[Port, Literal[1]](1, ("not-a-port",))  # expect-error


def immutable_vector_width(value: DacPorts[Literal[4]]) -> None:
    value.bits.width = 8  # expect-error


def immutable_dataclass_field(value: DacPorts[Literal[4]], port: Port) -> None:
    value.out = port  # expect-error


def wrong_tuple_arity(
    value: tuple[Port, Port, Port], scope: Scope
) -> tuple[Port, Port]:
    return reify_interface(value, scope=scope)  # expect-error
