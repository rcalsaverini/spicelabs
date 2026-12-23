"""Positive T03 contract: literal-preserving overloaded helper vs plain helper."""

from typing import Literal, assert_type

from t03_widths import (
    Port,
    PortVector,
    make_checked_port_vector,
    make_port_vector,
)


def positive(
    p: Port,
    width1: Literal[1],
    width4: Literal[4],
    width8: Literal[8],
    dynamic: int,
) -> None:
    # Exact literal tuples let the finite overloads retain the literal width.
    assert_type(
        make_checked_port_vector(width1, (p,)),
        PortVector[Port, Literal[1]],
    )
    assert_type(
        make_checked_port_vector(width4, (p, p, p, p)),
        PortVector[Port, Literal[4]],
    )
    assert_type(
        make_checked_port_vector(width8, (p, p, p, p, p, p, p, p)),
        PortVector[Port, Literal[8]],
    )

    # Dynamic width uses the generic fallback and keeps int.
    assert_type(
        make_checked_port_vector(dynamic, (p, p, p, p, p, p, p, p)),
        PortVector[Port, int],
    )
    assert_type(
        make_port_vector(dynamic, (p, p, p, p, p, p, p, p)),
        PortVector[Port, int],
    )
