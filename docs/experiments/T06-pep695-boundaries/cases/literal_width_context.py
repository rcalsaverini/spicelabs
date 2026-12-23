"""Portable literal-width preservation at a generic call site.

Unconstrained inference of ``r2r_ladder(width8, ...)`` widens ``Literal[8]``
to ``int`` in Pyright and basedpyright (probe: probes/literal_generic_inference.py).
Giving the binding an explicit expected type works in all six checkers.
"""

from typing import Literal, Protocol, assert_type


class DACPorts[N: int = Literal[8]]:
    pass


class Block[P]:
    def __init__(self, ports: P) -> None:
        self._ports = ports

    @property
    def ports(self) -> P:
        return self._ports


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


def r2r_ladder[N: int](n_bits: N, resistance: int) -> Block[DACPorts[N]]:
    raise NotImplementedError


def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None:
    pass


width8: Literal[8] = 8
dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10)
assert_type(dac8, Block[DACPorts[Literal[8]]])
requires_8bits(dac8)
