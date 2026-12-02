"""Extract a neutral netlist from a SKiDL bench."""

from __future__ import annotations

import builtins
import re
from pathlib import Path
from typing import Any

from spicelab.adapters.inspice_simulator import _build_pyspice_circuit
from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.domain.netlist import Component, Netlist
from spicelab.ports import Bench

_TWO_LEAD_PIN = {"p": "1", "n": "2", "+": "1", "-": "2", "plus": "1", "minus": "2"}

_PREFIX_KIND = {
    "R": "resistor",
    "C": "capacitor",
    "L": "inductor",
    "D": "diode",
    "Q": "transistor",
    "M": "mosfet",
    "X": "ic",
    "U": "ic",
}


def _net_name(net) -> str | None:
    if net is None:
        return None
    name = getattr(net, "name", str(net))
    if name in ("0", "GND", "gnd"):
        return "GND"
    return re.sub(r"\W", "_", name)


class SkidlNetlistReader:
    def __init__(self, catalog: PartsCatalog) -> None:
        self.catalog = catalog

    def read(self, bench: Bench, *, models_dir: Path, bench_params: dict[str, Any]) -> Netlist:
        _build_pyspice_circuit(bench, bench_params)
        circuit = builtins.default_circuit
        netlist = Netlist(name=getattr(bench, "__name__", "bench"))
        for part in circuit.parts:
            ref = part.ref or part.name
            prefix = re.sub(r"\d+", "", ref)[:1].upper()
            if prefix in ("V", "I"):
                for pin in part.pins:
                    net = pin.net
                    if net is not None and prefix == "V":
                        netlist.supplies[_net_name(net) or ref] = ref
                continue
            kind = _PREFIX_KIND.get(prefix, "generic")
            model = getattr(getattr(part, "model", None), "name", "") or getattr(part, "name", "")
            value = str(getattr(part, "value", "") or "")
            meta = self.catalog.lookup(model or value)
            pins: dict[str, str | None] = {}
            for pin in part.pins:
                label = pin.name
                if kind in ("resistor", "capacitor", "inductor", "diode", "led", "generic"):
                    label = _TWO_LEAD_PIN.get(label, label)
                pins[label] = _net_name(pin.net)
            comp = Component(
                ref=ref,
                kind=kind if meta is None else meta.get("kind", kind),
                value=value,
                model=model,
                package=meta.get("package", "") if meta else "",
                pins=pins,
                pin_labels=meta.get("pin_labels", {}) if meta else {},
            )
            netlist.components.append(comp)
        return netlist
