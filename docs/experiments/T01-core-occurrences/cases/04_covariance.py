"""Covariance evidence through function boundaries.

Pyright and ty narrow a local variable to the assigned expression type after
an annotated assignment, so ``widened: Wide = narrow; assert_type(widened.attr,
...)`` reports the narrow type and does not test variance.  Each covariance
claim here is therefore checked at a function boundary: the function body
assigns a narrow value to a wide return annotation (or passes it to a wide
parameter), and ``assert_type`` inspects the declared result type.
"""

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar, assert_type

from t01_model import (
    Block,
    BlockInstance,
    Connectable,
    Definition,
    DividerPorts,
    NonPolarizedPorts,
    Reified,
    Resistor,
    ResistorSpec,
    extract_ports,
)


P_co = TypeVar("P_co", covariant=True)


@dataclass(frozen=True)
class FrozenConnectable(Generic[P_co]):
    ports: P_co


class PropertyConnectable(Generic[P_co]):
    @property
    def ports(self) -> P_co:
        raise NotImplementedError


class HasResistance(Protocol):
    @property
    def resistance(self) -> float: ...


def widen_frozen(
    value: FrozenConnectable[NonPolarizedPorts],
) -> FrozenConnectable[object]:
    return value


def widen_property(
    value: PropertyConnectable[NonPolarizedPorts],
) -> PropertyConnectable[object]:
    return value


def widen_connectable(value: Connectable[NonPolarizedPorts]) -> Connectable[object]:
    return value


def widen_definition(
    value: Definition[Resistor],
) -> Definition[Connectable[object]]:
    return value


def widen_occurrence_ports(value: Resistor) -> Reified[ResistorSpec, object]:
    return value


def widen_occurrence_definition(
    value: Resistor,
) -> Reified[object, NonPolarizedPorts]:
    return value


def widen_block(value: Block[DividerPorts]) -> Block[object]:
    return value


def widen_block_instance(value: BlockInstance[DividerPorts]) -> BlockInstance[object]:
    return value


def read_resistance(value: Reified[HasResistance, NonPolarizedPorts]) -> float:
    return value.definition.resistance


def exercise_local_containers(
    frozen: FrozenConnectable[NonPolarizedPorts],
    prop: PropertyConnectable[NonPolarizedPorts],
) -> None:
    assert_type(widen_frozen(frozen).ports, object)
    assert_type(widen_property(prop).ports, object)


def exercise_model_covariance(
    connectable: Connectable[NonPolarizedPorts],
    definition: Definition[Resistor],
    occurrence: Resistor,
    block: Block[DividerPorts],
    block_instance: BlockInstance[DividerPorts],
) -> None:
    assert_type(widen_connectable(connectable).ports, object)
    assert_type(extract_ports(widen_connectable(connectable)), object)
    assert_type(widen_definition(definition).instantiate("R"), Connectable[object])

    widened_ports = widen_occurrence_ports(occurrence)
    assert_type(widened_ports, Reified[ResistorSpec, object])
    assert_type(widened_ports.ports, object)
    assert_type(widened_ports.definition, ResistorSpec)

    widened_definition = widen_occurrence_definition(occurrence)
    assert_type(widened_definition, Reified[object, NonPolarizedPorts])
    assert_type(widened_definition.definition, object)
    assert_type(widened_definition.ports, NonPolarizedPorts)

    assert_type(widen_block(block).instantiate("B").ports, object)
    assert_type(widen_block_instance(block_instance).ports, object)
    assert_type(read_resistance(occurrence), float)
