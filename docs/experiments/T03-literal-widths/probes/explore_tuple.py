from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Literal, TypeVar, assert_type, overload

P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)


@dataclass(frozen=True)
class Port:
    name: str


@dataclass(frozen=True)
class PortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]


# plain generic helper: no tuple-length propagation
def make_port_vector[P, N: int](width: N, ports: tuple[P, ...]) -> PortVector[P, N]:
    return PortVector(width=width, ports=ports)


# overloaded helper: exact tuples for 1/4/8, generic fallback
@overload
def make_checked_vector[P](
    width: Literal[1], ports: tuple[P]
) -> PortVector[P, Literal[1]]: ...
@overload
def make_checked_vector[P](
    width: Literal[4], ports: tuple[P, P, P, P]
) -> PortVector[P, Literal[4]]: ...
@overload
def make_checked_vector[P](
    width: Literal[8], ports: tuple[P, P, P, P, P, P, P, P]
) -> PortVector[P, Literal[8]]: ...
@overload
def make_checked_vector[P, N: int](
    width: N, ports: tuple[P, ...]
) -> PortVector[P, N]: ...
def make_checked_vector[P, N: int](
    width: N, ports: tuple[P, ...]
) -> PortVector[P, N]:
    return PortVector(width=width, ports=ports)


def check(p: Port, dynamic_width: int) -> None:
    width8: Literal[8] = 8
    width4: Literal[4] = 4
    ports8 = (p, p, p, p, p, p, p, p)
    ports7 = (p, p, p, p, p, p, p)
    ports4 = (p, p, p, p)

    # plain constructor with wrong tuple length: accepted statically
    pv_wrong: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=ports7)
    assert_type(pv_wrong, PortVector[Port, Literal[8]])
    pv_wrong_bare: PortVector[Port, Literal[8]] = PortVector(width=8, ports=ports7)
    assert_type(pv_wrong_bare, PortVector[Port, Literal[8]])

    # plain generic helper with wrong tuple length: accepted statically
    helper_wrong = make_port_vector(width8, ports7)
    assert_type(helper_wrong, PortVector[Port, Literal[8]])
    assert_type(make_port_vector(width8, ports8), PortVector[Port, Literal[8]])
    assert_type(make_port_vector(dynamic_width, ports7), PortVector[Port, int])

    # overloaded helper valid cases
    assert_type(make_checked_vector(width8, ports8), PortVector[Port, Literal[8]])
    assert_type(make_checked_vector(width4, ports4), PortVector[Port, Literal[4]])
    assert_type(make_checked_vector(1, (p,)), PortVector[Port, Literal[1]])
    assert_type(
        make_checked_vector(dynamic_width, ports7), PortVector[Port, int]
    )

    # overloaded helper invalid count falls back to generic overload
    checked_wrong = make_checked_vector(width8, ports7)
    assert_type(checked_wrong, PortVector[Port, Literal[8]])
