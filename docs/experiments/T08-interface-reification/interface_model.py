"""Probe-only immutable interface traversal and occurrence reification.

This is not production DSL code.

Supported top-level interface values (and nested dataclass field values):

* ``Port`` -- one scalar endpoint, the only leaf kind;
* ``PortVector[Port, N]`` -- an ordered, cardinality-checked vector of Ports;
* plain ``tuple[Port, ...]`` -- ordered immutable tuple, including ``()``;
* frozen dataclasses whose fields are recursively supported interfaces.

Container-of-container buses (for example a tuple of tuples, a vector of
vectors, or a tuple of dataclasses) and dynamic interface schemas are
deliberately deferred and rejected explicitly.  Strings, bytes, mappings and
arbitrary iterables are never treated as port buses.

Reification rebuilds each frozen dataclass by calling its concrete class with
every declared ``init=True`` field passed by keyword.  Interfaces therefore
have a constructor contract: the class must be frozen and its constructor must
accept exactly one keyword argument per dataclass field.  Non-init fields and
constructors that require information not stored in fields are rejected.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, fields, is_dataclass
from typing import TYPE_CHECKING, Literal, Protocol, TypeGuard, cast

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


class InterfaceError(ValueError):
    """An interface cannot be traversed without losing or inventing semantics."""


@dataclass(frozen=True)
class InterfacePath:
    """A deterministic path through dataclass fields and indexed containers."""

    segments: tuple[str | int, ...] = ()

    def child(self, segment: str | int) -> InterfacePath:
        return InterfacePath((*self.segments, segment))

    def render(self) -> str:
        result = "$"
        for segment in self.segments:
            result = (
                f"{result}[{segment}]"
                if isinstance(segment, int)
                else f"{result}.{segment}"
            )
        return result


@dataclass(frozen=True)
class NetId:
    """Net equivalence is scoped; equal local names in other scopes differ."""

    scope_token: object
    local_name: str


@dataclass(frozen=True)
class EndpointId:
    """Semantic endpoint identity, separate from a display address."""

    scope_token: object
    address: InterfacePath


@dataclass(frozen=True, eq=False)
class Port:
    """A declaration-side export handle or an occurrence endpoint handle."""

    endpoint_id: EndpointId
    net_id: NetId
    role: Literal["export", "endpoint"]

    def __post_init__(self) -> None:
        _validate_role(self.role)


def _validate_role(role: object) -> None:
    if role != "export" and role != "endpoint":
        raise ValueError("Port role must be export or endpoint")


def same_endpoint(left: Port, right: Port) -> bool:
    """Compare semantic endpoint identity rather than dataclass or object identity."""

    return left.endpoint_id == right.endpoint_id


def same_net(left: Port, right: Port) -> bool:
    """Compare scoped net binding rather than display names or object identity."""

    return left.net_id == right.net_id


class Scope:
    """A unique allocation scope; its token intentionally uses object identity."""

    __slots__ = ("label", "_token", "_claimed")

    def __init__(self, label: str) -> None:
        self.label = label
        self._token = object()
        self._claimed = False

    @property
    def token(self) -> object:
        return self._token

    def claim_occurrence(self) -> None:
        """Reserve this scope for exactly one occurrence reification."""

        if self._claimed:
            raise InterfaceError(
                "Scope has already been used for an occurrence"
            )
        self._claimed = True

    def net(self, local_name: str) -> NetId:
        return NetId(self.token, local_name)

    def export(self, name: str, net: NetId) -> Port:
        return Port(
            EndpointId(self.token, InterfacePath((name,))), net, "export"
        )

    def endpoint(self, path: InterfacePath, net: NetId) -> Port:
        return Port(EndpointId(self.token, path), net, "endpoint")


def _validate_width(width: object) -> int:
    if type(width) is not int or width < 1:
        raise ValueError("Width must be a positive integer")
    return width


def _is_plain_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    # Exact class check: namedtuples and other tuple subclasses are rejected.
    return type(value) is tuple


def _require_ports_tuple(ports: object) -> tuple[object, ...]:
    if not _is_plain_tuple(ports):
        raise ValueError("Port-vector ports must be a tuple")
    return ports


@dataclass(frozen=True)
class PortVector[P, N: int]:
    """The specification's ordered, cardinality-checked immutable vector."""

    width: N
    ports: tuple[P, ...]

    def __post_init__(self) -> None:
        width = _validate_width(self.width)
        entries = _require_ports_tuple(self.ports)
        if len(entries) != width:
            raise ValueError("Port-vector cardinality mismatch")


@dataclass(frozen=True)
class PortLeaf:
    """One semantic Port with every path at which it was encountered."""

    port: Port
    paths: tuple[InterfacePath, ...]


@dataclass
class _LeafBuilder:
    port: Port
    paths: list[InterfacePath]


class _PortVectorView(Protocol):
    """Read-only structural view used after the exact PortVector runtime check."""

    @property
    def width(self) -> int: ...

    @property
    def ports(self) -> tuple[object, ...]: ...


def _is_port_vector(value: object) -> TypeGuard[_PortVectorView]:
    # Exact class check: arbitrary tuple/vector subclasses are not silently treated
    # as supported buses.
    return type(value) is PortVector


class _Traversal:
    def __init__(self, scope: Scope | None) -> None:
        self.scope = scope
        self.leaves: dict[EndpointId, _LeafBuilder] = {}
        self.reified_ports: dict[EndpointId, Port] = {}
        self.reified_nets: dict[NetId, NetId] = {}
        self.active_dataclasses: set[int] = set()

    def visit(self, value: object, path: InterfacePath) -> object:
        type_name = type(value).__name__
        if type(value) is Port:
            return self.visit_port(value, path)
        if _is_port_vector(value):
            return self.visit_vector(value, path)
        if _is_plain_tuple(value):
            return self.visit_tuple(value, path)
        if is_dataclass(value) and not isinstance(value, type):
            return self.visit_dataclass(value, path)
        if isinstance(value, (str, bytes, bytearray)):
            raise InterfaceError(
                f"Text/bytes are not interface containers at {path.render()}"
            )
        if isinstance(value, Mapping):
            raise InterfaceError(
                f"Mappings are not supported interface containers at {path.render()}"
            )
        if isinstance(value, Iterable):
            raise InterfaceError(
                f"Unsupported iterable interface container {type_name} "
                f"at {path.render()}"
            )
        raise InterfaceError(
            f"Unsupported non-Port leaf {type_name} at {path.render()}"
        )

    def visit_port(self, port: Port, path: InterfacePath) -> Port:
        identity = port.endpoint_id
        previous = self.leaves.get(identity)
        if previous is not None:
            if previous.port.net_id != port.net_id or previous.port.role != port.role:
                raise InterfaceError(
                    f"Conflicting handles for one endpoint at {path.render()}"
                )
            previous.paths.append(path)
            return self.reified_ports.get(identity, port)

        self.leaves[identity] = _LeafBuilder(port, [path])
        if self.scope is None:
            return port
        net = self.reified_nets.get(port.net_id)
        if net is None:
            net = self.scope.net(port.net_id.local_name)
            self.reified_nets[port.net_id] = net
        reified = self.scope.endpoint(path, net)
        self.reified_ports[identity] = reified
        return reified

    def direct_ports(
        self, entries: tuple[object, ...], path: InterfacePath, container: str
    ) -> tuple[Port, ...]:
        ports: list[Port] = []
        for index, item in enumerate(entries):
            if type(item) is not Port:
                raise InterfaceError(
                    f"Only direct Port {container} entries are supported at "
                    f"{path.child(index).render()}; nested buses are deferred"
                )
            ports.append(item)
        return tuple(ports)

    def visit_tuple(self, entries: tuple[object, ...], path: InterfacePath) -> object:
        ports = self.direct_ports(entries, path, "tuple")
        return tuple(
            self.visit_port(port, path.child(index))
            for index, port in enumerate(ports)
        )

    def visit_vector(self, value: _PortVectorView, path: InterfacePath) -> object:
        try:
            width = _validate_width(value.width)
        except ValueError as error:
            raise InterfaceError(
                f"Invalid vector width at {path.render()}: {error}"
            ) from error
        try:
            entries = _require_ports_tuple(value.ports)
        except ValueError as error:
            raise InterfaceError(
                f"Invalid PortVector at {path.render()}: {error}"
            ) from error
        if len(entries) != width:
            raise InterfaceError(f"Vector cardinality mismatch at {path.render()}")
        ports = self.direct_ports(entries, path, "vector")
        rebuilt = tuple(
            self.visit_port(port, path.child(index))
            for index, port in enumerate(ports)
        )
        return PortVector(width, rebuilt)

    def visit_dataclass(self, value: DataclassInstance, path: InterfacePath) -> object:
        parameters = getattr(type(value), "__dataclass_params__", None)
        if parameters is None or not parameters.frozen:
            raise InterfaceError(
                f"Mutable dataclass {type(value).__name__} at {path.render()}"
            )
        self.enter(value, path)
        try:
            replacements: dict[str, object] = {}
            for field in fields(value):
                if not field.init:
                    raise InterfaceError(
                        f"Non-init dataclass field {field.name} at {path.render()}"
                    )
                member: object = getattr(value, field.name)
                replacements[field.name] = self.visit(
                    member, path.child(field.name)
                )
            try:
                delivered: object = type(value)(**replacements)
            except TypeError as error:
                raise InterfaceError(
                    f"Constructor must accept every field by keyword at "
                    f"{path.render()}: {error}"
                ) from error
            if type(delivered) is not type(value):
                raise InterfaceError(
                    f"Constructor changed concrete interface type at {path.render()}"
                )
            return delivered
        finally:
            self.active_dataclasses.discard(id(value))

    def enter(self, value: object, path: InterfacePath) -> None:
        identity = id(value)
        if identity in self.active_dataclasses:
            raise InterfaceError(f"Cyclic interface container at {path.render()}")
        self.active_dataclasses.add(identity)


def _scan_interface(
    value: object, scope: Scope | None
) -> tuple[tuple[PortLeaf, ...], object]:
    traversal = _Traversal(scope)
    rebuilt = traversal.visit(value, InterfacePath())
    leaves = tuple(
        PortLeaf(leaf.port, tuple(leaf.paths))
        for leaf in traversal.leaves.values()
    )
    return leaves, rebuilt


def enumerate_interface(value: object) -> tuple[PortLeaf, ...]:
    """Enumerate each semantic Port once, retaining all paths in stable order."""

    leaves, _ = _scan_interface(value, None)
    return leaves


def reify_interface[P](value: P, *, scope: Scope) -> P:
    """Rebuild an immutable interface with fresh occurrence-scoped endpoints.

    The supplied scope allocates one fresh endpoint per unique semantic Port and
    one fresh net per unique scoped input net.  Callers must use a new Scope for
    each independent occurrence.
    """

    scope.claim_occurrence()
    _, rebuilt = _scan_interface(value, scope)
    # T08-UNCHECKED: recursive runtime reconstruction preserves the concrete
    # interface type and every Port leaf, but ordinary Python typing cannot
    # prove that a dynamic rebuild returns the same type parameter P.  This is
    # the single unchecked boundary in the prototype; static fixtures never
    # cast, suppress, or use Any.
    return cast(P, rebuilt)
