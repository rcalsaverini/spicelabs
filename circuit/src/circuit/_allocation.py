"""Validation of trusted occurrence allocation evidence and scoped inspection."""

from collections.abc import Callable

from ._core import (
    Address,
    Allocation,
    EndpointAllocation,
    NetAllocation,
    Port,
    Reified,
    allocate_occurrence,
    allocate_port,
    publish_allocation,
    validate_local_name,
)
from ._interface_shape import capture_interface


def capture_occurrence(
    occurrence: Reified[object, object],
    children: tuple[Allocation, ...] = (),
    *,
    composite: bool = False,
) -> Allocation:
    """Record the immutable facts of a freshly constructed occurrence."""
    template, _ = capture_interface(occurrence.ports)
    return Allocation(
        occurrence=occurrence,
        name=occurrence.name,
        path=occurrence.path,
        identity=occurrence.identity,
        definition=occurrence.definition,
        interface=occurrence.ports,
        interface_type=type(occurrence.ports),
        interface_shape=template.shape,
        composite=composite,
        endpoints=tuple(
            EndpointAllocation(path, port, port.identity, port.address)
            for path, port in occurrence.local_ports
        ),
        children=children,
        nets=tuple(
            NetAllocation(net, net.name, net.identity, net.endpoints) for net in occurrence.nets
        ),
        opens=occurrence.opens,
        bindings=occurrence.port_bindings,
    )


def instantiate_primitive[D, P](
    name: str,
    definition: D,
    make_ports: Callable[[Callable[[str], Port]], P],
) -> Reified[D, P]:
    """Allocate fresh, detached endpoints using a definition's typed port factory."""
    validate_local_name(name, "occurrence")
    local_ports: list[tuple[Address, Port]] = []

    def terminal(terminal_name: str) -> Port:
        local_path = (terminal_name,)
        port = allocate_port((name, *local_path))
        local_ports.append((local_path, port))
        return port

    ports = make_ports(terminal)
    occurrence = allocate_occurrence((name,), definition, ports, tuple(local_ports))
    publish_allocation(capture_occurrence(occurrence))
    return occurrence


def validate_tree(root: Allocation) -> None:
    """Check exact allocated handles throughout the tree without recursion."""
    pending = [root]
    occurrence_ids: set[object] = set()
    endpoint_ids: set[object] = set()
    net_ids: set[object] = set()
    while pending:
        record = pending.pop()
        occurrence = record.occurrence
        context = ".".join(record.path)
        if (
            occurrence.name != record.name
            or occurrence.path != record.path
            or occurrence.identity is not record.identity
            or record.identity in occurrence_ids
            or occurrence.definition is not record.definition
            or occurrence.ports is not record.interface
            or type(occurrence.ports) is not record.interface_type
        ):
            raise ValueError(f"{context}: occurrence disagrees with its trusted allocation")
        occurrence_ids.add(record.identity)

        try:
            actual_template, actual = capture_interface(occurrence.ports)
        except (TypeError, ValueError) as error:
            raise ValueError(f"{context}: malformed allocated interface") from error
        expected = record.endpoints
        inspection = occurrence.local_ports
        if (
            actual_template.shape != record.interface_shape
            or type(inspection) is not tuple
            or len(inspection) != len(expected)
            or len(actual) != len(expected)
        ):
            raise ValueError(f"{context}: local port inspection disagrees with allocation")

        for (path, port), entry, pair in zip(actual, expected, inspection, strict=True):
            if (
                type(pair) is not tuple
                or len(pair) != 2
                or pair[0] != entry.path
                or pair[1] is not entry.port
                or path != entry.path
                or port is not entry.port
                or port.identity is not entry.identity
                or port.address != entry.address
                or entry.address != (*record.path, *path)
                or entry.identity in endpoint_ids
            ):
                raise ValueError(f"{context}: invalid endpoint correspondence for {path!r}")
            endpoint_ids.add(entry.identity)

        if (
            type(occurrence.children) is not tuple
            or len(occurrence.children) != len(record.children)
            or type(occurrence.nets) is not tuple
            or len(occurrence.nets) != len(record.nets)
            or occurrence.opens is not record.opens
            or occurrence.port_bindings is not record.bindings
        ):
            raise ValueError(f"{context}: local topology disagrees with allocation")
        for child, child_record in zip(occurrence.children, record.children, strict=True):
            if child is not child_record.occurrence or child_record.path[:-1] != record.path:
                raise ValueError(f"{context}: child occurrence disagrees with allocation")
        for net, net_record in zip(occurrence.nets, record.nets, strict=True):
            if (
                net is not net_record.net
                or net.name != net_record.name
                or net.identity is not net_record.identity
                or net.endpoints is not net_record.endpoints
                or net_record.identity in net_ids
            ):
                raise ValueError(f"{context}: net membership disagrees with allocation")
            net_ids.add(net_record.identity)
        # Validate the electrical partition independently of allocation
        # correspondence. Every private endpoint belongs to its immediate parent.
        eligible = {
            endpoint.identity: endpoint.port
            for child_record in record.children
            for endpoint in child_record.endpoints
        }
        assigned: set[object] = set()
        names: set[str] = set()
        for net_record in record.nets:
            if not net_record.endpoints or net_record.name in names:
                raise ValueError(f"{context}: invalid local net declaration")
            names.add(net_record.name)
            for port in net_record.endpoints:
                _check_assignment(context, port, eligible, assigned)
        for port in record.opens:
            _check_assignment(context, port, eligible, assigned)
        if assigned != eligible.keys():
            raise ValueError(f"{context}: incomplete immediate-child assignment")
        if record.composite:
            paths = tuple(entry.path for entry in record.endpoints)
            if tuple(path for path, _ in record.bindings) != paths or any(
                name not in names for _, name in record.bindings
            ):
                raise ValueError(f"{context}: invalid public interface bindings")
        elif record.children or record.nets or record.opens or record.bindings:
            raise ValueError(f"{context}: primitive occurrence has composite topology")
        pending.extend(reversed(record.children))


def _check_assignment(
    context: str, port: Port, eligible: dict[object, Port], assigned: set[object]
) -> None:
    identity = port.identity
    if type(identity) is not object or eligible.get(identity) is not port or identity in assigned:
        raise ValueError(f"{context}: invalid or repeated local endpoint assignment")
    assigned.add(identity)


def validate_allocation(name: str, candidate: object, allocations: list[Allocation]) -> Allocation:
    if not isinstance(candidate, Reified):
        raise TypeError(f"{name}: unsupported occurrence result")
    record = next((record for record in allocations if record.occurrence is candidate), None)
    if record is None:
        raise ValueError(f"{name}: occurrence has no trusted allocation in this invocation")
    if record.name != name or record.path != (name,):
        raise ValueError(f"{name}: occurrence disagrees with requested name or scope")
    validate_tree(record)
    return record
