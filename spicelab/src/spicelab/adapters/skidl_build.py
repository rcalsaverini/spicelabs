"""SKiDL construction shared by simulation and netlist inspection."""

from __future__ import annotations

import builtins
import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from skidl import Circuit, Group, Net, utilities
from skidl.tools.spice import node

from spicelab.adapters.ngspice_env import ensure_spice_sandbox_env
from spicelab.ports import Bench


def build_circuit(bench: Bench, bench_params: dict[str, Any]) -> Circuit:
    """Build a bench in a fresh SKiDL circuit and restore the caller's context."""
    ensure_spice_sandbox_env()
    # SKiDL 3 replaces the process-wide name caches when constructing any
    # Circuit. Keep the caller's caches so resuming its circuit cannot reuse
    # an existing automatic reference or net name.
    names, counts = utilities.name_heap, utilities.prefix_counts
    try:
        with Circuit(no_files=True) as circuit:
            bench(**bench_params)
            circuit.merge_net_names()
            _validate_spice_nodes(circuit)
        return circuit
    finally:
        utilities.name_heap, utilities.prefix_counts = names, counts


def _validate_spice_nodes(circuit: Circuit) -> None:
    """Reject distinct electrical nets that SPICE would treat as one node."""
    names: dict[str, str] = {}
    visited: set[int] = set()
    for net in circuit.nets:
        if id(net) in visited:
            continue
        visited.update(id(segment) for segment in net.nets)
        spice_name = node(net).lower()
        if spice_name in names:
            raise ValueError(
                f"Distinct nets {names[spice_name]!r} and {net.name!r} both map to "
                f"SPICE node {spice_name!r}. Rename one net or explicitly connect them."
            )
        names[spice_name] = net.name


def _segment(name: str) -> str:
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name) or "__" in name:
        raise ValueError(f"Invalid block identity segment {name!r}")
    return name


@dataclass(frozen=True)
class BlockScope:
    """The name path SKiDL assigned to a block instance."""

    path: tuple[str, ...]
    _refs: set[str] = field(default_factory=set, init=False, repr=False, compare=False)
    _nets: set[str] = field(default_factory=set, init=False, repr=False, compare=False)

    def _reserve(self, role: str, kind: str, roles: set[str]) -> str:
        name = _segment(role)
        key = name.lower()
        if key in roles:
            raise ValueError(f"Duplicate local {kind} {role!r} in block {'.'.join(self.path)!r}")
        roles.add(key)
        return name

    def ref(self, local_ref: str) -> str:
        """Allocate a qualified reference while preserving its SPICE device prefix."""
        return "__".join((self._reserve(local_ref, "ref", self._refs), *self.path))

    def net(self, local_name: str) -> Net:
        """Create a private net with a SPICE-safe name derived from the instance path."""
        return Net("__".join((*self.path, self._reserve(local_name, "net", self._nets))))


@contextmanager
def circuit_block(name: str | None = None, *, default: str = "block") -> Iterator[BlockScope]:
    """Group SKiDL parts and nets under a named or automatically numbered instance."""
    circuit = builtins.default_circuit
    parent = circuit.active_node
    sibling_names = {sibling.tag_or_name.lower() for sibling in parent.children}
    if name is not None and _segment(name).lower() in sibling_names:
        raise ValueError(f"Duplicate block name {name!r} within its parent")
    with Group(_segment(default), tag=name) as group:
        if group.tag_or_name.lower() in sibling_names:
            raise ValueError(f"Duplicate block name {group.tag_or_name!r} within its parent")
        path = tuple(_segment(segment) for segment in group.hiertuple if segment)
        yield BlockScope(path)
