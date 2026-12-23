"""Definitions, occurrence identities and electrical interface contracts."""

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import InitVar, dataclass, field
from typing import Generic, Protocol, Self, TypeVar

type Address = tuple[str | int, ...]

_P_co = TypeVar("_P_co", covariant=True)
_D_co = TypeVar("_D_co", covariant=True)
_I_co = TypeVar("_I_co", covariant=True)

# Construction authority is never retained by a published handle or occurrence.
# In particular, dataclasses.replace cannot forward it from an existing value.
_CONSTRUCTION = object()


class Connectable(Protocol[_P_co]):
    @property
    def ports(self) -> _P_co: ...


class Definition(Protocol[_I_co]):
    def instantiate(self, name: str) -> _I_co: ...


@dataclass(frozen=True, slots=True, eq=False)
class Port:
    """An electrical endpoint with a contextual address and distinct identity."""

    address: Address
    _authority: InitVar[object] = field(kw_only=True)
    identity: object = field(default_factory=object, init=False, repr=False)

    def __post_init__(self, _authority: object) -> None:
        if _authority is not _CONSTRUCTION:
            raise ValueError("Port handles require trusted occurrence construction")

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        return self


@dataclass(frozen=True, slots=True, eq=False)
class Net:
    """A named local junction with immutable membership and independent identity."""

    name: str
    endpoints: tuple[Port, ...]
    _authority: InitVar[object] = field(kw_only=True)
    identity: object = field(default_factory=object, init=False, repr=False)

    def __post_init__(self, _authority: object) -> None:
        if _authority is not _CONSTRUCTION:
            raise ValueError("Net handles require trusted construction")

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        return self


def allocate_net(name: str, endpoints: tuple[Port, ...]) -> Net:
    return Net(name, endpoints, _authority=_CONSTRUCTION)


def allocate_port(address: Address) -> Port:
    return Port(address, _authority=_CONSTRUCTION)


def allocate_export(net: Net, index: int) -> Port:
    return allocate_port(("$export", net.name, index))


@dataclass(frozen=True, slots=True, eq=False)
class Reified(Generic[_D_co, _P_co]):
    """A named occurrence of a definition with its concrete electrical interface."""

    name: str
    definition: _D_co
    ports: _P_co
    path: tuple[str, ...]
    local_ports: tuple[tuple[Address, Port], ...]
    _authority: InitVar[object] = field(kw_only=True)
    identity: object = field(default_factory=object, init=False, repr=False)

    children: tuple[Reified[object, object], ...] = ()
    nets: tuple[Net, ...] = ()
    port_bindings: tuple[tuple[Address, str], ...] = ()
    opens: tuple[Port, ...] = ()

    def __post_init__(self, _authority: object) -> None:
        if _authority is not _CONSTRUCTION:
            raise ValueError("Reified occurrences require trusted definition construction")
        if not self.path or self.path[-1] != self.name:
            raise ValueError("Occurrence name and contextual path must agree")

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        return self


def allocate_occurrence[D, P](
    path: tuple[str, ...],
    definition: D,
    ports: P,
    local_ports: tuple[tuple[Address, Port], ...],
    *,
    children: tuple[Reified[object, object], ...] = (),
    nets: tuple[Net, ...] = (),
    port_bindings: tuple[tuple[Address, str], ...] = (),
    opens: tuple[Port, ...] = (),
) -> Reified[D, P]:
    return Reified(
        name=path[-1],
        definition=definition,
        ports=ports,
        path=path,
        local_ports=local_ports,
        children=children,
        nets=nets,
        port_bindings=port_bindings,
        opens=opens,
        _authority=_CONSTRUCTION,
    )


def validate_local_name(name: object, kind: str) -> None:
    if not isinstance(name, str) or not name or "." in name:
        raise ValueError(f"Invalid {kind} name {name!r}")


@dataclass(frozen=True, slots=True)
class EndpointAllocation:
    path: Address
    port: Port
    identity: object
    address: Address


@dataclass(frozen=True, slots=True)
class Allocation:
    occurrence: Reified[object, object]
    name: str
    path: tuple[str, ...]
    identity: object
    definition: object
    interface: object
    interface_type: type
    endpoints: tuple[EndpointAllocation, ...]


@dataclass(slots=True)
class ConstructionFrame:
    allocations: list[Allocation] = field(default_factory=list[Allocation])
    active: bool = True


_current_frame: ContextVar[ConstructionFrame | None] = ContextVar(
    "circuit_construction_frame", default=None
)


@contextmanager
def capture_allocations() -> Generator[ConstructionFrame]:
    frame = ConstructionFrame()
    token = _current_frame.set(frame)
    try:
        yield frame
    finally:
        frame.active = False
        _current_frame.reset(token)


def instantiate_primitive[D, P](
    name: str,
    definition: D,
    make_ports: Callable[[Callable[[str], Port]], P],
) -> Reified[D, P]:
    """Allocate fresh, detached endpoints using a definition's typed port factory."""
    validate_local_name(name, "occurrence")
    local_ports: list[tuple[Address, Port]] = []

    def terminal(terminal_name: str) -> Port:
        local_path = (terminal_name,)
        port = allocate_port((name, *local_path))
        local_ports.append((local_path, port))
        return port

    ports = make_ports(terminal)
    occurrence = allocate_occurrence((name,), definition, ports, tuple(local_ports))
    frame = _current_frame.get()
    if frame is not None and frame.active:
        frame.allocations.append(
            Allocation(
                occurrence=occurrence,
                name=name,
                path=occurrence.path,
                identity=occurrence.identity,
                definition=definition,
                interface=ports,
                interface_type=type(ports),
                endpoints=tuple(
                    EndpointAllocation(path, port, port.identity, port.address)
                    for path, port in local_ports
                ),
            )
        )
    return occurrence
