"""Minimal T01 occurrence model; graph ownership is intentionally out of scope.

Variance choices were driven by the checker evidence documented in report.md:
Connectable/Definition use PEP 695 automatic variance inference; the frozen
Reified and Block classes use explicit covariant TypeVars because Pyright and
ty treat PEP 695 dataclass parameters as invariant while mypy treats frozen
fields as covariant.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from types import TracebackType
from typing import Generic, Protocol, Self, TypeVar, runtime_checkable


D_co = TypeVar("D_co", covariant=True)
P_co = TypeVar("P_co", covariant=True)


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


@dataclass(frozen=True)
class Port:
    name: str
    _identity: object = field(default_factory=object, init=False, repr=False)

    @property
    def identity(self) -> object:
        return self._identity

    def __deepcopy__(self, _memo: dict[int, object]) -> Port:
        return Port(self.name)


@dataclass(frozen=True)
class NonPolarizedPorts:
    a: Port
    b: Port


@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class BJTPorts:
    base: Port
    collector: Port
    emitter: Port


class ConstructionError(RuntimeError):
    pass


class PairingError(RuntimeError):
    pass


_TRUSTED_CONSTRUCTION = object()


@runtime_checkable
class _DeclaresPortType(Protocol):
    """Internal construction contract used only for runtime D/P validation."""

    def declared_port_type(self) -> type[object]: ...


@dataclass(frozen=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co
    children: tuple[Connectable[object], ...] = ()
    _path: tuple[str, ...] = ()
    _identity: object = field(default_factory=object, repr=False)
    _trusted: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._trusted is not _TRUSTED_CONSTRUCTION:
            raise ConstructionError("Reified values require trusted definition construction")
        expected = _expected_port_type(self.definition)
        if expected is None:
            raise PairingError("definition has no declared occurrence interface")
        if type(self.ports) is not expected:
            expected_name = getattr(expected, "__name__", repr(expected))
            actual_name = getattr(type(self.ports), "__name__", repr(type(self.ports)))
            raise PairingError(
                f"definition requires {expected_name}, got {actual_name}"
            )

    @property
    def identity(self) -> object:
        return self._identity

    @property
    def path(self) -> tuple[str, ...]:
        return self._path


def _expected_port_type(definition: object) -> type[object] | None:
    if isinstance(definition, _DeclaresPortType):
        return definition.declared_port_type()
    return None


def _make_reified[D, P](
    name: str,
    definition: D,
    ports: P,
    children: tuple[Connectable[object], ...] = (),
) -> Reified[D, P]:
    return Reified(
        name=name.rsplit(".", 1)[-1],
        definition=definition,
        ports=ports,
        children=children,
        _path=tuple(name.split(".")),
        _trusted=_TRUSTED_CONSTRUCTION,
    )


type Resistor = Reified[ResistorSpec, NonPolarizedPorts]


@dataclass(frozen=True)
class ResistorSpec:
    resistance: float

    def declared_port_type(self) -> type[object]:
        return NonPolarizedPorts

    def instantiate(self, name: str) -> Resistor:
        ports = NonPolarizedPorts(a=Port("a"), b=Port("b"))
        return _make_reified(name, self, ports)


type Inductor = Reified[InductorSpec, NonPolarizedPorts]


@dataclass(frozen=True)
class InductorSpec:
    inductance: float

    def declared_port_type(self) -> type[object]:
        return NonPolarizedPorts

    def instantiate(self, name: str) -> Inductor:
        ports = NonPolarizedPorts(a=Port("a"), b=Port("b"))
        return _make_reified(name, self, ports)


@dataclass(frozen=True)
class Net:
    name: str
    endpoints: tuple[Port, ...]


@dataclass(frozen=True)
class _Child:
    name: str
    definition: Definition[Connectable[object]]


type BlockInstance[P] = Reified[Block[P], P]


@dataclass(frozen=True)
class Block(Generic[P_co]):
    _ports: P_co
    _children: tuple[_Child, ...] = ()

    def declared_port_type(self) -> type[object]:
        return type(self._ports)

    def instantiate(self, name: str) -> BlockInstance[P_co]:
        children = tuple(
            child.definition.instantiate(f"{name}.{child.name}") for child in self._children
        )
        return _make_reified(name, self, deepcopy(self._ports), children)


class BlockBuilder:
    def __init__(self) -> None:
        self._children: list[_Child] = []
        self._names: set[str] = set()
        self._built = False

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        pass

    def instantiate[I: Connectable[object]](self, name: str, definition: Definition[I]) -> I:
        if self._built:
            raise RuntimeError("builder is already built")
        if name in self._names:
            raise ValueError(f"duplicate occurrence name: {name}")
        self._names.add(name)
        occurrence = definition.instantiate(name)
        self._children.append(_Child(name, definition))
        return occurrence

    def net(self, name: str, *endpoints: Port) -> Net:
        if not endpoints:
            raise ValueError("a net requires at least one endpoint")
        return Net(name, endpoints)

    def expose(self, net: Net) -> Port:
        return Port(net.name)

    def build[P](self, *, ports: P) -> Block[P]:
        if self._built:
            raise RuntimeError("builder is already built")
        self._built = True
        return Block(ports, tuple(self._children))


def extract_ports[P](connectable: Connectable[P]) -> P:
    return connectable.ports


def endpoint_path[D, P](occurrence: Reified[D, P], endpoint: Port) -> str:
    return ".".join((*occurrence.path, endpoint.name))


def voltage_divider(top: ResistorSpec, bottom: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", top)
        r2 = b.instantiate("R2", bottom)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)
        return b.build(
            ports=DividerPorts(vin=b.expose(vin), out=b.expose(out), gnd=b.expose(gnd))
        )
