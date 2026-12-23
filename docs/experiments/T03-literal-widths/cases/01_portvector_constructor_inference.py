"""Positive T03 contract: PortVector construction, contextual inference, helpers."""

from typing import Literal, assert_type

from t03_widths import Port, PortVector, make_port_vector


def identity[N: int](value: PortVector[Port, N]) -> PortVector[Port, N]:
    return value


def positive(width8: Literal[8], dynamic: int) -> None:
    port_list = [Port(f"BIT_{i}") for i in range(8)]
    assert_type(port_list, list[Port])
    ports = tuple(port_list)
    assert_type(ports, tuple[Port, ...])

    # Explicit contextual annotation preserves Literal[8] in all required tools.
    contextual: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=ports)
    assert_type(contextual, PortVector[Port, Literal[8]])
    assert_type(contextual.width, Literal[8])
    assert_type(contextual.ports, tuple[Port, ...])

    # Explicit alias construction also preserves the declared literal.
    aliased = PortVector[Port, Literal[8]](width=width8, ports=ports)
    assert_type(aliased, PortVector[Port, Literal[8]])

    # Generic function return preserves N when N comes from an exact input.
    assert_type(identity(contextual), PortVector[Port, Literal[8]])

    # Unknown width stays int through constructor and plain generic helper.
    unknown = PortVector(width=dynamic, ports=ports)
    assert_type(unknown, PortVector[Port, int])
    assert_type(unknown.width, int)
    assert_type(make_port_vector(dynamic, ports), PortVector[Port, int])
