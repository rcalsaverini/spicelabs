"""Statically invalid local wiring and attempts to mutate declared junctions."""

from circuit import BlockBuilder, Net, NonPolarizedPorts, Port, Resistor, ResistorSpec


def invalid_wiring(
    b: BlockBuilder,
    n: Net,
    p: Port,
    r: Resistor,
    spec: ResistorSpec,
    ports: NonPolarizedPorts,
) -> None:
    b.net(42, p)  # E[arg-type;reportArgumentType]
    b.net("n", n, p)  # E[arg-type;reportArgumentType]
    b.net("n", r, p)  # E[arg-type;reportArgumentType]
    b.net("n", spec, p)  # E[arg-type;reportArgumentType]
    b.net("n", ports)  # E[arg-type;reportArgumentType]
    b.net("n", "GND")  # E[arg-type;reportArgumentType]
    b.net("n", (p, p))  # E[arg-type;reportArgumentType]
    b.no_connect(n)  # E[arg-type;reportArgumentType]
    b.no_connect(r)  # E[arg-type;reportArgumentType]
    b.no_connect(None)  # E[arg-type;reportArgumentType]
    b.expose(p)  # E[arg-type;reportArgumentType]
    b.expose(r)  # E[arg-type;reportArgumentType]
    b.expose("n")  # E[arg-type;reportArgumentType]
    n.name = "changed"  # E[misc;reportAttributeAccessIssue]
    n.endpoints = (p,)  # E[misc;reportAttributeAccessIssue]
    n.identity = object()  # E[misc;reportAttributeAccessIssue]
