"""Project materialized circuits into read-only schematic topology."""

from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path

from circuit import Block, BlockInstance, Port, Reified
from spicelab.adapters.schematic.bundle import save_bundle
from spicelab.adapters.schematic.catalog import resolve_symbol
from spicelab.adapters.schematic.svg import render_svg, save_svg
from spicelab.app.schematic_placement import LayoutConstraints
from spicelab.app.schematic_placement import place as place_sheet
from spicelab.domain.schematic.document import (
    BoundaryPlacement,
    ExplicitLayout,
    InvalidLayoutConstraintError,
    SchematicDocument,
    SchematicValidationError,
    SheetGeometry,
)
from spicelab.domain.schematic.geometry import (
    Bounds,
    Direction,
    Placement,
    Point,
    Rotation,
    WireSegment,
)
from spicelab.domain.schematic.graph import (
    BoundaryTerminal,
    Endpoint,
    InterfacePath,
    LocalNet,
    NetRef,
    Occurrence,
    OccurrencePath,
    SchematicGraph,
    Sheet,
    SheetLink,
    TerminalRef,
)
from spicelab.domain.schematic.routing import LayoutFailure, RoutingConfig, route_sheet
from spicelab.domain.schematic.symbols import UnsupportedSymbolError
from spicelab.domain.schematic.validation import validate_document

__all__ = [
    "BoundaryPlacement",
    "Bounds",
    "Direction",
    "ExplicitLayout",
    "HierarchyMode",
    "InvalidLayoutConstraintError",
    "LayoutConstraints",
    "LayoutFailure",
    "RoutingConfig",
    "Placement",
    "Point",
    "Rotation",
    "SchematicDocument",
    "SchematicResult",
    "SchematicValidationError",
    "UnsupportedSymbolError",
    "WireSegment",
    "build_document",
    "draw",
    "place",
    "project",
    "render_svg",
    "route",
    "save_svg",
    "validate_document",
]


def project[P](root: BlockInstance[P]) -> SchematicGraph:
    """Preserve each sheet's local wiring and link its public interface to its parent."""
    if not isinstance(root.definition, Block):
        raise TypeError("Schematic projection requires a materialized block")
    projection = object()
    sheets: list[Sheet] = []
    links: list[SheetLink] = []
    pending: list[tuple[Reified[object, object], tuple[TerminalRef, ...]]] = [(root, ())]
    while pending:
        block, parent_terminals = pending.pop()
        boundary = tuple(
            BoundaryTerminal(block.path, path, projection) for path, _ in block.local_ports
        )
        if parent_terminals:
            links.extend(
                SheetLink(parent, child)
                for parent, child in zip(parent_terminals, boundary, strict=True)
            )

        children: list[Occurrence] = []
        descendants: list[tuple[Reified[object, object], tuple[TerminalRef, ...]]] = []
        terminals: dict[Port, TerminalRef] = {}
        for child in block.children:
            refs = tuple(TerminalRef(child.path, path, projection) for path, _ in child.local_ports)
            for (_, port), ref in zip(child.local_ports, refs, strict=True):
                if port in terminals:
                    raise ValueError(f"{block.path!r}: duplicate endpoint {port.address!r}")
                terminals[port] = ref
            composite = isinstance(child.definition, Block)
            children.append(Occurrence(child.path, refs, child.definition, composite))
            if composite:
                descendants.append((child, refs))

        bindings: dict[InterfacePath, str] = dict(block.port_bindings)
        net_names = {net.name for net in block.nets}
        if (
            len(net_names) != len(block.nets)
            or len(boundary) != len(bindings)
            or len(bindings) != len(block.port_bindings)
            or {terminal.interface for terminal in boundary} != bindings.keys()
            or not set(bindings.values()) <= net_names
        ):
            raise ValueError(f"{block.path!r}: invalid local nets or public bindings")

        boundary_by_net: dict[str, list[Endpoint]] = {name: [] for name in net_names}
        for terminal in boundary:
            boundary_by_net[bindings[terminal.interface]].append(terminal)

        assigned: set[Port] = set()

        def resolve(port: Port) -> TerminalRef:
            if port not in terminals or port in assigned:
                raise ValueError(f"{block.path!r}: unknown or repeated endpoint {port.address!r}")
            assigned.add(port)
            return terminals[port]

        nets = tuple(
            LocalNet(
                NetRef(block.path, net.name, projection),
                (*map(resolve, net.endpoints), *boundary_by_net[net.name]),
            )
            for net in block.nets
        )
        opens = tuple(map(resolve, block.opens))
        if assigned != terminals.keys():
            raise ValueError(f"{block.path!r}: unassigned local endpoints")
        sheets.append(Sheet(block.path, tuple(children), boundary, nets, opens))
        pending.extend(reversed(descendants))

    return SchematicGraph(tuple(sheets), tuple(links))


def build_document(
    graph: SchematicGraph, layout: ExplicitLayout, *, sheet: OccurrencePath | None = None
) -> SchematicDocument:
    """Place one sheet and validate its manually supplied orthogonal wiring."""
    source, geometry = _position_sheet(graph, layout, sheet)
    return validate_document(source, geometry)


def _position_sheet(
    graph: SchematicGraph, layout: ExplicitLayout, sheet: OccurrencePath | None
) -> tuple[Sheet, SheetGeometry]:
    source = graph.root
    if sheet is not None:
        match = next((item for item in graph.sheets if item.path == sheet), None)
        if match is None:
            raise InvalidLayoutConstraintError(f"Unknown sheet {sheet!r}")
        source = match
    if layout.placements.keys() != {child.path for child in source.children}:
        raise InvalidLayoutConstraintError("Placements must name each visible occurrence exactly")
    if layout.boundary_positions.keys() != set(source.boundary):
        raise InvalidLayoutConstraintError("Boundary placements must cover this sheet exactly")
    try:
        symbols = tuple(
            resolve_symbol(child).place(layout.placements[child.path]) for child in source.children
        )
    except UnsupportedSymbolError:
        raise
    except ValueError as error:
        raise InvalidLayoutConstraintError(str(error)) from error
    return (
        source,
        SheetGeometry(
            source.path,
            symbols,
            tuple((ref, layout.boundary_positions[ref]) for ref in source.boundary),
            tuple(layout.wires),
            frozenset(layout.junctions),
            (),
            (),
            crossings=frozenset(layout.crossings),
            clearance=layout.clearance,
            label_obstacles=tuple(layout.label_obstacles),
        ),
    )


def route(
    graph: SchematicGraph,
    layout: ExplicitLayout,
    *,
    config: RoutingConfig = RoutingConfig(),
    sheet: OccurrencePath | None = None,
) -> SchematicDocument:
    """Route and validate a sheet whose symbol and boundary placements are fixed."""
    source, geometry = _position_sheet(graph, layout, sheet)
    if geometry.wires or geometry.junctions or geometry.crossings:
        raise InvalidLayoutConstraintError("Automatic routing requires placements without wires")
    return validate_document(source, route_sheet(source, geometry, config))


def place(sheet: Sheet, constraints: LayoutConstraints, *, spacing: int = 20) -> ExplicitLayout:
    """Choose placements for the supported subset or honor explicit positions."""
    return place_sheet(
        sheet,
        constraints,
        {child.path: resolve_symbol(child) for child in sheet.children},
        spacing=spacing,
    )


class HierarchyMode(Enum):
    ROOT_ONLY = "root-only"
    SHEETS = "sheets"


@dataclass(frozen=True, slots=True)
class SchematicResult:
    documents: tuple[SchematicDocument, ...]
    links: tuple[SheetLink, ...] = ()

    @property
    def document(self) -> SchematicDocument:
        return self._select(None)

    @property
    def svg(self) -> str:
        return self.render()

    def render(self, *, sheet: OccurrencePath | None = None) -> str:
        return render_svg(self._select(sheet))

    def save(self, path: str | Path, *, sheet: OccurrencePath | None = None) -> None:
        save_svg(self._select(sheet), path)

    def save_bundle(self, directory: str | Path) -> None:
        save_bundle(self.documents, self.links, directory)

    def _select(self, sheet: OccurrencePath | None) -> SchematicDocument:
        if sheet is None:
            if len(self.documents) != 1:
                raise InvalidLayoutConstraintError("Select a sheet or save the complete bundle")
            return self.documents[0]
        for document in self.documents:
            if document.geometry.path == sheet:
                return document
        raise InvalidLayoutConstraintError(f"Unknown sheet {sheet!r}")


def draw[P](
    root: BlockInstance[P],
    *,
    constraints: LayoutConstraints | None = None,
    hierarchy: HierarchyMode = HierarchyMode.ROOT_ONLY,
    max_sheets: int | None = None,
) -> SchematicResult:
    """Project, place and route the requested sheets of a materialized circuit."""
    graph = project(root)
    options = constraints if constraints is not None else LayoutConstraints()
    if not isinstance(hierarchy, HierarchyMode):
        raise InvalidLayoutConstraintError("Unknown hierarchy mode")
    sheets = graph.sheets if hierarchy is HierarchyMode.SHEETS else (graph.root,)
    if max_sheets is not None:
        if type(max_sheets) is not int or max_sheets < 1:
            raise InvalidLayoutConstraintError("Sheet budget must be a positive integer")
        if len(sheets) > max_sheets:
            raise LayoutFailure(
                "hierarchy", graph.root.path, "sheet budget exceeded", exhausted=True
            )
    paths = {child.path for sheet in sheets for child in sheet.children}
    boundary_keys = {(ref.occurrence, ref.interface) for sheet in sheets for ref in sheet.boundary}
    if not options.placements.keys() <= paths:
        raise InvalidLayoutConstraintError("unknown occurrence in layout placements")
    if not options.label_obstacles.keys() <= {sheet.path for sheet in sheets}:
        raise InvalidLayoutConstraintError("Unknown sheet for label obstacles")
    if not options.boundary_positions.keys() <= boundary_keys:
        raise InvalidLayoutConstraintError("Unknown boundary in layout placements")
    documents = []
    for sheet in sheets:
        scoped = replace(
            options,
            placements={
                child.path: options.placements[child.path]
                for child in sheet.children
                if child.path in options.placements
            },
            label_obstacles={sheet.path: options.label_obstacles.get(sheet.path, ())},
            boundary_positions={
                key: value
                for key, value in options.boundary_positions.items()
                if key[0] == sheet.path
            },
        )
        documents.append(_draw_sheet(graph, sheet, scoped))
    return SchematicResult(
        tuple(documents), graph.links if hierarchy is HierarchyMode.SHEETS else ()
    )


def _draw_sheet(
    graph: SchematicGraph, sheet: Sheet, options: LayoutConstraints
) -> SchematicDocument:
    first = place(sheet, options)
    try:
        return route(graph, first, config=options.routing, sheet=sheet.path)
    except LayoutFailure as failure:
        if not failure.exhausted or len(options.placements) == len(sheet.children):
            raise
        retry = place(sheet, options, spacing=28)
        return route(graph, retry, config=options.routing, sheet=sheet.path)
