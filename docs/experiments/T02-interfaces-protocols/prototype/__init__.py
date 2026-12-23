"""Typing-only T02 prototype for interface nominality, structural protocols and variance.

This is a disposable experiment for docs/circuit-dsl-spec-v0.1.md §§5.1, 7,
8.1, 8.4-8.6 and 15. It is not a production circuit DSL. Every declaration is
kept small so the static checkers, not suppression comments, decide whether the
contracts hold.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, runtime_checkable

# ---------------------------------------------------------------------------
# Ports and nominal interface values
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Port:
    name: str


@runtime_checkable
class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...


@dataclass(frozen=True)
class NonPolarizedPorts:
    a: Port
    b: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.a, self.b


@dataclass(frozen=True)
class PolarizedPorts:
    positive: Port
    negative: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.positive, self.negative


@dataclass(frozen=True)
class DiodePorts:
    anode: Port
    cathode: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.anode, self.cathode


@dataclass(frozen=True)
class VoltageRegulatorPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class SignalSourcePorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class ThirdPartyPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class SpecializedThirdPartyPorts(ThirdPartyPorts):
    pass


@dataclass(frozen=True)
class WrongPoweredPorts:
    vin: Port
    out: Port
    gnd: str


@dataclass(frozen=True)
class TwoOfThreePorts:
    vin: Port
    out: Port


@dataclass(frozen=True)
class WrongTerminalsPorts:
    @property
    def terminals(self) -> tuple[Port, Port, Port]:
        return (Port("a"), Port("b"), Port("c"))


# ---------------------------------------------------------------------------
# Structural interface requirements (including third-party interfaces)
# ---------------------------------------------------------------------------


@runtime_checkable
class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...

    @property
    def out(self) -> Port: ...

    @property
    def gnd(self) -> Port: ...


class MutablePoweredSignalSource(Protocol):
    vin: Port
    out: Port
    gnd: Port


@dataclass
class MutableThirdPartyPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class PropertyOnlyPorts:
    _ports: tuple[Port, Port, Port]

    @property
    def vin(self) -> Port:
        return self._ports[0]

    @property
    def out(self) -> Port:
        return self._ports[1]

    @property
    def gnd(self) -> Port:
        return self._ports[2]


# ---------------------------------------------------------------------------
# Automatic PEP 695 variance declarations
# ---------------------------------------------------------------------------


class AutoConnectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class AutoDefinition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


@dataclass(frozen=True)
class AutoReified[D, P]:
    name: str
    definition: D
    ports: P


class AutoReifiedReadOnly[D, P]:
    def __init__(self, name: str, definition: D, ports: P) -> None:
        self._name = name
        self._definition = definition
        self._ports = ports

    @property
    def name(self) -> str:
        return self._name

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


# ---------------------------------------------------------------------------
# Explicit covariant declarations
# ---------------------------------------------------------------------------

P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)


@runtime_checkable
class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...


class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...


@dataclass(frozen=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co


class AnyConnectable(Protocol):
    """Variance-independent builder bound: any object with a read-only ports."""

    @property
    def ports(self) -> object: ...


class CoupledDefinition[D, P](Protocol):
    """Consumer-side structural protocol that observes D and P together."""

    def instantiate(self, name: str) -> Reified[D, P]: ...


# ---------------------------------------------------------------------------
# Minimal component definitions and occurrence aliases
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResistorSpec:
    resistance: float

    def instantiate(self, name: str) -> Resistor:
        return Reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


type Resistor = Reified[ResistorSpec, NonPolarizedPorts]


@dataclass(frozen=True)
class DiodeSpec:
    def instantiate(self, name: str) -> Diode:
        return Reified(name, self, DiodePorts(Port("anode"), Port("cathode")))


type Diode = Reified[DiodeSpec, DiodePorts]


@dataclass(frozen=True)
class InductorSpec:
    def instantiate(self, name: str) -> Inductor:
        return Reified(name, self, NonPolarizedPorts(Port("a"), Port("b")))


type Inductor = Reified[InductorSpec, NonPolarizedPorts]


@dataclass(frozen=True)
class PoweredSpec:
    def instantiate(self, name: str) -> PoweredOccurrence:
        ports = SignalSourcePorts(Port("vin"), Port("out"), Port("gnd"))
        return Reified(name, self, ports)


type PoweredOccurrence = Reified[PoweredSpec, SignalSourcePorts]


@dataclass(frozen=True)
class ThirdPartySpec:
    def instantiate(self, name: str) -> ThirdPartyOccurrence:
        ports = ThirdPartyPorts(Port("vin"), Port("out"), Port("gnd"))
        return Reified(name, self, ports)


type ThirdPartyOccurrence = Reified[ThirdPartySpec, ThirdPartyPorts]


@dataclass(frozen=True)
class SpecializedThirdPartySpec:
    def instantiate(self, name: str) -> SpecializedThirdPartyOccurrence:
        ports = SpecializedThirdPartyPorts(Port("vin"), Port("out"), Port("gnd"))
        return Reified(name, self, ports)


type SpecializedThirdPartyOccurrence = Reified[
    SpecializedThirdPartySpec, SpecializedThirdPartyPorts
]


class ErasedThirdPartyDefinition:
    """Definition whose concrete occurrence class is intentionally erased to I."""

    def instantiate(self, name: str) -> Connectable[ThirdPartyPorts]:
        ports = ThirdPartyPorts(Port("vin"), Port("out"), Port("gnd"))
        return Reified(name, ThirdPartySpec(), ports)


class HasResistance(Protocol):
    @property
    def resistance(self) -> float: ...


class BaseOccurrence:
    pass


class DerivedOccurrence(BaseOccurrence):
    pass


class BaseDefinition:
    pass


class DerivedDefinition(BaseDefinition):
    pass


class Animal:
    pass


class Dog(Animal):
    pass


class Cat(Animal):
    pass


# ---------------------------------------------------------------------------
# Generic extractors, builders and structural constraints
# ---------------------------------------------------------------------------


def auto_extract_ports[P](value: AutoConnectable[P]) -> P:
    return value.ports


def auto_make_instance[I](name: str, definition: AutoDefinition[I]) -> I:
    return definition.instantiate(name)


def accept_auto_connectable(value: AutoConnectable[ThirdPartyPorts]) -> None:
    pass


def accept_auto_definition(value: AutoDefinition[BaseOccurrence]) -> None:
    pass


def accept_auto_reified(value: AutoReified[BaseDefinition, ThirdPartyPorts]) -> None:
    pass


def extract_ports[P](value: Connectable[P]) -> P:
    return value.ports


def make_instance[I: Connectable[object]](name: str, definition: Definition[I]) -> I:
    return definition.instantiate(name)


def make_instance_any[I: AnyConnectable](
    name: str, definition: Definition[I]
) -> I:
    return definition.instantiate(name)


def instantiate_coupled[D, P](
    definition: CoupledDefinition[D, P], name: str = "x"
) -> Reified[D, P]:
    return definition.instantiate(name)


class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I:
        return definition.instantiate(name)

    def instantiate_any[I: AnyConnectable](
        self, name: str, definition: Definition[I]
    ) -> I:
        return definition.instantiate(name)


def make_two_terminal_instance[I: Connectable[TwoTerminalPorts]](
    name: str, definition: Definition[I]
) -> I:
    return definition.instantiate(name)


def accept_connectable_object(value: Connectable[object]) -> None:
    pass


def accept_two_terminal_interface(value: TwoTerminalPorts) -> tuple[Port, Port]:
    return value.terminals


def requires_two_terminals(value: Connectable[TwoTerminalPorts]) -> None:
    pass


def requires_regulator(value: Connectable[VoltageRegulatorPorts]) -> None:
    pass


def requires_nonpolarized(value: Connectable[NonPolarizedPorts]) -> None:
    pass


def requires_polarized_ports(value: Connectable[PolarizedPorts]) -> None:
    pass


def requires_powered[P: PoweredSignalSource](value: Connectable[P]) -> None:
    pass


def requires_powered_erased(value: Connectable[PoweredSignalSource]) -> None:
    pass


def require_and_return[P: PoweredSignalSource](
    value: Connectable[P],
) -> Connectable[P]:
    return value


def requires_mutable_powered(value: MutablePoweredSignalSource) -> None:
    pass


def requires_resistance[D: HasResistance, P](value: Reified[D, P]) -> float:
    return value.definition.resistance


def requires_two_terminal_resistive[D: HasResistance](
    value: Reified[D, TwoTerminalPorts],
) -> float:
    return value.definition.resistance


def terminal_ports[D: HasResistance, P: TwoTerminalPorts](value: Reified[D, P]) -> P:
    return value.ports


def requires_resistor(value: Resistor) -> None:
    pass


def accept_explicit_connectable(value: Connectable[ThirdPartyPorts]) -> None:
    pass


def accept_explicit_definition(value: Definition[BaseOccurrence]) -> None:
    pass


def accept_explicit_reified(
    value: Reified[BaseDefinition, ThirdPartyPorts],
) -> None:
    pass


def accept_specialized_connectable(
    value: Connectable[SpecializedThirdPartyPorts],
) -> None:
    pass


def requires_nonpolarized_coupled[D](
    definition: CoupledDefinition[D, NonPolarizedPorts],
) -> None:
    pass


def requires_polarized_coupled[D](
    definition: CoupledDefinition[D, PolarizedPorts],
) -> None:
    pass


def requires_third_party_coupled[D](
    definition: CoupledDefinition[D, ThirdPartyPorts],
) -> None:
    pass


def same_type[T](first: T, second: T) -> T:
    return first


def needs_dog(value: Dog) -> None:
    pass
