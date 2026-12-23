"""Shared typed fixture declarations for T08; no runtime construction required."""

from dataclasses import dataclass
from typing import Literal, Protocol

from interface_model import Port, PortVector


@dataclass(frozen=True)
class NestedPorts:
    left: Port
    right: Port


@dataclass(frozen=True)
class CompositePorts:
    nested: NestedPorts
    ordered: tuple[Port, Port]
    empty: tuple[()]
    first: Port
    repeated: Port


@dataclass(frozen=True, slots=True, kw_only=True)
class SlotsPorts:
    positive: Port
    negative: Port


@dataclass(frozen=True)
class DacPorts[N: int]:
    bits: PortVector[Port, N]
    out: Port
    gnd: Port


@dataclass(frozen=True)
class OtherPorts:
    bits: PortVector[Port, Literal[4]]
    out: Port
    gnd: Port


class HasBits4(Protocol):
    @property
    def bits(self) -> PortVector[Port, Literal[4]]: ...


def accept_dac4(value: DacPorts[Literal[4]]) -> None:
    _ = value


def accept_dac8(value: DacPorts[Literal[8]]) -> None:
    _ = value


def accept_bits4(value: HasBits4) -> None:
    _ = value
