"""Disposable T03 typing/runtime prototype for literal integer port widths.

This is an experiment for docs/circuit-dsl-spec-v0.1.md, not a production
implementation. It intentionally omits the graph, nets, and component models
required by the full circuit DSL. ``Block.occurrence_names`` is a lightweight
T03-only stand-in used to check the r2r_ladder occurrence-count formulas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Literal, Protocol, TypeVar, overload

from dimensional import Resistance

# Explicit variance: PEP 695 auto-variance for frozen dataclass fields differed
# between the required checkers in T03 (see report.md).
P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)


@dataclass(frozen=True)
class Port:
    name: str


class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...


@dataclass(frozen=True)
class Block(Generic[P_co]):
    """Minimal read-only block occurrence; no graph or netlist is modeled."""

    ports: P_co
    occurrence_names: tuple[str, ...] = ()


def _require_positive_width(
    value: object, *, message: str = "Width must be a positive integer"
) -> int:
    if type(value) is not int:
        raise ValueError(message)
    if value < 1:
        raise ValueError(message)
    return value


def _require_exact_tuple(value: object) -> None:
    if type(value) is not tuple:
        raise TypeError("PortVector.ports must be an immutable tuple")


@dataclass(frozen=True)
class PortVector(Generic[P_co, N_co]):
    """Read-only, ordered port vector; width and count are runtime validated."""

    width: N_co
    ports: tuple[P_co, ...]

    def __post_init__(self) -> None:
        width = _require_positive_width(self.width)
        _require_exact_tuple(self.ports)
        if len(self.ports) != width:
            raise ValueError("Port-vector cardinality mismatch")


@dataclass(frozen=True)
class DACPorts(Generic[N_co]):
    bits: PortVector[Port, N_co]
    out: Port
    gnd: Port


def accepts_any_dac[N: int](dac: Connectable[DACPorts[N]]) -> N:
    return dac.ports.bits.width


def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None:
    pass


def requires_4bits(dac: Connectable[DACPorts[Literal[4]]]) -> None:
    pass


def make_port_vector[P, N: int](width: N, ports: tuple[P, ...]) -> PortVector[P, N]:
    """Plain generic helper; does not prove tuple length or literal inference."""

    return PortVector(width=width, ports=ports)


@overload
def make_checked_port_vector[P](
    width: Literal[1], ports: tuple[P]
) -> PortVector[P, Literal[1]]: ...
@overload
def make_checked_port_vector[P](
    width: Literal[4], ports: tuple[P, P, P, P]
) -> PortVector[P, Literal[4]]: ...
@overload
def make_checked_port_vector[P](
    width: Literal[8], ports: tuple[P, P, P, P, P, P, P, P]
) -> PortVector[P, Literal[8]]: ...
@overload
def make_checked_port_vector[P, N: int](
    width: N, ports: tuple[P, ...]
) -> PortVector[P, N]: ...
def make_checked_port_vector[P, N: int](
    width: N, ports: tuple[P, ...]
) -> PortVector[P, N]:
    """Optional finite-overload helper for literal widths 1, 4 and 8."""

    return PortVector(width=width, ports=ports)


@overload
def r2r_ladder(n_bits: Literal[1], resistance: Resistance) -> Block[DACPorts[Literal[1]]]: ...
@overload
def r2r_ladder(n_bits: Literal[4], resistance: Resistance) -> Block[DACPorts[Literal[4]]]: ...
@overload
def r2r_ladder(n_bits: Literal[8], resistance: Resistance) -> Block[DACPorts[Literal[8]]]: ...
@overload
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]: ...
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    """Lightweight §14.9-shaped factory: no graph, but deterministic names/counts.

    ``resistance`` is accepted for signature compatibility and is not modeled.
    """

    _require_positive_width(n_bits, message="At least one bit is required")
    horizontal = tuple(f"R_{i}" for i in range(n_bits - 1))
    vertical = tuple(f"2R_{i}" for i in range(n_bits))
    occurrence_names = (*horizontal, *vertical, "TERM")

    bit_ports = tuple(Port(f"BIT_{i}") for i in range(n_bits))
    bits: PortVector[Port, N] = PortVector(width=n_bits, ports=bit_ports)
    dac_ports: DACPorts[N] = DACPorts(
        bits=bits,
        out=Port("LADDER_0"),
        gnd=Port("gnd"),
    )
    block: Block[DACPorts[N]] = Block(
        ports=dac_ports,
        occurrence_names=occurrence_names,
    )
    return block
