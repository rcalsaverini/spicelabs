"""SKiDL annotations for the physical DUT and its simulation bench."""

from __future__ import annotations

import builtins
from dataclasses import dataclass

from skidl import Net, Part
from skidl.net import NCNet
from skidl.tools.spice import node

from spicelab.adapters.skidl_build import validate_spice_nodes
from spicelab.domain.netlist import ExternalTerminal, InterfaceKind, SimulationRole
from spicelab.domain.parts import identifier


@dataclass(frozen=True)
class DeclaredPart:
    ref: str
    catalog_key: str
    primitive: str | None
    value: str
    model: str
    # SKiDL pin number, pin name, and net at the DUT boundary.
    pins: tuple[tuple[str, str, str | None], ...]
    terminal_pins: dict[str, str]

    def validate_current(self, part: Part) -> None:
        for attribute, actual in _part_attributes(part).items():
            expected = getattr(self, attribute)
            if actual != expected:
                raise ValueError(
                    f"{self.ref}: physical component {attribute} changed after declaring the DUT "
                    f"({expected!r} to {actual!r})"
                )


def _part_attributes(part: Part) -> dict[str, str]:
    value = getattr(part, "value", None)
    model = getattr(part, "model", None)
    model_name = getattr(model, "name", model)
    return {
        "ref": part.ref,
        "value": "" if value is None else str(value),
        "model": "" if model_name is None else str(model_name),
    }


@dataclass(frozen=True)
class DutDeclaration:
    name: str
    parts: dict[Part, DeclaredPart]
    interfaces: tuple[ExternalTerminal, ...]


def physical_part(
    part: Part, catalog_key: str, *, terminal_pins: dict[str, str] | None = None
) -> Part:
    """Declare a DUT part and optionally map logical terminal IDs to SKiDL pin numbers."""
    if not identifier(catalog_key):
        raise ValueError("A physical part requires a catalog key")
    _annotate(part, (catalog_key.casefold(), dict(terminal_pins or {})))
    return part


def simulation_part(part: Part, role: SimulationRole) -> Part:
    """Declare the purpose of a simulation-only bench element."""
    _annotate(part, SimulationRole(role))
    return part


def _annotate(part: Part, role: SimulationRole | tuple[str, dict[str, str]]) -> None:
    if hasattr(part, "spicelab_dut_role"):
        raise ValueError(f"Part {part.ref!r} already has a DUT or simulation role")
    part.spicelab_dut_role = role


def _connected_net_name(net: Net | None) -> str | None:
    return None if net is None or isinstance(net, NCNet) else node(net).lower()


def declare_dut(name: str, *, interfaces: dict[str, tuple[Net, InterfaceKind]]) -> None:
    """Record physical connectivity before connecting the simulation fixtures."""
    circuit = builtins.default_circuit
    if not identifier(name) or hasattr(circuit, "spicelab_dut"):
        raise ValueError("A build requires a single DUT declaration with a nonempty name")

    circuit.merge_net_names()
    validate_spice_nodes(circuit)
    external = []
    seen = set()
    for label, (net, kind) in interfaces.items():
        if not identifier(label) or label.casefold() in seen:
            raise ValueError(f"Invalid or duplicate external terminal {label!r}")
        seen.add(label.casefold())
        if not isinstance(net, Net) or isinstance(net, NCNet) or net.circuit is not circuit:
            raise ValueError(f"External terminal {label!r} needs a net in the current DUT build")
        external.append(ExternalTerminal(label, node(net).lower(), InterfaceKind(kind)))

    physical_parts = {}
    for part in circuit.parts:
        role = getattr(part, "spicelab_dut_role", None)
        if not isinstance(role, tuple):
            raise ValueError(f"{part.ref}: declare the physical DUT before adding bench fixtures")
        key, terminal_pins = role
        physical_parts[part] = DeclaredPart(
            catalog_key=key,
            primitive=getattr(part, "pyspice", {}).get("name"),
            pins=tuple(
                (str(pin.num), str(pin.name), _connected_net_name(pin.net)) for pin in part.pins
            ),
            terminal_pins=terminal_pins,
            **_part_attributes(part),
        )
    circuit.spicelab_dut = DutDeclaration(
        name, physical_parts, tuple(sorted(external, key=lambda terminal: terminal.name.casefold()))
    )
