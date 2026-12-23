"""Literal-width constructor inference boundaries (spec §8.7).

Bare integer constructor arguments widen to ``int`` in all six checkers, so
literal preservation is exercised through explicit specialization and through
a generic ``N``-preserving helper instead of an unsound bare-literal assertion.
"""

from typing import Literal, assert_type

from interface_fixtures import DacPorts, accept_dac4
from interface_model import Port, PortVector


def bare_constructor_literal_widens_to_int(port: Port) -> None:
    vector = PortVector(4, (port, port, port, port))
    assert_type(vector, PortVector[Port, int])
    assert_type(vector.width, int)
    dac = DacPorts(vector, port, port)
    assert_type(dac, DacPorts[int])


def explicit_specialization_preserves_literal(port: Port) -> None:
    vector = PortVector[Port, Literal[4]](4, (port, port, port, port))
    assert_type(vector, PortVector[Port, Literal[4]])
    assert_type(vector.width, Literal[4])
    dac = DacPorts[Literal[4]](vector, port, port)
    assert_type(dac, DacPorts[Literal[4]])
    accept_dac4(dac)


def generic_width_preserved[N: int](
    width: N, port: Port, ports: tuple[Port, ...]
) -> PortVector[Port, N]:
    vector = PortVector(width, ports)
    assert_type(vector, PortVector[Port, N])
    assert_type(vector.width, N)
    dac = DacPorts(vector, port, port)
    assert_type(dac, DacPorts[N])
    return vector


def widened_integer_is_rejected(
    port: Port, width: int, ports: tuple[Port, ...]
) -> None:
    vector = PortVector(width, ports)
    assert_type(vector, PortVector[Port, int])
    accept_dac4(DacPorts(vector, port, port))  # expect-error
