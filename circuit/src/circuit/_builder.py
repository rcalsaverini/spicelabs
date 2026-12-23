"""Scoped construction, immediate-child registration and local wiring."""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
from types import TracebackType
from typing import Literal, Self

from ._core import (
    Address,
    Allocation,
    Connectable,
    Definition,
    EndpointAllocation,
    Net,
    Port,
    Reified,
    allocate_export,
    allocate_net,
    capture_allocations,
    validate_local_name,
)


def validate_allocation(name: str, candidate: object, allocations: list[Allocation]) -> Allocation:
    if not isinstance(candidate, Reified):
        raise TypeError(f"{name}: unsupported occurrence result")
    record = next((record for record in allocations if record.occurrence is candidate), None)
    if record is None:
        raise ValueError(f"{name}: occurrence has no trusted allocation in this invocation")
    occurrence = record.occurrence
    if (
        occurrence.name != name
        or record.name != name
        or occurrence.path != (name,)
        or occurrence.path != record.path
        or occurrence.identity is not record.identity
        or occurrence.definition is not record.definition
        or occurrence.ports is not record.interface
        or type(occurrence.ports) is not record.interface_type
    ):
        raise ValueError(f"{name}: occurrence disagrees with its trusted allocation")

    interface = record.interface
    if not is_dataclass(interface) or isinstance(interface, type):
        raise ValueError(f"{name}: unsupported primitive interface")
    expected = record.endpoints
    declared = fields(interface)
    if len(declared) != len(expected):
        raise ValueError(f"{name}: interface cardinality disagrees with allocation")
    inspection = occurrence.local_ports
    if type(inspection) is not tuple or len(inspection) != len(expected):
        raise ValueError(f"{name}: local port inspection disagrees with allocation")

    identities: set[object] = set()
    for field, entry, pair in zip(declared, expected, inspection, strict=True):
        port = entry.port
        if (
            type(pair) is not tuple
            or len(pair) != 2
            or pair[0] != entry.path
            or pair[1] is not port
            or entry.path != (field.name,)
            or getattr(interface, field.name, None) is not port
            or port.identity is not entry.identity
            or port.address != entry.address
            or entry.address != (name, *entry.path)
            or entry.identity in identities
        ):
            raise ValueError(f"{name}: invalid endpoint correspondence for {field.name}")
        identities.add(entry.identity)
    return record


@dataclass(frozen=True, slots=True)
class NetRegistration:
    net: Net
    identity: object
    endpoints: tuple[Port, ...]


@dataclass(frozen=True, slots=True)
class ExportBinding:
    port: Port
    identity: object
    address: Address
    net: Net


class BlockBuilder:
    """A one-shot context owning freshly registered immediate occurrences."""

    def __init__(self) -> None:
        self._state: Literal["created", "active", "closed"] = "created"
        self._instantiating = False
        self._occurrences: dict[str, Allocation] = {}
        self._endpoints: dict[object, EndpointAllocation] = {}
        self._occurrence_identities: set[object] = set()
        self._nets: dict[str, NetRegistration] = {}
        # None denotes an explicitly open endpoint; an absent key is unassigned.
        self._assignments: dict[object, Net | None] = {}
        self._exports: dict[object, ExportBinding] = {}

    def __enter__(self) -> Self:
        if self._state != "created":
            raise RuntimeError("Only a new BlockBuilder can be entered")
        self._state = "active"
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._require_active()
        self._occurrences.clear()
        self._endpoints.clear()
        self._occurrence_identities.clear()
        self._nets.clear()
        self._assignments.clear()
        self._exports.clear()
        self._state = "closed"

    def _require_active(self) -> None:
        if self._state != "active":
            raise RuntimeError("BlockBuilder requires an active context")
        if self._instantiating:
            raise RuntimeError("Reentrant BlockBuilder construction is unsupported")

    def instantiate[I: Connectable[object]](self, name: str, definition: Definition[I]) -> I:
        """Register one fresh occurrence while preserving the definition's result type."""
        self._require_active()
        self._instantiating = True
        try:
            validate_local_name(name, "occurrence")
            if name in self._occurrences:
                raise ValueError(f"Duplicate occurrence name {name!r}")
            try:
                hook = definition.instantiate
            except AttributeError as error:
                raise TypeError(
                    f"{name}: definition requires a callable instantiate hook"
                ) from error
            if not callable(hook):
                raise TypeError(f"{name}: definition requires a callable instantiate hook")
            with capture_allocations() as frame:
                candidate = hook(name)
            record = validate_allocation(name, candidate, frame.allocations)
            if record.identity in self._occurrence_identities:
                raise ValueError(f"{name}: occurrence identity is already registered")
            if any(entry.identity in self._endpoints for entry in record.endpoints):
                raise ValueError(f"{name}: endpoint identity is already registered")

            self._occurrences[name] = record
            self._occurrence_identities.add(record.identity)
            self._endpoints.update((entry.identity, entry) for entry in record.endpoints)
            return candidate
        finally:
            self._instantiating = False

    def _available_endpoint(self, endpoint: object, operation: str) -> EndpointAllocation:
        if not isinstance(endpoint, Port):
            raise TypeError(f"{operation}: expected a Port endpoint")
        identity: object = getattr(endpoint, "identity", None)
        address: object = getattr(endpoint, "address", None)
        record = self._endpoints.get(identity) if type(identity) is object else None
        if (
            record is None
            or record.port is not endpoint
            or type(address) is not tuple
            or address != record.address
        ):
            raise ValueError(f"{operation}: endpoint {address!r} is not locally owned")
        if identity in self._assignments:
            assignment = self._assignments[identity]
            status = "explicitly open" if assignment is None else f"assigned to {assignment.name!r}"
            raise ValueError(f"{operation}: endpoint {record.address!r} is already {status}")
        return record

    def net(self, name: str, *endpoints: Port) -> Net:
        """Declare a disjoint, nonempty junction of immediate local endpoints."""
        self._require_active()
        validate_local_name(name, "net")
        if name in self._nets:
            raise ValueError(f"Duplicate net name {name!r}")
        if not endpoints:
            raise ValueError(f"{name}: net must have at least one endpoint")

        identities: set[object] = set()
        for endpoint in endpoints:
            record = self._available_endpoint(endpoint, f"net {name!r}")
            if record.identity in identities:
                raise ValueError(f"{name}: repeated endpoint {record.address!r}")
            identities.add(record.identity)

        net = allocate_net(name, endpoints)
        self._nets[name] = NetRegistration(net, net.identity, endpoints)
        self._assignments.update((identity, net) for identity in identities)
        return net

    def no_connect(self, endpoint: Port) -> None:
        """Mark an unassigned immediate local endpoint as intentionally open."""
        self._require_active()
        record = self._available_endpoint(endpoint, "no_connect")
        self._assignments[record.identity] = None

    def expose(self, net: Net) -> Port:
        """Allocate a new declaration-side interface binding to a local net."""
        self._require_active()
        record = self._local_net(net)
        port = allocate_export(record.net, len(self._exports))
        self._exports[port.identity] = ExportBinding(port, port.identity, port.address, record.net)
        return port

    def _local_net(self, net: object) -> NetRegistration:
        if not isinstance(net, Net):
            raise TypeError("expose: expected a Net")
        name: object = getattr(net, "name", None)
        record = self._nets.get(name) if isinstance(name, str) else None
        if (
            record is None
            or record.net is not net
            or record.identity is not getattr(net, "identity", None)
            or record.endpoints is not getattr(net, "endpoints", None)
        ):
            raise ValueError(f"expose: net {name!r} is not a valid local net")
        return record
