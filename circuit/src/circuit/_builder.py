"""Scoped construction and immediate-child registration."""

from __future__ import annotations

from dataclasses import fields, is_dataclass
from types import TracebackType
from typing import Literal, Self

from ._core import (
    Allocation,
    Connectable,
    Definition,
    EndpointAllocation,
    Reified,
    capture_allocations,
    validate_occurrence_name,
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


class BlockBuilder:
    """A one-shot context owning freshly registered immediate occurrences."""

    def __init__(self) -> None:
        self._state: Literal["created", "active", "closed"] = "created"
        self._instantiating = False
        self._occurrences: dict[str, Allocation] = {}
        self._endpoints: dict[object, EndpointAllocation] = {}
        self._occurrence_identities: set[object] = set()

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
            validate_occurrence_name(name)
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
