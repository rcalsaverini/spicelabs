"""Physical DUT identities, logical connectivity, and external interfaces."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class SimulationRole(StrEnum):
    """Simulation purposes of bench fixtures and behavioral DUT substitutes."""

    STIMULUS = "stimulus"
    IDEAL_SOURCE = "ideal_source"
    INSTRUMENT = "instrument"
    EXTERNAL_LOAD = "external_load"
    FIXTURE = "fixture"
    BEHAVIORAL = "behavioral"


class InterfaceKind(StrEnum):
    POWER = "power"
    GROUND = "ground"
    INPUT = "input"
    OUTPUT = "output"
    BIDIRECTIONAL = "bidirectional"


@dataclass(frozen=True)
class ExternalTerminal:
    name: str
    net: str
    kind: InterfaceKind


@dataclass(frozen=True)
class Component:
    ref: str
    catalog_key: str
    category: str
    terminals: dict[str, str | None]
    value: str = ""
    model: str = ""


@dataclass(frozen=True)
class Netlist:
    name: str
    components: tuple[Component, ...]
    interfaces: tuple[ExternalTerminal, ...] = field(default_factory=tuple)
