"""Read-only topology for schematic sheets."""

from dataclasses import dataclass, field

type OccurrencePath = tuple[str, ...]
type InterfacePath = tuple[str | int, ...]


@dataclass(frozen=True, slots=True)
class TerminalRef:
    occurrence: OccurrencePath
    interface: InterfacePath
    _projection: object = field(repr=False)


@dataclass(frozen=True, slots=True)
class BoundaryTerminal:
    occurrence: OccurrencePath
    interface: InterfacePath
    _projection: object = field(repr=False)


type Endpoint = TerminalRef | BoundaryTerminal


@dataclass(frozen=True, slots=True)
class NetRef:
    scope: OccurrencePath
    name: str
    _projection: object = field(repr=False)


@dataclass(frozen=True, slots=True)
class LocalNet:
    ref: NetRef
    endpoints: tuple[Endpoint, ...]


@dataclass(frozen=True, slots=True)
class Occurrence:
    path: OccurrencePath
    terminals: tuple[TerminalRef, ...]
    definition: object
    composite: bool


@dataclass(frozen=True, slots=True)
class Sheet:
    path: OccurrencePath
    children: tuple[Occurrence, ...]
    boundary: tuple[BoundaryTerminal, ...]
    nets: tuple[LocalNet, ...]
    opens: tuple[TerminalRef, ...]


@dataclass(frozen=True, slots=True)
class SheetLink:
    parent: TerminalRef
    child: BoundaryTerminal


@dataclass(frozen=True, slots=True)
class SchematicGraph:
    sheets: tuple[Sheet, ...]
    links: tuple[SheetLink, ...]

    @property
    def root(self) -> Sheet:
        return self.sheets[0]
