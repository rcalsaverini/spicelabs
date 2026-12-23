"""Covariance of the spec-shaped PortVector/DACPorts under three declarations.

Frozen dataclasses (the form shown in specification sections 5.3 and 8.3) are
treated as covariant by mypy, Pyrefly and Zuban, but as invariant by Pyright,
basedpyright and ty under PEP 695 automatic variance. Read-only properties and
legacy explicit covariant TypeVars are accepted as covariant by all six.

The calls below pass PortVector[Port, Literal[8]] to PortVector[Port, int] and
DACPorts[Literal[8]] to DACPorts[int]. This probe is outside cases/ because
required Pyright fails the frozen-dataclass lines.
"""

from dataclasses import dataclass
from typing import Generic, Literal, TypeVar


class Port:
    pass


@dataclass(frozen=True)
class PortVector[P, N: int]:
    width: N
    ports: tuple[P, ...]


@dataclass(frozen=True)
class DACPorts[N: int = Literal[8]]:
    bits: PortVector[Port, N]
    out: Port
    gnd: Port


class PropsPortVector[P, N: int]:
    def __init__(self, width: N, ports: tuple[P, ...]) -> None:
        self._width = width
        self._ports = ports

    @property
    def width(self) -> N:
        return self._width

    @property
    def ports(self) -> tuple[P, ...]:
        return self._ports


P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", covariant=True)


@dataclass(frozen=True)
class LegacyPortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]


def make_frozen_pv() -> PortVector[Port, Literal[8]]:
    raise NotImplementedError


def make_props_pv() -> PropsPortVector[Port, Literal[8]]:
    raise NotImplementedError


def make_legacy_pv() -> LegacyPortVector[Port, Literal[8]]:
    raise NotImplementedError


def make_dac() -> DACPorts[Literal[8]]:
    raise NotImplementedError


def accept_frozen_pv(value: PortVector[Port, int]) -> None:
    pass


def accept_props_pv(value: PropsPortVector[Port, int]) -> None:
    pass


def accept_legacy_pv(value: LegacyPortVector[Port, int]) -> None:
    pass


def accept_dac(value: DACPorts[int]) -> None:
    pass


accept_frozen_pv(make_frozen_pv())
accept_props_pv(make_props_pv())
accept_legacy_pv(make_legacy_pv())
accept_dac(make_dac())
