"""T07 disposable runtime graph model.

This module is a self-contained experiment for the runtime semantics of
``docs/circuit-dsl-spec-v0.1.md``.  It is deliberately minimal and is *not*
the production circuit DSL.  It models just enough frozen declarations and
scoped construction state to exercise every runtime conformance row in §15.3
that belongs to T07:

* primitive, abstract and composite definitions/occurrences;
* builder-owned local occurrence, terminal, net and export namespaces;
* hierarchical contextual addresses with separate occurrence identities;
* explicit no-connect declarations and finalization checks;
* cyclic containment detection without Python recursion failures;
* immutable ``Block`` values, deterministic rebuilds and read-only inspection.

Consumer-side flattening and cycle checks are included at the bottom as
read-only inspection helpers.  They resolve hierarchy for experiments and are
never used to wire a block.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field, fields, is_dataclass
from math import isfinite
from types import TracebackType
from typing import Generic, Literal, Protocol, Self, TypeVar, cast

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class ConstructionError(ValueError):
    """Base error for an invalid local declaration or finalization attempt."""


class BuilderStateError(RuntimeError):
    """A builder operation was attempted outside its active context."""


class CyclicContainmentError(ConstructionError):
    """A definition was re-entered while still active in its containment path."""


class StructuralExpansionError(ConstructionError):
    """A containment chain exceeded the prototype's finite-expansion bound."""


class UntrustedOccurrenceError(ConstructionError):
    """A definition hook did not produce a trusted, locally owned occurrence."""


class InvalidDefinitionError(ConstructionError):
    """A builder received an object that does not provide the definition hook."""


class InvalidNameError(ConstructionError):
    """An occurrence or net name is empty or contains the path separator '.'."""


class InvalidEndpointError(ConstructionError):
    """A non-Port value was offered where a local occurrence endpoint is needed."""


class ExportHandleError(ConstructionError):
    """A declaration-side export handle was offered as a local child endpoint."""


class NonLocalEndpointError(ConstructionError):
    """An endpoint is not an immediate child terminal of the active builder."""


class ForeignEndpointError(NonLocalEndpointError):
    """An endpoint belongs to another builder or detached scope."""


class DescendantEndpointError(NonLocalEndpointError):
    """An endpoint is a private descendant of a child occurrence."""


class DuplicateOccurrenceNameError(ConstructionError):
    """Two occurrences share a local name in one builder."""


class DuplicateNetNameError(ConstructionError):
    """Two local nets share a name in one builder."""


class RepeatedEndpointError(ConstructionError):
    """The same local endpoint was listed twice in one net declaration."""


class EndpointAlreadyOnNetError(ConstructionError):
    """A local endpoint was assigned to two distinct local nets."""


class EmptyNetError(ConstructionError):
    """A local net was declared without any endpoint."""


class NoConnectConflictError(ConstructionError):
    """A terminal is both explicitly open and wired to a local net."""


class DuplicateNoConnectError(ConstructionError):
    """A terminal was explicitly marked no-connect more than once."""


class UnassignedTerminalError(ConstructionError):
    """Finalization found a child terminal without a net or explicit open."""


class InvalidExportError(ConstructionError):
    """An export binding is not a local export handle of this builder."""


class ForeignNetError(InvalidExportError):
    """A net belongs to a different builder or scope."""


class DescendantNetError(InvalidExportError):
    """A net is private to a descendant occurrence and cannot be exposed."""


class InterfaceError(ConstructionError):
    """An interface container cannot be traversed without losing semantics."""


class PortVectorError(ConstructionError):
    """A PortVector width or cardinality is invalid."""


class UnexpectedGraphError(ConstructionError):
    """An internal prototype invariant failed (should not occur via public API)."""


# ---------------------------------------------------------------------------
# Authority tokens and public handle/value types
# ---------------------------------------------------------------------------

_TRUSTED_CONSTRUCTION = object()

type Address = tuple[str | int, ...]
type DefinitionHook[I] = Callable[[str], I]


def format_address(address: Address) -> str:
    """Render an address tuple for diagnostics and test assertions."""
    rendered = ""
    for segment in address:
        if isinstance(segment, int):
            rendered += f"[{segment}]"
        else:  # pragma: no cover - guarded by Address construction
            rendered += (f".{segment}" if rendered else segment)
    return rendered or "$"


def _type_name(value: object) -> str:
    return type(value).__name__


def _require_positive_int(
    value: object,
    message: str,
    error_type: type[ConstructionError] = PortVectorError,
) -> int:
    """Runtime-only positive-int check that also rejects bool."""
    if type(value) is not int or value < 1:
        raise error_type(message)
    return value


@dataclass(frozen=True, eq=False, repr=False)
class Port:
    """A scoped handle: a local occurrence endpoint or an export binding.

    Equality is intentionally not structural.  Semantic identity is
    ``(owner, address)`` for endpoints and ``identity`` for export handles.
    Two endpoints with the same terminal name in different occurrences or
    builders therefore never compare as the same endpoint.
    """

    role: Literal["endpoint", "export"]
    owner: object = field(repr=False)
    identity: object = field(repr=False)
    address: Address = ()
    net_name: str | None = None

    @property
    def endpoint_key(self) -> tuple[object, Address]:
        """Return the scoped endpoint identity; only defined for endpoints."""
        if self.role != "endpoint":
            raise ConstructionError(
                "export handles are declaration-side binds, not endpoints"
            )
        return (self.owner, self.address)

    def render(self) -> str:
        if self.role == "export":
            return f"<export net={self.net_name!r}>"
        return format_address(self.address)

    def __repr__(self) -> str:
        return f"Port(role={self.role!r}, {self.render()})"


@dataclass(frozen=True, eq=False, repr=False)
class Net:
    """A local net declaration returned by ``BlockBuilder.net``."""

    name: str
    owner: object = field(repr=False)
    identity: object = field(repr=False)
    endpoints: tuple[Port, ...] = field(repr=False)

    def __repr__(self) -> str:
        rendered = ", ".join(port.render() for port in self.endpoints)
        return f"Net({self.name!r}, [{rendered}])"


@dataclass(frozen=True, eq=False, repr=False)
class LocalNet:
    """One finalized local net inside an instantiated block occurrence."""

    name: str
    owner: object = field(repr=False)
    identity: object = field(repr=False)
    address: Address
    endpoints: tuple[Port, ...] = field(repr=False)

    @property
    def scoped_name(self) -> str:
        return format_address(self.address)

    def __len__(self) -> int:
        return len(self.endpoints)

    def __repr__(self) -> str:
        rendered = ", ".join(port.render() for port in self.endpoints)
        return f"LocalNet({self.scoped_name!r}, [{rendered}])"


# ---------------------------------------------------------------------------
# Interface value objects (T07 subset; full traversal is T08's scope)
# ---------------------------------------------------------------------------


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
class PassThroughPorts:
    vin: Port
    vout: Port
    gnd: Port


@dataclass(frozen=True)
class AmplifierPorts:
    inp: Port
    out: Port
    gnd: Port


@dataclass(frozen=True)
class ComparatorPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True)
class Timer555Ports:
    vcc: Port
    gnd: Port
    trigger: Port
    threshold: Port
    reset: Port
    control: Port
    discharge: Port
    out: Port


@dataclass(frozen=True)
class SingletonPorts:
    only: Port


@dataclass(frozen=True)
class PortVector[P, N: int]:
    """Ordered immutable port vector with runtime width/cardinality checks."""

    width: N
    ports: tuple[P, ...]

    def __post_init__(self) -> None:
        _require_positive_int(
            self.width, "Width must be a positive integer (not bool)"
        )
        if len(self.ports) != self.width:
            raise PortVectorError(
                f"Port-vector cardinality mismatch: width={self.width}, "
                f"ports={len(self.ports)}"
            )


@dataclass(frozen=True)
class DACPorts[N: int]:
    bits: PortVector[Port, N]  # explicitly MSB first in the reference ladder
    out: Port
    gnd: Port


# ---------------------------------------------------------------------------
# Interface traversal and reification (minimal T07 subset)
# ---------------------------------------------------------------------------


def _walk_interface(
    value: object,
    path: Address,
    active: set[int],
    make_port: Callable[[Address, Port], Port] | None,
    leaves: list[tuple[Address, Port]],
) -> object:
    if type(value) is Port:
        port = value
        if make_port is None:
            leaves.append((path, port))
            return port
        fresh = make_port(path, port)
        leaves.append((path, fresh))
        return fresh
    if type(value) is PortVector:
        vector = cast(PortVector[object, int], value)
        if type(vector.width) is not int or vector.width < 1:
            raise InterfaceError(
                f"Invalid PortVector width at {format_address(path)}"
            )
        if len(vector.ports) != vector.width:
            raise InterfaceError(
                f"PortVector cardinality mismatch at {format_address(path)}"
            )
        for entry in vector.ports:
            if type(entry) is not Port:
                raise InterfaceError(
                    f"Only direct Port vector entries are supported at "
                    f"{format_address(path)}"
                )
        _enter_container(vector, path, active)
        try:
            rebuilt_ports = tuple(
                _walk_interface(
                    entry, (*path, index), active, make_port, leaves
                )
                for index, entry in enumerate(vector.ports)
            )
            return PortVector(vector.width, rebuilt_ports)
        finally:
            active.remove(id(vector))
    if type(value) is tuple:
        items = cast(tuple[object, ...], value)
        for entry in items:
            if type(entry) is not Port:
                raise InterfaceError(
                    f"Only direct Port tuple entries are supported at "
                    f"{format_address(path)}; nested containers are deferred"
                )
        _enter_container(items, path, active)
        try:
            return tuple(
                _walk_interface(
                    item, (*path, index), active, make_port, leaves
                )
                for index, item in enumerate(items)
            )
        finally:
            active.remove(id(items))
    if is_dataclass(value) and not isinstance(value, type):
        parameters = getattr(type(value), "__dataclass_params__", None)
        if parameters is None or not getattr(parameters, "frozen", False):
            raise InterfaceError(
                f"Mutable dataclass {type(value).__name__} at "
                f"{format_address(path)}"
            )
        _enter_container(value, path, active)
        try:
            replacements: dict[str, object] = {}
            for item in fields(value):
                if not item.init:
                    raise InterfaceError(
                        f"Non-init dataclass field {item.name} at "
                        f"{format_address(path)}"
                    )
                member: object = getattr(value, item.name)
                replacements[item.name] = _walk_interface(
                    member, (*path, item.name), active, make_port, leaves
                )
            try:
                rebuilt: object = type(value)(**replacements)
            except TypeError as error:
                raise InterfaceError(
                    f"Constructor must accept every field by keyword at "
                    f"{format_address(path)}: {error}"
                ) from error
            if type(rebuilt) is not type(value):
                raise InterfaceError(
                    f"Constructor changed concrete interface type at "
                    f"{format_address(path)}"
                )
            return rebuilt
        finally:
            active.remove(id(value))
    if isinstance(value, (str, bytes, bytearray)):
        raise InterfaceError(
            f"Text/bytes are not port buses at {format_address(path)}"
        )
    if isinstance(value, Mapping):
        raise InterfaceError(
            f"Mappings are not supported at {format_address(path)}"
        )
    if isinstance(value, Iterable):
        raise InterfaceError(
            f"Mutable or arbitrary iterables are not supported at "
            f"{format_address(path)}"
        )
    raise InterfaceError(
        f"Unsupported non-Port leaf {type(value).__name__} at "
        f"{format_address(path)}"
    )


def _enter_container(value: object, path: Address, active: set[int]) -> None:
    identity = id(value)
    if identity in active:
        raise InterfaceError(
            f"Cyclic interface container at {format_address(path)}"
        )
    active.add(identity)


def enumerate_interface_leaves(value: object) -> tuple[tuple[Address, Port], ...]:
    """Return every interface Port once in deterministic traversal order.

    Field order, tuple order and PortVector order are preserved.  The T07
    model supports frozen dataclasses, direct-Port tuples and ``PortVector``;
    other containers are rejected rather than silently flattened.
    """
    collected: list[tuple[Address, Port]] = []
    _walk_interface(value, (), set(), None, collected)
    return tuple(collected)


def _reify_interface[P](
    value: P, make_port: Callable[[Address, Port], Port]
) -> tuple[P, tuple[tuple[Address, Port], ...]]:
    """Rebuild the same immutable interface with fresh occurrence endpoints."""
    collected: list[tuple[Address, Port]] = []
    rebuilt = _walk_interface(value, (), set(), make_port, collected)
    # T07-UNCHECKED: recursive runtime reconstruction establishes the same
    # concrete interface type P; ordinary Python generics cannot prove that
    # object transformation.  Public APIs never expose this cast.
    return cast(P, rebuilt), tuple(collected)


# ---------------------------------------------------------------------------
# Occurrence node / Reified
# ---------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class OccurrenceNode:
    """Read-only view of a materialized hierarchical occurrence.

    ``Reified`` extends this node with its concrete ``definition`` and typed
    ``ports`` interface.  Children are nodes because an inspection traversal
    may only need addresses, nets and private terminals.
    """

    name: str
    path: tuple[str, ...]
    identity: object = field(repr=False, compare=False)
    children: tuple[OccurrenceNode, ...] = ()
    nets: tuple[LocalNet, ...] = ()
    port_bindings: tuple[tuple[Address, str], ...] = ()
    opens: tuple[Port, ...] = ()
    local_ports: tuple[tuple[Address, Port], ...] = ()
    scope_tokens: tuple[object, ...] = field(default=(), repr=False, compare=False)
    _trusted: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._trusted is not _TRUSTED_CONSTRUCTION:
            raise ConstructionError(
                "occurrences require trusted construction; use a builder"
            )
        for local_path, port in self.local_ports:
            if port.role != "endpoint":
                raise ConstructionError(
                    "occurrence local_ports must contain endpoints"
                )
            if port.address != (*self.path, *local_path):
                raise ConstructionError(
                    f"endpoint address {port.render()} does not match "
                    f"occurrence path {format_address(self.path)} + "
                    f"{format_address(local_path)}"
                )

    def child(self, name: str) -> OccurrenceNode:
        for node in self.children:
            if node.name == name:
                return node
        raise KeyError(f"no immediate child occurrence named {name!r}")

    def net(self, name: str) -> LocalNet:
        for local_net in self.nets:
            if local_net.name == name:
                return local_net
        raise KeyError(f"no local net named {name!r}")

    def endpoint_for(self, local_path: Address) -> Port:
        for path, port in self.local_ports:
            if path == local_path:
                return port
        raise KeyError(
            f"no public endpoint at {format_address(local_path)} on "
            f"{format_address(self.path)}"
        )

    def walk(self) -> tuple[OccurrenceNode, ...]:
        """Return this node and all descendants in deterministic pre-order."""
        result: list[OccurrenceNode] = []
        stack: list[OccurrenceNode] = [self]
        while stack:
            current = stack.pop()
            result.append(current)
            for child in reversed(current.children):
                stack.append(child)
        return tuple(result)


D_co = TypeVar("D_co", covariant=True)
P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)


class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...


class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...


@dataclass(frozen=True, kw_only=True)
class Reified(OccurrenceNode, Generic[D_co, P_co]):
    """An occurrence pairing a definition value with its typed interface."""

    definition: D_co
    ports: P_co

    def __post_init__(self) -> None:
        OccurrenceNode.__post_init__(self)


def _new_reified[D, P](
    *,
    name: str,
    definition: D,
    ports: P,
    path: tuple[str, ...],
    children: tuple[OccurrenceNode, ...] = (),
    nets: tuple[LocalNet, ...] = (),
    port_bindings: tuple[tuple[Address, str], ...] = (),
    opens: tuple[Port, ...] = (),
    local_ports: tuple[tuple[Address, Port], ...] = (),
    scope_tokens: tuple[object, ...] = (),
) -> Reified[D, P]:
    return Reified(
        name=name,
        path=path,
        identity=object(),
        children=children,
        nets=nets,
        port_bindings=port_bindings,
        opens=opens,
        local_ports=local_ports,
        scope_tokens=scope_tokens,
        definition=definition,
        ports=ports,
        _trusted=_TRUSTED_CONSTRUCTION,
    )


# ---------------------------------------------------------------------------
# Definition hooks and scope propagation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _Allocation:
    owner: object = field(repr=False)
    parent_path: tuple[str, ...]


@dataclass(frozen=True)
class _ActiveEntry:
    definition: object = field(repr=False)
    name: str
    parent_path: tuple[str, ...]

    def render(self) -> str:
        return f"{type(self.definition).__name__}:{self.name}"


_CURRENT_ALLOCATION: ContextVar[_Allocation | None] = ContextVar(
    "t07_current_allocation", default=None
)
_ACTIVE_CHAIN: ContextVar[tuple[_ActiveEntry, ...]] = ContextVar(
    "t07_active_chain", default=()
)
# Resource safety bound for the recursive prototype materializer.  A cyclic
# re-entry is detected exactly by identity before this bound; this cap instead
# turns an unbounded chain of *fresh* definitions into an explicit error before
# Python raises RecursionError.  Production code should materialize iteratively
# with an explicit stack and a configurable or graph-derived budget.
_MAX_CONTAINMENT_DEPTH = 128


def _current_owner_and_parent() -> tuple[object, tuple[str, ...]]:
    """Resolve the owning builder scope and parent path for a new occurrence.

    A definition hook invoked outside any builder produces a detached
    occurrence with a fresh owner token.  Detached endpoints are inspectable
    but can never be wired into a builder because no builder owns that token.
    """
    allocation = _CURRENT_ALLOCATION.get()
    if allocation is None:
        return (object(), ())
    return (allocation.owner, allocation.parent_path)


def _definition_label(definition: object) -> str:
    return type(definition).__name__


def _materialize_definition[I](
    definition: Definition[I],
    owner: object,
    parent_path: tuple[str, ...],
    name: str,
) -> I:
    """Expand a definition as an immediate child, guarding active containment."""
    active = _ACTIVE_CHAIN.get()
    for entry in active:
        if entry.definition is definition:
            chain = " -> ".join(
                [entry.render() for entry in active] + [f"{_definition_label(definition)}:{name}"]
            )
            raise CyclicContainmentError(
                "cyclic or infinite structural containment: definition "
                f"{_definition_label(definition)} re-entered while active; "
                f"containment path: {chain}"
            )
    if len(active) >= _MAX_CONTAINMENT_DEPTH:
        recent = " -> ".join(
            [entry.render() for entry in active[-4:]]
            + [f"{_definition_label(definition)}:{name}"]
        )
        raise StructuralExpansionError(
            "structural expansion exceeded prototype containment depth "
            f"{_MAX_CONTAINMENT_DEPTH}: definition "
            f"{_definition_label(definition)} was not proven finite; recent "
            f"path: {recent}"
        )
    entry = _ActiveEntry(definition=definition, name=name, parent_path=parent_path)
    chain_token = _ACTIVE_CHAIN.set((*active, entry))
    allocation_token = _CURRENT_ALLOCATION.set(
        _Allocation(owner=owner, parent_path=parent_path)
    )
    try:
        return definition.instantiate(name)
    finally:
        _CURRENT_ALLOCATION.reset(allocation_token)
        _ACTIVE_CHAIN.reset(chain_token)


def _require_occurrence_node(value: object, *, context: str) -> OccurrenceNode:
    if not isinstance(value, OccurrenceNode):
        raise UntrustedOccurrenceError(
            f"{context} produced {type(value).__name__}; T07 accepts only "
            "trusted Reified occurrences created by its definition hooks"
        )
    return value


def _check_materialized_node(
    node: OccurrenceNode,
    *,
    name: str,
    parent_path: tuple[str, ...],
    owner: object,
    context: str,
) -> None:
    expected_path = (*parent_path, name)
    if node.name != name or node.path != expected_path:
        raise UntrustedOccurrenceError(
            f"{context} returned occurrence named {node.name!r} at "
            f"{format_address(node.path)}; expected {name!r} at "
            f"{format_address(expected_path)}"
        )
    if node.scope_tokens and any(token is owner for token in node.scope_tokens):
        raise UntrustedOccurrenceError(
            f"{context} reused its owner scope as an internal scope token"
        )
    for local_path, port in node.local_ports:
        if port.role != "endpoint":
            raise UntrustedOccurrenceError(
                f"{context} returned non-endpoint public handle {port!r}"
            )
        if port.owner is not owner:
            raise UntrustedOccurrenceError(
                f"{context} returned endpoint {port.render()} not owned by "
                "the registering builder scope"
            )
        if port.address != (*expected_path, *local_path):
            raise UntrustedOccurrenceError(
                f"{context} returned endpoint {port.render()} with "
                "inconsistent contextual address"
            )


def _instantiate_leaf[D, P](
    definition: D,
    name: str,
    make_ports: Callable[[Callable[[Address], Port]], P],
) -> Reified[D, P]:
    owner, parent_path = _current_owner_and_parent()
    path = parent_path + (name,)

    def make_port(local_path: Address) -> Port:
        return Port(
            role="endpoint",
            owner=owner,
            identity=object(),
            address=(*path, *local_path),
        )

    ports = make_ports(make_port)
    local_ports = enumerate_interface_leaves(ports)
    return _new_reified(
        name=name,
        definition=definition,
        ports=ports,
        path=path,
        local_ports=local_ports,
    )


def _make_resistor_ports(
    make_port: Callable[[Address], Port],
) -> NonPolarizedPorts:
    return NonPolarizedPorts(a=make_port(("a",)), b=make_port(("b",)))


def _make_comparator_ports(
    make_port: Callable[[Address], Port],
) -> ComparatorPorts:
    return ComparatorPorts(
        non_inverting=make_port(("non_inverting",)),
        inverting=make_port(("inverting",)),
        out=make_port(("out",)),
        vcc=make_port(("vcc",)),
        gnd=make_port(("gnd",)),
    )


def _make_timer_ports(make_port: Callable[[Address], Port]) -> Timer555Ports:
    return Timer555Ports(
        vcc=make_port(("vcc",)),
        gnd=make_port(("gnd",)),
        trigger=make_port(("trigger",)),
        threshold=make_port(("threshold",)),
        reset=make_port(("reset",)),
        control=make_port(("control",)),
        discharge=make_port(("discharge",)),
        out=make_port(("out",)),
    )


def _make_amplifier_ports(make_port: Callable[[Address], Port]) -> AmplifierPorts:
    return AmplifierPorts(
        inp=make_port(("inp",)),
        out=make_port(("out",)),
        gnd=make_port(("gnd",)),
    )


# ---------------------------------------------------------------------------
# Primitive and abstract specifications
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResistorSpec:
    """Minimal resistor definition; quantities belong to T04."""

    resistance: float

    def __post_init__(self) -> None:
        if (
            isinstance(self.resistance, bool)
            or not isfinite(self.resistance)
            or self.resistance <= 0
        ):
            raise ConstructionError(
                "ResistorSpec.resistance must be finite and positive"
            )

    def instantiate(self, name: str) -> Reified[ResistorSpec, NonPolarizedPorts]:
        return _instantiate_leaf(self, name, _make_resistor_ports)


type Resistor = Reified[ResistorSpec, NonPolarizedPorts]


@dataclass(frozen=True)
class IdealComparatorSpec:
    """Abstract comparator definition; lawful DSL value without a model."""

    def instantiate(self, name: str) -> Reified[IdealComparatorSpec, ComparatorPorts]:
        return _instantiate_leaf(self, name, _make_comparator_ports)


@dataclass(frozen=True)
class Timer555Spec:
    """Abstract timer definition; lawful DSL value without a model."""

    def instantiate(self, name: str) -> Reified[Timer555Spec, Timer555Ports]:
        return _instantiate_leaf(self, name, _make_timer_ports)


@dataclass(frozen=True)
class InvertingAmplifierSpec:
    """Abstract amplifier used to build a finite feedback loop."""

    def instantiate(
        self, name: str
    ) -> Reified[InvertingAmplifierSpec, AmplifierPorts]:
        return _instantiate_leaf(self, name, _make_amplifier_ports)


# ---------------------------------------------------------------------------
# Block definition value
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _TemplateChild:
    name: str
    definition: Definition[Connectable[object]]


@dataclass(frozen=True)
class _NetTemplate:
    name: str
    endpoint_addresses: tuple[Address, ...]


def _definition_signature(definition: object) -> object:
    """Stable topology fingerprint for a definition, ignoring identities."""
    if isinstance(definition, Block):
        return ("Block", definition.topology())
    if isinstance(definition, ResistorSpec):
        return ("ResistorSpec", definition.resistance)
    if isinstance(definition, (IdealComparatorSpec, Timer555Spec, InvertingAmplifierSpec)):
        return (type(definition).__qualname__,)
    return (type(definition).__qualname__,)


@dataclass(frozen=True, eq=False)
class Block(Generic[P_co]):
    """Immutable reusable composite definition; never itself connectable."""

    _interface: P_co = field(repr=False)
    _interface_entries: tuple[tuple[Address, str], ...] = field(repr=False)
    _children: tuple[_TemplateChild, ...] = field(repr=False)
    _nets: tuple[_NetTemplate, ...] = field(repr=False)
    _opens: tuple[Address, ...] = field(repr=False)
    _trusted: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._trusted is not _TRUSTED_CONSTRUCTION:
            raise ConstructionError(
                "Block values must be produced by BlockBuilder.build()"
            )

    def topology(self) -> object:
        """Return the identity-free topology signature used for equivalence.

        Interface entry order is preserved because it is semantically
        meaningful.  Child occurrence order, net declaration order and
        endpoint argument order are canonicalized because construction order
        does not change semantics.
        """
        entries = dict(self._interface_entries)
        interface_entries = tuple(
            (path, entries[path])
            for path, _port in enumerate_interface_leaves(self._interface)
        )
        children = tuple(
            sorted(
                (
                    (child.name, _definition_signature(child.definition))
                    for child in self._children
                ),
                key=lambda item: item[0],
            )
        )
        nets = tuple(
            sorted(
                (
                    (
                        net_template.name,
                        tuple(
                            sorted(
                                net_template.endpoint_addresses,
                                key=repr,
                            )
                        ),
                    )
                    for net_template in self._nets
                ),
                key=lambda item: item[0],
            )
        )
        opens = tuple(sorted(self._opens, key=repr))
        return (
            "Block",
            _type_name(self._interface),
            interface_entries,
            children,
            nets,
            opens,
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Block):
            return NotImplemented
        return self.topology() == other.topology()

    def __hash__(self) -> int:
        return hash(self.topology())

    def instantiate(self, name: str) -> BlockInstance[P_co]:
        parent_owner, parent_path = _current_owner_and_parent()
        occurrence_path = parent_path + (name,)
        internal_owner = object()

        child_occurrences: list[OccurrenceNode] = []
        address_ports: dict[Address, Port] = {}
        descendant_scopes: list[object] = []
        for child in self._children:
            materialized = _materialize_definition(
                child.definition, internal_owner, occurrence_path, child.name
            )
            node = _require_occurrence_node(
                materialized, context=f"block {format_address(occurrence_path)}"
            )
            _check_materialized_node(
                node,
                name=child.name,
                parent_path=occurrence_path,
                owner=internal_owner,
                context=(
                    f"block {format_address(occurrence_path)} child "
                    f"{child.name!r}"
                ),
            )
            child_occurrences.append(node)
            descendant_scopes.extend(node.scope_tokens)
            for local_path, port in node.local_ports:
                key = (child.name, *local_path)
                if key in address_ports:
                    raise UnexpectedGraphError(
                        f"duplicate child endpoint address {format_address(key)}"
                    )
                address_ports[key] = port

        local_nets: list[LocalNet] = []
        nets_by_name: dict[str, LocalNet] = {}
        for template in self._nets:
            endpoints: list[Port] = []
            for address in template.endpoint_addresses:
                found = address_ports.get(address)
                if found is None:
                    raise UnexpectedGraphError(
                        f"block template net {template.name!r} references "
                        f"missing endpoint {format_address(address)}"
                    )
                endpoints.append(found)
            local_net = LocalNet(
                name=template.name,
                owner=internal_owner,
                identity=object(),
                address=(*occurrence_path, "net", template.name),
                endpoints=tuple(endpoints),
            )
            local_nets.append(local_net)
            nets_by_name[local_net.name] = local_net

        opens: list[Port] = []
        for address in self._opens:
            found_open = address_ports.get(address)
            if found_open is None:
                raise UnexpectedGraphError(
                    f"block template open references missing endpoint "
                    f"{format_address(address)}"
                )
            opens.append(found_open)

        entries = dict(self._interface_entries)

        def make_public_port(path: Address, _old: Port) -> Port:
            if path not in entries:
                raise UnexpectedGraphError(
                    f"interface path {format_address(path)} has no export binding"
                )
            return Port(
                role="endpoint",
                owner=parent_owner,
                identity=object(),
                address=(*occurrence_path, *path),
            )

        new_ports, local_ports = _reify_interface(self._interface, make_public_port)
        bindings: list[tuple[Address, str]] = []
        for path, _port in local_ports:
            net_name = entries.get(path)
            if net_name is None or net_name not in nets_by_name:
                raise UnexpectedGraphError(
                    f"interface path {format_address(path)} binds unknown net "
                    f"{net_name!r} in {format_address(occurrence_path)}"
                )
            bindings.append((path, net_name))

        return _new_reified(
            name=name,
            definition=self,
            ports=new_ports,
            path=occurrence_path,
            children=tuple(child_occurrences),
            nets=tuple(local_nets),
            port_bindings=tuple(bindings),
            opens=tuple(opens),
            local_ports=local_ports,
            scope_tokens=(internal_owner, *descendant_scopes),
        )


type BlockInstance[P] = Reified[Block[P], P]


def _new_block[P](
    *,
    interface: P,
    interface_entries: tuple[tuple[Address, str], ...],
    children: tuple[tuple[str, Definition[Connectable[object]]], ...],
    nets: tuple[_NetTemplate, ...],
    opens: tuple[Address, ...],
) -> Block[P]:
    template_children = tuple(
        _TemplateChild(name=name, definition=definition)
        for name, definition in children
    )
    return Block(
        _interface=interface,
        _interface_entries=interface_entries,
        _children=template_children,
        _nets=nets,
        _opens=opens,
        _trusted=_TRUSTED_CONSTRUCTION,
    )


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------

type BuilderState = Literal["created", "active", "built", "failed", "closed"]


class BlockBuilder:
    """Scoped construction state and finalization for one composite block.

    Operations are valid only inside ``with BlockBuilder() as b:``.  Exiting
    never builds implicitly; successful or failed ``build`` snapshots or
    discards local state respectively.
    """

    def __init__(self, *, label: str = "block") -> None:
        self._label = label
        self._token = object()
        self._state: BuilderState = "created"
        self._child_records: list[
            tuple[str, Definition[Connectable[object]], OccurrenceNode]
        ] = []
        self._occurrence_names: set[str] = set()
        self._endpoint_ports: dict[tuple[object, Address], Port] = {}
        self._endpoint_net: dict[tuple[object, Address], str] = {}
        self._no_connect_keys: set[tuple[object, Address]] = set()
        self._no_connect_order: list[Port] = []
        self._descendant_scopes: set[object] = set()
        self._nets_order: list[Net] = []
        self._nets_by_name: dict[str, Net] = {}
        self._exports: dict[object, Port] = {}

    def _reset_state(self) -> None:
        self._child_records = []
        self._occurrence_names = set()
        self._endpoint_ports = {}
        self._endpoint_net = {}
        self._no_connect_keys = set()
        self._no_connect_order = []
        self._descendant_scopes = set()
        self._nets_order = []
        self._nets_by_name = {}
        self._exports = {}

    @property
    def state(self) -> BuilderState:
        return self._state

    @property
    def label(self) -> str:
        return self._label

    def __enter__(self) -> Self:
        if self._state != "created":
            raise BuilderStateError(
                f"builder {self._label!r} cannot be re-entered "
                f"(state={self._state!r})"
            )
        self._state = "active"
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._state == "active":
            self._reset_state()
            self._state = "closed"
        elif self._state in ("built", "failed"):
            self._reset_state()
        # created/closed need no action; an exception always propagates.
        return None

    def _require_active(self) -> None:
        if self._state != "active":
            raise BuilderStateError(
                f"builder {self._label!r} is not active "
                f"(state={self._state!r}); use it inside 'with BlockBuilder()'"
            )

    def _fail(self) -> None:
        self._reset_state()
        self._state = "failed"

    @staticmethod
    def _validate_name(name: object, kind: str) -> str:
        if not isinstance(name, str) or not name or "." in name:
            raise InvalidNameError(
                f"invalid {kind} name {name!r}: names must be non-empty "
                "strings without '.'"
            )
        return name

    def _is_descendant_owner(self, owner: object) -> bool:
        try:
            return owner in self._descendant_scopes
        except TypeError:
            return False

    def _validate_local_endpoint(self, endpoint: object, *, action: str) -> Port:
        if not isinstance(endpoint, Port):
            raise InvalidEndpointError(
                f"{action} in block {self._label!r}: expected a local "
                f"occurrence endpoint, got {type(endpoint).__name__}"
            )
        if endpoint.role != "endpoint":
            raise ExportHandleError(
                f"{action} in block {self._label!r}: {endpoint.render()} is "
                "a declaration-side export handle, not a local child endpoint"
            )
        if endpoint.owner is not self._token:
            if self._is_descendant_owner(endpoint.owner):
                raise DescendantEndpointError(
                    f"{action} in block {self._label!r}: endpoint "
                    f"{endpoint.render()} is a private descendant endpoint of "
                    "a child occurrence; wire only that child's public ports"
                )
            raise ForeignEndpointError(
                f"{action} in block {self._label!r}: endpoint "
                f"{endpoint.render()} does not belong to this builder scope "
                "(endpoints are local to the builder that created them)"
            )
        key = endpoint.endpoint_key
        known = self._endpoint_ports.get(key)
        if known is None or known.identity is not endpoint.identity:
            raise ForeignEndpointError(
                f"{action} in block {self._label!r}: endpoint "
                f"{endpoint.render()} is not the registered handle of an "
                "immediate local child occurrence"
            )
        return endpoint

    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I:
        self._require_active()
        self._validate_name(name, "occurrence")
        if name in self._occurrence_names:
            raise DuplicateOccurrenceNameError(
                f"duplicate occurrence name {name!r} in block "
                f"{self._label!r}; occurrence names are unique within one "
                "builder occurrence namespace"
            )
        if not callable(getattr(definition, "instantiate", None)):
            raise InvalidDefinitionError(
                f"definition for occurrence {name!r} in block {self._label!r} "
                f"does not implement instantiate(name): "
                f"{type(definition).__name__}"
            )
        occurrence = _materialize_definition(definition, self._token, (), name)
        node = _require_occurrence_node(
            occurrence,
            context=(
                f"definition {type(definition).__name__} for occurrence "
                f"{name!r} in block {self._label!r}"
            ),
        )
        _check_materialized_node(
            node,
            name=name,
            parent_path=(),
            owner=self._token,
            context=(
                f"definition {type(definition).__name__} for occurrence "
                f"{name!r} in block {self._label!r}"
            ),
        )
        new_keys: dict[tuple[object, Address], Port] = {}
        for _local_path, port in node.local_ports:
            key = port.endpoint_key
            if key in self._endpoint_ports or key in new_keys:
                raise UntrustedOccurrenceError(
                    f"occurrence {name!r} in block {self._label!r} returned a "
                    f"duplicate local endpoint {port.render()}"
                )
            new_keys[key] = port
        self._endpoint_ports.update(new_keys)
        self._occurrence_names.add(name)
        self._child_records.append((name, definition, node))
        self._descendant_scopes.update(node.scope_tokens)
        return occurrence

    def net(self, name: str, *endpoints: Port) -> Net:
        self._require_active()
        self._validate_name(name, "net")
        if name in self._nets_by_name:
            raise DuplicateNetNameError(
                f"duplicate net name {name!r} in block {self._label!r}; net "
                "names are unique within one builder net namespace"
            )
        if not endpoints:
            raise EmptyNetError(
                f"net {name!r} in block {self._label!r} must declare at least "
                "one local occurrence endpoint; empty nets are invalid in v0.1"
            )
        validated: list[Port] = []
        seen: dict[tuple[object, Address], Port] = {}
        for raw_endpoint in endpoints:
            port = self._validate_local_endpoint(
                raw_endpoint, action=f"net {name!r}"
            )
            key = port.endpoint_key
            if key in seen:
                raise RepeatedEndpointError(
                    f"endpoint {port.render()} appears more than once in net "
                    f"{name!r} of block {self._label!r}"
                )
            seen[key] = port
            if key in self._no_connect_keys:
                raise NoConnectConflictError(
                    f"endpoint {port.render()} is already marked no-connect "
                    f"and cannot join net {name!r} in block {self._label!r}"
                )
            existing_net = self._endpoint_net.get(key)
            if existing_net is not None:
                raise EndpointAlreadyOnNetError(
                    f"endpoint {port.render()} is already assigned to local "
                    f"net {existing_net!r} and cannot join net {name!r} in "
                    f"block {self._label!r}"
                )
            validated.append(port)
        declared = Net(
            name=name,
            owner=self._token,
            identity=object(),
            endpoints=tuple(validated),
        )
        self._nets_order.append(declared)
        self._nets_by_name[name] = declared
        for port in validated:
            self._endpoint_net[port.endpoint_key] = name
        return declared

    def no_connect(self, endpoint: Port) -> None:
        self._require_active()
        port = self._validate_local_endpoint(endpoint, action="no_connect")
        key = port.endpoint_key
        existing_net = self._endpoint_net.get(key)
        if existing_net is not None:
            raise NoConnectConflictError(
                f"endpoint {port.render()} is already wired to net "
                f"{existing_net!r} and cannot be marked no-connect in block "
                f"{self._label!r}"
            )
        if key in self._no_connect_keys:
            raise DuplicateNoConnectError(
                f"endpoint {port.render()} is already marked no-connect in "
                f"block {self._label!r}"
            )
        self._no_connect_keys.add(key)
        self._no_connect_order.append(port)
        return None

    def _validate_expose_net(self, candidate: object) -> Net:
        if isinstance(candidate, LocalNet):
            raise DescendantNetError(
                f"expose in block {self._label!r} cannot bind private "
                f"descendant net {candidate.scoped_name!r}"
            )
        if not isinstance(candidate, Net):
            raise InvalidExportError(
                f"expose in block {self._label!r} requires a local Net, got "
                f"{type(candidate).__name__}"
            )
        if candidate.owner is not self._token:
            raise ForeignNetError(
                f"expose in block {self._label!r}: net {candidate.name!r} "
                "does not belong to this builder scope"
            )
        current = self._nets_by_name.get(candidate.name)
        if current is not candidate:
            raise ForeignNetError(
                f"expose in block {self._label!r}: net {candidate.name!r} is not "
                "currently declared in this builder"
            )
        return candidate

    def expose(self, net: Net) -> Port:
        self._require_active()
        local_net = self._validate_expose_net(net)
        handle = Port(
            role="export",
            owner=self._token,
            identity=object(),
            address=(),
            net_name=local_net.name,
        )
        self._exports[handle.identity] = handle
        return handle

    def _validate_interface_entry(
        self, path: Address, port: Port
    ) -> tuple[Address, str]:
        rendered = format_address(path)
        if port.role != "export":
            raise InvalidExportError(
                f"interface entry {rendered!r} in block {self._label!r} must "
                f"be an export handle from this builder, got {port.render()}"
            )
        if port.owner is not self._token:
            raise InvalidExportError(
                f"interface entry {rendered!r} in block {self._label!r} is an "
                "export handle owned by another builder scope"
            )
        registered = self._exports.get(port.identity)
        if registered is None or registered is not port:
            raise InvalidExportError(
                f"interface entry {rendered!r} in block {self._label!r} is not "
                "a handle created by this builder's expose()"
            )
        net_name = port.net_name
        if net_name is None or net_name not in self._nets_by_name:
            raise InvalidExportError(
                f"interface entry {rendered!r} in block {self._label!r} "
                f"exports unknown local net {net_name!r}"
            )
        return (path, net_name)

    def _validate_finite_occurrences(self) -> None:
        seen_paths: set[tuple[str, ...]] = set()
        seen_identities: set[object] = set()
        stack: list[OccurrenceNode] = [node for _n, _d, node in self._child_records]
        while stack:
            node = stack.pop()
            if node.path in seen_paths:
                raise UnexpectedGraphError(
                    f"duplicate contextual occurrence address "
                    f"{format_address(node.path)} during finalization"
                )
            if node.identity in seen_identities:
                raise UnexpectedGraphError(
                    f"duplicate occurrence identity at "
                    f"{format_address(node.path)} during finalization"
                )
            seen_paths.add(node.path)
            seen_identities.add(node.identity)
            stack.extend(node.children)

    def _freeze[P](self, ports: P) -> Block[P]:
        unassigned: list[Port] = []
        for key, port in self._endpoint_ports.items():
            if key not in self._endpoint_net and key not in self._no_connect_keys:
                unassigned.append(port)
        if unassigned:
            rendered = ", ".join(
                sorted(port.render() for port in unassigned)
            )
            raise UnassignedTerminalError(
                f"finalization of block {self._label!r} failed: unassigned "
                f"terminal(s) [{rendered}]; assign each terminal to exactly "
                "one local net or mark it no_connect"
            )

        leaves = enumerate_interface_leaves(ports)
        entries = tuple(
            self._validate_interface_entry(path, port) for path, port in leaves
        )

        self._validate_finite_occurrences()
        for net in self._nets_order:
            if not net.endpoints:
                raise UnexpectedGraphError(
                    f"net {net.name!r} in block {self._label!r} is empty"
                )
        templates: list[_NetTemplate] = []
        for net in self._nets_order:
            addresses = tuple(port.address for port in net.endpoints)
            templates.append(
                _NetTemplate(name=net.name, endpoint_addresses=addresses)
            )
        opens = tuple(port.address for port in self._no_connect_order)
        children = tuple(
            (name, definition)
            for name, definition, _node in self._child_records
        )
        return _new_block(
            interface=ports,
            interface_entries=entries,
            children=children,
            nets=tuple(templates),
            opens=opens,
        )

    def build[P](self, *, ports: P) -> Block[P]:
        self._require_active()
        try:
            block = self._freeze(ports)
        except Exception:
            self._fail()
            raise
        self._reset_state()
        self._state = "built"
        return block


# ---------------------------------------------------------------------------
# Reference factories
# ---------------------------------------------------------------------------


def voltage_divider(top: ResistorSpec, bottom: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder(label="voltage_divider") as b:
        r1 = b.instantiate("R1", top)
        r2 = b.instantiate("R2", bottom)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)
        return b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def pass_through_resistor() -> Block[PassThroughPorts]:
    """A resistor block whose two public names alias one private local net."""
    with BlockBuilder(label="pass_through_resistor") as b:
        r = b.instantiate("R1", ResistorSpec(1_000.0))
        power = b.net("power", r.ports.a)
        gnd = b.net("gnd", r.ports.b)
        return b.build(
            ports=PassThroughPorts(
                vin=b.expose(power),
                vout=b.expose(power),
                gnd=b.expose(gnd),
            )
        )


def feedback_loop() -> Block[AmplifierPorts]:
    """Two abstract inverting amplifiers wired into a finite feedback ring."""
    with BlockBuilder(label="feedback_loop") as b:
        left = b.instantiate("A", InvertingAmplifierSpec())
        right = b.instantiate("B", InvertingAmplifierSpec())
        loop_in = b.net("loop_in", left.ports.inp, right.ports.out)
        loop_out = b.net("loop_out", left.ports.out, right.ports.inp)
        gnd = b.net("gnd", left.ports.gnd, right.ports.gnd)
        return b.build(
            ports=AmplifierPorts(
                inp=b.expose(loop_in),
                out=b.expose(loop_out),
                gnd=b.expose(gnd),
            )
        )


def r2r_ladder[N: int](n_bits: N, resistance: float) -> Block[DACPorts[N]]:
    _require_positive_int(n_bits, "At least one bit is required", ConstructionError)
    r = ResistorSpec(resistance)
    r2 = ResistorSpec(2 * resistance)
    with BlockBuilder(label="r2r_ladder") as b:
        horizontal = [
            b.instantiate(f"R_{i}", r) for i in range(n_bits - 1)
        ]
        vertical = [
            b.instantiate(f"2R_{i}", r2) for i in range(n_bits)
        ]
        termination = b.instantiate("TERM", r2)
        ladder_nets: list[Net] = []
        for i in range(n_bits):
            endpoints: list[Port] = [vertical[i].ports.a]
            if i > 0:
                endpoints.append(horizontal[i - 1].ports.b)
            if i < n_bits - 1:
                endpoints.append(horizontal[i].ports.a)
            if i == n_bits - 1:
                endpoints.append(termination.ports.a)
            ladder_nets.append(b.net(f"LADDER_{i}", *endpoints))
        bit_nets = [
            b.net(f"BIT_{i}", branch.ports.b)
            for i, branch in enumerate(vertical)
        ]
        gnd = b.net("gnd", termination.ports.b)
        bits = PortVector[Port, N](
            width=n_bits,
            ports=tuple(b.expose(net) for net in bit_nets),
        )
        ports: DACPorts[N] = DACPorts(
            bits=bits,
            out=b.expose(ladder_nets[0]),
            gnd=b.expose(gnd),
        )
        return b.build(ports=ports)


# ---------------------------------------------------------------------------
# Read-only consumer-side inspection helpers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EffectiveNet:
    """One flattened electrical equivalence class (consumer interpretation)."""

    endpoints: tuple[Port, ...]

    def contains(self, port: Port) -> bool:
        key = port.endpoint_key
        return any(endpoint.endpoint_key == key for endpoint in self.endpoints)

    @property
    def addresses(self) -> tuple[Address, ...]:
        return tuple(endpoint.address for endpoint in self.endpoints)

    def rendered(self) -> tuple[str, ...]:
        return tuple(sorted(endpoint.render() for endpoint in self.endpoints))


def flatten_connectivity(root: OccurrenceNode) -> tuple[EffectiveNet, ...]:
    """Resolve hierarchy and public aliases into flattened effective nets.

    This is a read-only consumer-side interpretation used by the probe.  It is
    not used for wiring and does not mutate the declaration hierarchy.
    """
    nodes = root.walk()
    all_keys: list[tuple[object, Address]] = []
    seen_key: set[tuple[object, Address]] = set()
    for node in nodes:
        for _path, port in node.local_ports:
            key = port.endpoint_key
            if key not in seen_key:
                seen_key.add(key)
                all_keys.append(key)
        for local_net in node.nets:
            for port in local_net.endpoints:
                key = port.endpoint_key
                if key not in seen_key:
                    seen_key.add(key)
                    all_keys.append(key)
        for port in node.opens:
            key = port.endpoint_key
            if key not in seen_key:
                seen_key.add(key)
                all_keys.append(key)
    parent: dict[tuple[object, Address], tuple[object, Address]] = {
        key: key for key in all_keys
    }

    def find(key: tuple[object, Address]) -> tuple[object, Address]:
        root = key
        while parent[root] != root:
            root = parent[root]
        while parent[key] != root:
            nxt = parent[key]
            parent[key] = root
            key = nxt
        return root

    def union(left: tuple[object, Address], right: tuple[object, Address]) -> None:
        left_root = find(left)
        right_root = find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    for node in nodes:
        nets_by_name = {local_net.name: local_net for local_net in node.nets}
        ports_by_path = {path: port for path, port in node.local_ports}
        for local_net in node.nets:
            if not local_net.endpoints:
                raise UnexpectedGraphError(
                    f"cannot flatten empty net {local_net.scoped_name!r}"
                )
            representative = local_net.endpoints[0].endpoint_key
            for port in local_net.endpoints[1:]:
                union(representative, port.endpoint_key)
        for path, net_name in node.port_bindings:
            public_port = ports_by_path.get(path)
            bound_net = nets_by_name.get(net_name)
            if public_port is None or bound_net is None or not bound_net.endpoints:
                raise UnexpectedGraphError(
                    f"block binding at {format_address(node.path)} "
                    f"path {format_address(path)} cannot be resolved"
                )
            union(public_port.endpoint_key, bound_net.endpoints[0].endpoint_key)

    key_by_instance: dict[tuple[object, Address], Port] = {}
    for node in nodes:
        for _path, port in node.local_ports:
            key_by_instance[port.endpoint_key] = port
        for local_net in node.nets:
            for port in local_net.endpoints:
                key_by_instance[port.endpoint_key] = port
        for port in node.opens:
            key_by_instance[port.endpoint_key] = port

    grouped: dict[tuple[object, Address], list[Port]] = {}
    order: list[tuple[object, Address]] = []
    for key in all_keys:
        root_key = find(key)
        if root_key not in grouped:
            grouped[root_key] = []
            order.append(root_key)
        endpoint_port = key_by_instance.get(key)
        if endpoint_port is not None:
            grouped[root_key].append(endpoint_port)
    result: list[EffectiveNet] = []
    for root_key in order:
        endpoints = sorted(
            grouped[root_key], key=lambda port: (port.render(), port.role)
        )
        result.append(EffectiveNet(endpoints=tuple(endpoints)))
    return tuple(result)


def effective_net_of(
    groups: tuple[EffectiveNet, ...], port: Port
) -> EffectiveNet:
    for group in groups:
        if group.contains(port):
            return group
    raise KeyError(f"port {port.render()} not present in flattening")


def same_effective_net(
    groups: tuple[EffectiveNet, ...], left: Port, right: Port
) -> bool:
    return left.endpoint_key == right.endpoint_key or effective_net_of(
        groups, left
    ).contains(right)


def connectivity_has_cycle(root: OccurrenceNode) -> bool:
    """Detect a cycle in the flattened graph of leaf components and nets.

    Each leaf occurrence is a component node; each flattened effective net is
    a net node; every terminal of a leaf occurrence connects the component to
    its effective net.  Parallel connections or feedback rings make the
    bipartite graph cyclic.  The root occurrence is the circuit boundary and
    composite occurrences are hierarchy containers, so only leaf occurrences
    are component nodes.
    """
    groups = flatten_connectivity(root)
    group_index: dict[tuple[object, Address], int] = {}
    for index, group in enumerate(groups):
        for endpoint in group.endpoints:
            group_index[endpoint.endpoint_key] = index

    parent: dict[tuple[str, int], tuple[str, int]] = {}

    def find(node: tuple[str, int]) -> tuple[str, int]:
        root_node = node
        while parent[root_node] != root_node:
            root_node = parent[root_node]
        while parent[node] != root_node:
            nxt = parent[node]
            parent[node] = root_node
            node = nxt
        return root_node

    def add(node: tuple[str, int]) -> None:
        parent.setdefault(node, node)

    for occurrence_index, node in enumerate(root.walk()):
        if node is root:
            continue
        is_leaf = not node.children and not node.nets and not node.port_bindings
        if not is_leaf:
            continue
        component = ("occ", occurrence_index)
        add(component)
        for _path, port in node.local_ports:
            group_id = group_index.get(port.endpoint_key)
            if group_id is None:
                raise UnexpectedGraphError(
                    f"leaf endpoint {port.render()} missing from flattening"
                )
            net_node = ("net", group_id)
            add(net_node)
            comp_root = find(component)
            net_root = find(net_node)
            if comp_root == net_root:
                return True
            parent[net_root] = comp_root
    return False
