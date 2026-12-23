from typing import assert_type

from t01_model import Block, BlockBuilder, BlockInstance, DividerPorts


class DividerBlock(Block[DividerPorts]):
    pass


def divider_factory(ports: DividerPorts) -> DividerBlock:
    return DividerBlock(ports)


class NamedDividerOccurrence:
    @property
    def definition(self) -> DividerBlock:
        raise NotImplementedError

    @property
    def ports(self) -> DividerPorts:
        raise NotImplementedError


class NamedDividerDefinition:
    def instantiate(self, name: str) -> NamedDividerOccurrence:
        raise NotImplementedError


def exercise(b: BlockBuilder, ports: DividerPorts) -> None:
    divider = divider_factory(ports)
    assert_type(divider, DividerBlock)
    inherited = b.instantiate("INHERITED", divider)
    assert_type(inherited, BlockInstance[DividerPorts])
    assert_type(inherited.definition, Block[DividerPorts])
    assert_type(inherited.ports, DividerPorts)

    independently_typed = b.instantiate("NAMED", NamedDividerDefinition())
    assert_type(independently_typed, NamedDividerOccurrence)
    assert_type(independently_typed.definition, DividerBlock)
    assert_type(independently_typed.ports, DividerPorts)
