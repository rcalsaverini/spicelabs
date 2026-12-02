"""Map :class:`~spicelab.domain.netlist.Netlist` to bblayout."""

from __future__ import annotations

import json

import bblayout
from bblayout.footprints import DIP, Inline, TwoLead

from spicelab.domain.netlist import Component, Netlist
from spicelab.domain.results import BreadboardPlan


def _footprint_for(comp: Component):
    pins = list(comp.pins.keys())
    if comp.package in ("TO-92", "TO92"):
        return Inline(rows=1, cols=3, pin_labels=comp.pin_labels or None)
    if comp.kind in ("resistor", "capacitor", "inductor", "diode", "led"):
        return TwoLead()
    if comp.package.startswith("DIP"):
        count = len(pins)
        return DIP(pins=count)
    if len(pins) <= 2:
        return TwoLead()
    return Inline(rows=1, cols=max(len(pins), 3))


class BblayoutPlanner:
    def plan(self, netlist: Netlist, *, board: str) -> BreadboardPlan:
        schematic = bblayout.Schematic(name=netlist.name)
        for comp in netlist.components:
            fp = _footprint_for(comp)
            schematic.add(
                bblayout.Component(
                    ref=comp.ref,
                    footprint=fp,
                    pins=comp.pins,
                    kind=comp.kind,
                    value=comp.value,
                    part=comp.model or comp.kind,
                    pin_labels=comp.pin_labels,
                )
            )
        layout = bblayout.auto_layout(schematic, board or "half")
        report = bblayout.verify_layout(layout)
        svg = layout.to_svg() if hasattr(layout, "to_svg") else ""
        ascii_map = layout.ascii() if hasattr(layout, "ascii") else str(layout)
        steps = []
        if hasattr(layout, "instructions"):
            steps = [line for line in layout.instructions().splitlines() if line.strip()]
        issues = [str(i) for i in getattr(report, "issues", []) or []]
        payload = layout.to_dict() if hasattr(layout, "to_dict") else {}
        return BreadboardPlan(
            schematic_name=netlist.name,
            svg=svg,
            ascii_map=ascii_map,
            build_steps=steps,
            issues=issues,
            layout_json=json.loads(json.dumps(payload, default=str)),
        )
