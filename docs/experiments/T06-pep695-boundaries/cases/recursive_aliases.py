"""Lazy recursive BlockInstance[P] and aliases with definition/port parameters."""

from typing import Protocol, assert_type


# Defined before the classes they reference: PEP 695 alias values are lazy.
type BlockInstance[P] = Reified[Block[P], P]
type Component[D, P] = Reified[D, P]


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class Reified[D, P]:
    def __init__(self, name: str, definition: D, ports: P) -> None:
        self._name = name
        self._definition = definition
        self._ports = ports

    @property
    def name(self) -> str:
        return self._name

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


class Block[P]:
    def __init__(self, ports: P) -> None:
        self._ports = ports

    def instantiate(self, name: str) -> BlockInstance[P]:
        return Reified(name, self, self._ports)


class Builder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I:
        return definition.instantiate(name)


class Ports:
    pass


class DogPorts(Ports):
    pass


class ResistorSpec:
    pass


class ResistorPorts:
    pass


type Resistor = Reified[ResistorSpec, ResistorPorts]


def extract_ports[P](instance: Connectable[P]) -> P:
    return instance.ports


def require_ports(instance: Connectable[Ports]) -> None:
    pass


def require_block_instance(instance: BlockInstance[Ports]) -> None:
    pass


block = Block(Ports())
assert_type(block, Block[Ports])

instance = block.instantiate("child")
assert_type(instance, BlockInstance[Ports])
assert_type(instance.definition, Block[Ports])
assert_type(instance.ports, Ports)
assert_type(extract_ports(instance), Ports)
require_ports(instance)
require_block_instance(instance)

built = Builder().instantiate("grandchild", block)
assert_type(built, BlockInstance[Ports])
assert_type(built.ports, Ports)

dog_instance = Block(DogPorts()).instantiate("dog")
assert_type(dog_instance, BlockInstance[DogPorts])
require_block_instance(dog_instance)
require_ports(dog_instance)

component: Component[ResistorSpec, ResistorPorts] = Reified(
    "R1", ResistorSpec(), ResistorPorts()
)
assert_type(component, Reified[ResistorSpec, ResistorPorts])
assert_type(component.definition, ResistorSpec)
assert_type(component.ports, ResistorPorts)

resistor: Resistor = Reified("R1", ResistorSpec(), ResistorPorts())
assert_type(resistor.definition, ResistorSpec)
assert_type(resistor.ports, ResistorPorts)
