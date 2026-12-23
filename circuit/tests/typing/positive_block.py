"""Typed reusable local declarations and detached occurrences."""

from dataclasses import dataclass
from typing import Literal, assert_type

from dimensional import kOhm

from circuit import (
    Address,
    Block,
    BlockBuilder,
    BlockInstance,
    Connectable,
    Definition,
    Net,
    Port,
    PortVector,
    Reified,
    ResistorSpec,
    TwoTerminalPorts,
)


@dataclass(frozen=True)
class Pair:
    a: Port
    b: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.a, self.b


def build_pair() -> Block[Pair]:
    with BlockBuilder() as b:
        r = b.instantiate("R", ResistorSpec(10 * kOhm))
        n = b.net("a", r.ports.a)
        m = b.net("b", r.ports.b)
        result = b.build(ports=Pair(b.expose(n), b.expose(m)))
        assert_type(result, Block[Pair])
        return result


def inspect_block(block: Block[Pair]) -> None:
    instance = block.instantiate("ROOT")
    assert_type(instance, BlockInstance[Pair])
    assert_type(instance.definition, Block[Pair])
    assert_type(instance.ports, Pair)
    assert_type(instance.ports.a, Port)
    assert_type(instance.children, tuple[Reified[object, object], ...])
    assert_type(instance.nets, tuple[Net, ...])
    assert_type(instance.opens, tuple[Port, ...])
    assert_type(instance.port_bindings, tuple[tuple[Address, str], ...])
    assert_type(instance.local_ports, tuple[tuple[Address, Port], ...])


def build_generic[P](builder: BlockBuilder, ports: P) -> Block[P]:
    return builder.build(ports=ports)


def block_covariance(value: Block[Pair]) -> Block[TwoTerminalPorts]:
    return value


def definition_covariance(value: Block[Pair]) -> Definition[Connectable[TwoTerminalPorts]]:
    return value


def occurrence_covariance(value: BlockInstance[Pair]) -> BlockInstance[TwoTerminalPorts]:
    return value


def width_preserved(b: BlockBuilder, vector: PortVector[Port, Literal[4]]) -> None:
    block = b.build(ports=vector)
    assert_type(block, Block[PortVector[Port, Literal[4]]])
    assert_type(block.instantiate("DAC").ports.width, Literal[4])
