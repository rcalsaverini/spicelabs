"""Literal preservation through generic calls, including r2r_ladder.

Unconstrained generic calls widen ``Literal[8]`` to ``int`` in Pyright and
basedpyright even when the argument variable is explicitly ``Literal[8]``.
mypy, Pyrefly and Zuban widen only bare literal arguments; ty preserves them.
The explicit ``context_typed`` annotation works in every checker. This probe
is outside cases/ because required Pyright fails the unconstrained assertions.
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


width4: Literal[4] = 4
width8: Literal[8] = 8

dac8 = r2r_ladder(width8, 10)
assert_type(dac8, Block[DACPorts[Literal[8]]])
requires_8bits(dac8)

dac4 = r2r_ladder(width4, 10)
assert_type(dac4, Block[DACPorts[Literal[4]]])

context_typed: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10)
requires_8bits(context_typed)

bare8 = r2r_ladder(8, 10)
assert_type(bare8, Block[DACPorts[int]])
