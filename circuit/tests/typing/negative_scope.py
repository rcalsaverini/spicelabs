"""Statically invalid builder calls and mutation of registered occurrences."""

from contract_helpers import requires_resistor

from circuit import (
    BlockBuilder,
    CapacitorSpec,
    CeramicCapacitorSpec,
    Definition,
    Inductor,
    NonPolarizedPorts,
    Port,
    Resistor,
    ResistorSpec,
)


def invalid_inputs(
    b: BlockBuilder,
    spec: ResistorSpec,
    occurrence: Resistor,
    abstract: CapacitorSpec,
    nonconnectable: Definition[int],
    port: Port,
) -> None:
    b.instantiate(1, spec)  # E[arg-type;reportArgumentType]
    b.instantiate("R", occurrence)  # E[arg-type;reportArgumentType]
    b.instantiate("R", abstract)  # E[arg-type;reportArgumentType]
    b.instantiate("R", nonconnectable)  # E[type-var|arg-type;reportArgumentType]
    b.instantiate("R", port)  # E[arg-type;reportArgumentType]
    b.instantiate("R", object())  # E[arg-type;reportArgumentType]
    requires_resistor(spec)  # E[arg-type;reportArgumentType]


def wrong_alias(b: BlockBuilder, spec: ResistorSpec) -> Inductor:
    return b.instantiate("R", spec)  # E[return-value|arg-type;reportReturnType|reportArgumentType]


def wrong_interface(b: BlockBuilder, spec: CeramicCapacitorSpec) -> None:
    r = b.instantiate("C", spec)
    requires_resistor(r)  # E[arg-type;reportArgumentType]
    _ = r.ports.positive  # E[attr-defined;reportAttributeAccessIssue]


def immutable(b: BlockBuilder, spec: ResistorSpec, port: Port) -> None:
    r = b.instantiate("R", spec)
    r.name = "OTHER"  # E[misc;reportAttributeAccessIssue]
    r.definition = spec  # E[misc;reportAttributeAccessIssue]
    r.ports = NonPolarizedPorts(port, port)  # E[misc;reportAttributeAccessIssue]
    r.ports.a = port  # E[misc;reportAttributeAccessIssue]
    r.ports.a.address = ("OTHER",)  # E[misc;reportAttributeAccessIssue]
    r.local_ports = ()  # E[misc;reportAttributeAccessIssue]
