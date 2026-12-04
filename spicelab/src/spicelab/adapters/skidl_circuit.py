"""Translate a declared SKiDL DUT to a catalog-backed physical netlist."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.adapters.skidl_build import build_circuit
from spicelab.adapters.skidl_dut import DeclaredPart
from spicelab.domain.netlist import Component, Netlist, SimulationRole
from spicelab.ports import Bench

_PHYSICAL_PRIMITIVES = {"R", "C", "L", "D", "Q", "M", "J", "X"}
_PRIMITIVE_CATEGORIES = {
    "R": {"axial_resistor"},
    "C": {"nonpolar_capacitor", "electrolytic_capacitor"},
    "D": {"diode", "led"},
    "Q": {"bjt"},
}


def _logical_connections(part: DeclaredPart, terminals: list[str]) -> dict[str, str | None]:
    unknown_roles = part.terminal_pins.keys() - set(terminals)
    if unknown_roles:
        raise ValueError(f"{part.ref}: unknown logical terminal roles {sorted(unknown_roles)}")

    used = set()
    links = {}
    for role in terminals:
        explicit = part.terminal_pins.get(role)
        matches = [
            index
            for index, (number, name, _) in enumerate(part.pins)
            if (
                number == explicit
                if explicit is not None
                else role.casefold() in {number.casefold(), name.casefold()}
            )
        ]
        if len(matches) != 1 or matches[0] in used:
            raise ValueError(f"{part.ref}: ambiguous or missing SKiDL pin for terminal {role!r}")
        used.add(matches[0])
        links[role] = part.pins[matches[0]][2]

    for index, (number, _, net) in enumerate(part.pins):
        if index not in used and net is not None:
            raise ValueError(f"{part.ref}: connected SKiDL pin {number!r} has no logical terminal")
    return links


class SkidlNetlistReader:
    def __init__(self, catalog: PartsCatalog) -> None:
        self.catalog = catalog

    def read(self, bench: Bench, *, models_dir: Path, bench_params: dict[str, Any]) -> Netlist:
        circuit = build_circuit(bench, bench_params)
        declaration = getattr(circuit, "spicelab_dut", None)
        for part in circuit.parts:
            if getattr(part, "spicelab_dut_role", None) is SimulationRole.BEHAVIORAL:
                raise ValueError(
                    f"{part.ref}: behavioral model has no physical implementation in this DUT"
                )
        for part in circuit.parts:
            role = getattr(part, "spicelab_dut_role", None)
            if role is None:
                raise ValueError(f"{part.ref}: declare a physical or simulation-only role")
            if isinstance(role, tuple) and (declaration is None or part not in declaration.parts):
                raise ValueError(f"{part.ref}: include physical parts before declaring the DUT")
        if declaration is None or not declaration.parts:
            raise ValueError("Physical extraction requires a declared DUT with physical parts")
        if declaration.parts.keys() - set(circuit.parts):
            raise ValueError("A physical component was removed after declaring the DUT")
        for part, declared in declaration.parts.items():
            declared.validate_current(part)

        components = []
        seen = set()
        for part in sorted(declaration.parts.values(), key=lambda part: part.ref.casefold()):
            key = part.ref.casefold()
            if key in seen:
                raise ValueError(f"{part.ref}: duplicate physical component identity")
            seen.add(key)
            if part.primitive is not None and part.primitive not in _PHYSICAL_PRIMITIVES:
                raise ValueError(
                    f"{part.ref}: SPICE primitive {part.primitive!r} is simulation-only"
                )
            record = self.catalog.lookup(part.catalog_key)
            if record is None:
                raise ValueError(f"{part.ref}: unknown catalog key {part.catalog_key!r}")
            category = record["category"]
            categories = _PRIMITIVE_CATEGORIES.get(part.primitive)
            if categories is not None and category not in categories:
                raise ValueError(
                    f"{part.ref}: catalog category {category!r} conflicts with "
                    f"SPICE primitive {part.primitive!r}"
                )
            catalog_model = record.get("spice", {}).get("name")
            if part.model and catalog_model and part.model.casefold() != catalog_model.casefold():
                raise ValueError(
                    f"{part.ref}: SPICE model {part.model!r} conflicts with "
                    f"catalog model {catalog_model!r}"
                )
            components.append(
                Component(
                    ref=part.ref,
                    catalog_key=part.catalog_key,
                    category=category,
                    terminals=_logical_connections(part, record["terminals"]),
                    value=part.value,
                    model=part.model,
                )
            )

        return Netlist(declaration.name, tuple(components), declaration.interfaces)
