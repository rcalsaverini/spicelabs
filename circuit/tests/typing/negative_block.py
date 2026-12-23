"""Definition/occurrence separation and immutable inspection."""

from typing import Literal

from circuit import Block, BlockBuilder, BlockInstance, Net, Port, PortVector


def invalid_build(b: BlockBuilder, p: Port) -> None:
    b.build()  # E[call-arg;reportCallIssue]
    b.build(p)  # E[call-arg;reportCallIssue]


def wrong_shape(b: BlockBuilder, p: Port) -> Block[tuple[Port, ...]]:
    return b.build(ports=p)  # E[arg-type|return-value;reportArgumentType|reportReturnType]


def uninstantiated(block: Block[Port]) -> BlockInstance[Port]:
    return block  # E[return-value;reportReturnType]


def definition_has_no_occurrence_interface(block: Block[Port], b: BlockBuilder) -> None:
    _ = block.ports  # E[attr-defined;reportAttributeAccessIssue]
    b.net("n", block)  # E[arg-type;reportArgumentType]
    b.instantiate("R", block.instantiate("X"))  # E[arg-type;reportArgumentType]


def immutable(instance: BlockInstance[Port], p: Port, n: Net) -> None:
    instance.children = ()  # E[misc;reportAttributeAccessIssue]
    instance.nets = (n,)  # E[misc;reportAttributeAccessIssue]
    instance.opens = (p,)  # E[misc;reportAttributeAccessIssue]
    instance.port_bindings = ()  # E[misc;reportAttributeAccessIssue]
    instance.definition = instance.definition  # E[misc;reportAttributeAccessIssue]


def width_mismatch(
    block: Block[PortVector[Port, Literal[4]]],
) -> Block[PortVector[Port, Literal[8]]]:
    return block  # E[return-value;reportReturnType]
