"""Immutable nominal interfaces and ordered port vectors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar

from ._core import Port

_P_co = TypeVar("_P_co", covariant=True)
_N_co = TypeVar("_N_co", bound=int, covariant=True)


class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...


@dataclass(frozen=True, slots=True)
class NonPolarizedPorts:
    a: Port
    b: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.a, self.b


@dataclass(frozen=True, slots=True)
class PolarizedPorts:
    positive: Port
    negative: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.positive, self.negative


@dataclass(frozen=True, slots=True)
class DiodePorts:
    anode: Port
    cathode: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.anode, self.cathode


@dataclass(frozen=True, slots=True)
class BJTPorts:
    base: Port
    collector: Port
    emitter: Port


@dataclass(frozen=True, slots=True)
class OpAmpPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vplus: Port
    vminus: Port


@dataclass(frozen=True, slots=True)
class ComparatorPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class Timer555Ports:
    vcc: Port
    gnd: Port
    trigger: Port
    threshold: Port
    reset: Port
    control: Port
    discharge: Port
    out: Port


@dataclass(frozen=True, slots=True)
class TimerLatchPorts:
    trigger_set: Port
    threshold_reset: Port
    reset_n: Port
    q: Port
    qbar: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class BufferPorts:
    inp: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class ControlledSinkPorts:
    control: Port
    drain: Port
    gnd: Port


def _validate_vector(width: object, ports: tuple[object, ...]) -> None:
    if type(width) is not int or width < 1:
        raise ValueError("Width must be a positive integer")
    if type(ports) is not tuple:
        raise TypeError("Port-vector ports must be a plain tuple")
    if len(ports) != width:
        raise ValueError("Port-vector cardinality mismatch")


@dataclass(frozen=True, slots=True)
class PortVector(Generic[_P_co, _N_co]):
    """An ordered immutable vector with a checked positive cardinality."""

    width: _N_co
    ports: tuple[_P_co, ...]

    def __post_init__(self) -> None:
        _validate_vector(self.width, self.ports)


@dataclass(frozen=True, slots=True)
class DACPorts(Generic[_N_co]):
    bits: PortVector[Port, _N_co]
    out: Port
    gnd: Port
