"""Probe: recursive BlockInstance alias vs a nominal instance alternative.

Both representations are usable with BlockBuilder and preserve P.  The T01
prototype uses the recursive alias; a nominal class was not required by mypy
or Pyright once Reified declared both parameters covariant.
"""

from dataclasses import dataclass
from typing import Generic, TypeVar, assert_type

from t01_model import (
    Block,
    BlockInstance,
    BlockBuilder,
    Connectable,
    DividerPorts,
    extract_ports,
)


P_co = TypeVar("P_co", covariant=True)


@dataclass(frozen=True)
class NominalBlockInstance(Generic[P_co]):
    definition: Block[P_co]
    ports: P_co


class NominalBlockDefinition:
    def instantiate(self, name: str) -> NominalBlockInstance[DividerPorts]:
        raise NotImplementedError


def widen_nominal(
    value: NominalBlockInstance[DividerPorts],
) -> NominalBlockInstance[object]:
    return value


def requires_connectable(value: Connectable[DividerPorts]) -> None:
    pass


def exercise(b: BlockBuilder, block: Block[DividerPorts]) -> None:
    alias_instance: BlockInstance[DividerPorts]
    alias_instance = b.instantiate("ALIAS", block)
    assert_type(alias_instance.definition, Block[DividerPorts])
    assert_type(alias_instance.ports, DividerPorts)
    assert_type(extract_ports(alias_instance), DividerPorts)
    requires_connectable(alias_instance)

    nominal = b.instantiate("NOMINAL", NominalBlockDefinition())
    assert_type(nominal, NominalBlockInstance[DividerPorts])
    assert_type(nominal.definition, Block[DividerPorts])
    assert_type(nominal.ports, DividerPorts)
    assert_type(widen_nominal(nominal).ports, object)
    assert_type(extract_ports(nominal), DividerPorts)
    requires_connectable(nominal)
