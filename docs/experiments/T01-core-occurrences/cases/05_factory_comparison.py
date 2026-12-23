"""Compare Definition.instantiate with a generic factory/protocol strategy."""

from typing import Protocol, assert_type

from t01_model import BlockBuilder, Definition, Resistor, ResistorSpec


class Factory[I](Protocol):
    def __call__(self, name: str, /) -> I: ...


class FactoryDefinition[I]:
    """Adapter that presents a generic factory as a Definition[I]."""

    def __init__(self, factory: Factory[I]) -> None:
        self._factory = factory

    def instantiate(self, name: str) -> I:
        return self._factory(name)


def call_factory[I](name: str, factory: Factory[I]) -> I:
    return factory(name)


def as_definition[I](factory: Factory[I]) -> Definition[I]:
    return FactoryDefinition(factory)


def exercise(b: BlockBuilder, spec: ResistorSpec) -> None:
    via_method = b.instantiate("R1", spec)
    via_factory = call_factory("R2", spec.instantiate)
    independently_typed: Definition[Resistor] = spec
    via_independent_return = b.instantiate("R3", independently_typed)
    via_adapter = b.instantiate("R4", as_definition(spec.instantiate))
    assert_type(via_method, Resistor)
    assert_type(via_factory, Resistor)
    assert_type(via_independent_return, Resistor)
    assert_type(via_adapter, Resistor)
    assert_type(via_factory.definition, ResistorSpec)
    assert_type(via_adapter.definition, ResistorSpec)
