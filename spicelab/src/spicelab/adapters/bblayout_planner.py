"""Map :class:`~spicelab.domain.netlist.Netlist` to bblayout."""

from __future__ import annotations

import json

import bblayout
from bblayout.footprints import TwoLead

from spicelab.domain.netlist import Netlist
from spicelab.domain.results import BreadboardPlan

_TWO_LEAD_KINDS = {"axial_resistor": "resistor", "nonpolar_capacitor": "capacitor"}


class BblayoutPlanner:
    def plan(self, netlist: Netlist, *, board: str) -> BreadboardPlan:
        schematic = bblayout.Schematic(name=netlist.name)
        for comp in netlist.components:
            kind = _TWO_LEAD_KINDS.get(comp.category)
            if kind is None or comp.terminals.keys() != {"1", "2"}:
                raise ValueError(
                    f"{comp.ref}: the current planner supports only two-lead R/C parts"
                )
            schematic.add(
                bblayout.Component(
                    ref=comp.ref,
                    footprint=TwoLead(),
                    pins=comp.terminals,
                    kind=kind,
                    value=comp.value,
                    part=comp.catalog_key,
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
