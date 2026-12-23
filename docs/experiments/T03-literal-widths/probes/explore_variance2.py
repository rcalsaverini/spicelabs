from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)


@dataclass(frozen=True)
class Port:
    name: str


class SpecialPort(Port):
    pass


@dataclass(frozen=True)
class RefPortVector[P, N: int]:
    width: N
    ports: tuple[P, ...]


@dataclass(frozen=True)
class RefDACPorts[N: int]:
    bits: RefPortVector[Port, N]
    out: Port
    gnd: Port


@dataclass(frozen=True)
class ExplicitPortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]


@dataclass(frozen=True)
class ExplicitDACPorts(Generic[N_co]):
    bits: ExplicitPortVector[Port, N_co]
    out: Port
    gnd: Port


class PropPortVector[P, N: int]:
    __slots__ = ("_width", "_ports")

    def __init__(self, *, width: N, ports: tuple[P, ...]) -> None:
        self._width = width
        self._ports = ports

    @property
    def width(self) -> N:
        return self._width

    @property
    def ports(self) -> tuple[P, ...]:
        return self._ports


class PropDACPorts[N: int]:
    __slots__ = ("_bits", "_out", "_gnd")

    def __init__(self, *, bits: PropPortVector[Port, N], out: Port, gnd: Port) -> None:
        self._bits = bits
        self._out = out
        self._gnd = gnd

    @property
    def bits(self) -> PropPortVector[Port, N]:
        return self._bits

    @property
    def out(self) -> Port:
        return self._out

    @property
    def gnd(self) -> Port:
        return self._gnd


def ref_p_covariance(
    value: RefPortVector[SpecialPort, Literal[8]],
) -> None:
    wide_p: RefPortVector[Port, Literal[8]] = value
    wide_n: RefPortVector[SpecialPort, int] = value
    wide_both: RefPortVector[Port, int] = value
    _ = (wide_p, wide_n, wide_both)


def ref_dac_n_covariance(value: RefDACPorts[Literal[8]]) -> None:
    wide: RefDACPorts[int] = value
    _ = wide


def explicit_p_covariance(
    value: ExplicitPortVector[SpecialPort, Literal[8]],
) -> None:
    wide_p: ExplicitPortVector[Port, Literal[8]] = value
    wide_n: ExplicitPortVector[SpecialPort, int] = value
    wide_both: ExplicitPortVector[Port, int] = value
    _ = (wide_p, wide_n, wide_both)


def explicit_dac_n_covariance(value: ExplicitDACPorts[Literal[8]]) -> None:
    wide: ExplicitDACPorts[int] = value
    _ = wide


def prop_p_covariance(
    value: PropPortVector[SpecialPort, Literal[8]],
) -> None:
    wide_p: PropPortVector[Port, Literal[8]] = value
    wide_n: PropPortVector[SpecialPort, int] = value
    wide_both: PropPortVector[Port, int] = value
    _ = (wide_p, wide_n, wide_both)


def prop_dac_n_covariance(value: PropDACPorts[Literal[8]]) -> None:
    wide: PropDACPorts[int] = value
    _ = wide


def mutate_frozen(value: RefPortVector[Port, Literal[8]]) -> None:
    value.width = 4


def mutate_explicit(value: ExplicitPortVector[Port, Literal[8]]) -> None:
    value.width = 4


def mutate_prop(value: PropPortVector[Port, Literal[8]]) -> None:
    value.width = 4
