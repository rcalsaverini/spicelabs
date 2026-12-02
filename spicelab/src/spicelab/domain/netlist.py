"""Neutral physical view of a circuit for breadboard planning."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Component:
    ref: str
    kind: str
    value: str = ""
    model: str = ""
    package: str = ""
    pins: dict[str, str | None] = field(default_factory=dict)
    pin_labels: dict[str, str] = field(default_factory=dict)


@dataclass
class Netlist:
    name: str = "bench"
    components: list[Component] = field(default_factory=list)
    supplies: dict[str, str] = field(default_factory=dict)
