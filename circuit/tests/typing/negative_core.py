"""Independent static rejection cases (§§5–8, 15.2).

Each marked expression is checked against the diagnostic category as well as
its location. Runtime-only invariants (scope, membership, cardinality and
trusted D/P pairing) are deliberately absent from these negative contracts.
"""

from typing import Literal

from contract_helpers import (
    PartialPoweredPorts,
    PoweredSignalSource,
    ThirdPartyPorts,
    WrongPoweredPorts,
    requires_8bits,
    requires_powered,
    requires_regulator,
    requires_resistor,
    requires_two_terminal_resistance,
    requires_two_terminals,
)
from reference_circuits import DividerPorts

from circuit import (
    BJTPorts,
    Block,
    BlockBuilder,
    BlockInstance,
    Connectable,
    DACPorts,
    Definition,
    Net,
    NonPolarizedPorts,
    Port,
    PortVector,
    Reified,
    Resistor,
    ResistorSpec,
    TwoTerminalPorts,
)


def reject_definition_as_instance(spec: ResistorSpec) -> None:
    requires_resistor(spec)  # E[arg-type;reportArgumentType]


def reject_definition_as_connectable(spec: ResistorSpec) -> None:
    requires_two_terminals(spec)  # E[arg-type;reportArgumentType]


def reject_block_as_connectable(block: Block[DividerPorts]) -> Connectable[DividerPorts]:
    return block  # E[return-value;reportReturnType]


def reject_block_port_access(block: Block[DividerPorts]) -> None:
    _ = block.ports  # E[attr-defined;reportAttributeAccessIssue]


def reject_nominal_mismatch(value: Connectable[DividerPorts]) -> None:
    requires_regulator(value)  # E[arg-type;reportArgumentType]


def reject_structural_resistor(value: Resistor) -> None:
    requires_powered(value)  # E[type-var|arg-type;reportArgumentType]


def reject_wrong_structural_member(value: Connectable[WrongPoweredPorts]) -> None:
    requires_powered(value)  # E[type-var|arg-type;reportArgumentType]


def reject_missing_structural_member(value: Connectable[PartialPoweredPorts]) -> None:
    requires_powered(value)  # E[type-var|arg-type;reportArgumentType]


def reject_missing_terminal(value: Resistor) -> None:
    _ = value.ports.base  # E[attr-defined;reportAttributeAccessIssue]


def reject_missing_spec_property(value: Resistor) -> None:
    _ = value.definition.capacitance  # E[attr-defined;reportAttributeAccessIssue]


def reject_wrong_pair_as_exact(value: Reified[ResistorSpec, BJTPorts]) -> None:
    requires_resistor(value)  # E[arg-type;reportArgumentType]


def reject_wrong_pair_as_two_terminal(value: Reified[ResistorSpec, BJTPorts]) -> None:
    requires_two_terminal_resistance(value)  # E[arg-type;reportArgumentType]


def reject_net_argument_types(
    b: BlockBuilder, net: Net, spec: ResistorSpec, block: Block[DividerPorts],
    interface: NonPolarizedPorts, occurrence: Resistor, port: Port,
) -> None:
    b.net("n1", net, port)  # E[arg-type;reportArgumentType]
    b.net("n2", spec, port)  # E[arg-type;reportArgumentType]
    b.net("n3", block, port)  # E[arg-type;reportArgumentType]
    b.net("n4", object(), port)  # E[arg-type;reportArgumentType]
    b.net("n5", interface, port)  # E[arg-type;reportArgumentType]
    b.net("n6", occurrence, port)  # E[arg-type;reportArgumentType]
    b.net("n7", "GND", port)  # E[arg-type;reportArgumentType]


def reject_expose_argument_types(b: BlockBuilder, port: Port, occurrence: Resistor) -> None:
    b.expose(port)  # E[arg-type;reportArgumentType]
    b.expose(occurrence)  # E[arg-type;reportArgumentType]


def reject_build_arguments(b: BlockBuilder, interface: DividerPorts) -> None:
    b.build()  # E[call-arg;reportCallIssue]
    b.build(interface)  # E[call-arg;reportCallIssue]


def reject_incomplete_interface(port: Port) -> None:
    DividerPorts(vin=port, out=port)  # E[call-arg;reportCallIssue]


def reject_wrong_interface_field(port: Port) -> None:
    DividerPorts(vin=port, out=port, gnd="GND")  # E[arg-type;reportArgumentType]


def reject_wrong_build_result(
    b: BlockBuilder, ports: NonPolarizedPorts,
) -> Block[DividerPorts]:
    return b.build(ports=ports)  # E[arg-type|return-value;reportArgumentType|reportReturnType]


def reject_uninstantiated_binding(block: Block[DividerPorts]) -> BlockInstance[DividerPorts]:
    return block  # E[return-value;reportReturnType]


def reject_invalid_definitions(
    b: BlockBuilder, interface: DividerPorts, nonconnectable: Definition[int],
) -> None:
    b.instantiate("X", interface)  # E[arg-type;reportArgumentType]
    b.instantiate("Y", object())  # E[arg-type;reportArgumentType]
    b.instantiate("Z", nonconnectable)  # E[type-var|arg-type;reportArgumentType]


def reject_inference_erasure(
    b: BlockBuilder, definition: Definition[Connectable[ThirdPartyPorts]],
) -> None:
    instance = b.instantiate("X", definition)
    _ = instance.ports.base  # E[attr-defined;reportAttributeAccessIssue]


def reject_intentional_erasure(value: Connectable[object]) -> None:
    _ = value.ports.out  # E[attr-defined;reportAttributeAccessIssue]


def reject_connectable_narrowing(
    value: Connectable[TwoTerminalPorts],
) -> Connectable[NonPolarizedPorts]:
    return value  # E[return-value;reportReturnType]


def reject_definition_narrowing(
    value: Definition[Connectable[TwoTerminalPorts]],
) -> Definition[Resistor]:
    return value  # E[return-value;reportReturnType]


def reject_spec_axis_narrowing(value: Reified[object, NonPolarizedPorts]) -> Resistor:
    return value  # E[return-value;reportReturnType]


def reject_port_axis_narrowing(value: Reified[ResistorSpec, TwoTerminalPorts]) -> Resistor:
    return value  # E[return-value;reportReturnType]


def reject_block_narrowing(value: Block[PoweredSignalSource]) -> Block[DividerPorts]:
    return value  # E[return-value;reportReturnType]


def reject_block_instance_narrowing(
    value: BlockInstance[PoweredSignalSource],
) -> BlockInstance[DividerPorts]:
    return value  # E[return-value;reportReturnType]


def reject_vector_narrowing(value: PortVector[object, int]) -> PortVector[Port, Literal[8]]:
    return value  # E[return-value;reportReturnType]


def reject_vector_width(value: PortVector[Port, Literal[8]]) -> PortVector[Port, Literal[4]]:
    return value  # E[return-value;reportReturnType]


def reject_widths(
    four: Connectable[DACPorts[Literal[4]]],
    unknown: Connectable[DACPorts[int]],
    zero: Connectable[DACPorts[Literal[0]]],
    boolean: Connectable[DACPorts[Literal[True]]],
) -> None:
    requires_8bits(four)  # E[arg-type;reportArgumentType]
    requires_8bits(unknown)  # E[arg-type;reportArgumentType]
    requires_8bits(zero)  # E[arg-type;reportArgumentType]
    requires_8bits(boolean)  # E[arg-type;reportArgumentType]


def reject_mutation(value: Resistor, spec: ResistorSpec, port: Port) -> None:
    value.name = "OTHER"  # E[misc;reportAttributeAccessIssue]
    value.definition = spec  # E[misc;reportAttributeAccessIssue]
    value.ports = NonPolarizedPorts(a=port, b=port)  # E[misc;reportAttributeAccessIssue]
    value.ports.a = port  # E[misc;reportAttributeAccessIssue]


def reject_spec_mutation(value: ResistorSpec) -> None:
    value.resistance = value.resistance  # E[misc;reportAttributeAccessIssue]


def reject_vector_mutation(value: PortVector[Port, Literal[8]]) -> None:
    value.width = 8  # E[misc;reportAttributeAccessIssue]
    value.ports = value.ports  # E[misc;reportAttributeAccessIssue]


def reject_wrong_vector_container(port: Port) -> PortVector[Port, Literal[8]]:
    return PortVector[Port, Literal[8]](width=8, ports=[port] * 8)  # E[arg-type;reportArgumentType]


def reject_wrong_vector_elements() -> PortVector[Port, Literal[8]]:
    return PortVector[Port, Literal[8]](
        width=8, ports=("not a port",),  # E[arg-type;reportArgumentType]
    )


def bad_width(value: PortVector[Port, str]) -> None: ...  # E[type-var;reportInvalidTypeArguments]
def bad_dac(value: DACPorts[str]) -> None: ...  # E[type-var;reportInvalidTypeArguments]


def reject_protocol_mutation(
    value: Connectable[NonPolarizedPorts], ports: NonPolarizedPorts,
) -> None:
    value.ports = ports  # E[misc;reportAttributeAccessIssue]
