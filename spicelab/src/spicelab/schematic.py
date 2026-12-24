"""Project materialized circuits into read-only schematic topology."""

from circuit import Block, BlockInstance, Port, Reified
from spicelab.domain.schematic.graph import (
    BoundaryTerminal,
    Endpoint,
    InterfacePath,
    LocalNet,
    NetRef,
    Occurrence,
    SchematicGraph,
    Sheet,
    SheetLink,
    TerminalRef,
)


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
