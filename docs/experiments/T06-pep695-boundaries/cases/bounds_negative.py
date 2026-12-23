"""Negative bound fixtures; local declarations keep this file self-contained."""

from typing import Protocol


class Port:
    pass


class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...

    @property
    def out(self) -> Port: ...

    @property
    def gnd(self) -> Port: ...


class DividerPorts:
    vin: Port
    out: Port
    gnd: Port

    def __init__(self) -> None:
        self.vin = Port()
        self.out = Port()
        self.gnd = Port()


class TwoTerminalPorts:
    a: Port
    b: Port

    def __init__(self) -> None:
        self.a = Port()
        self.b = Port()


class BadPorts:
    vin: int
    out: Port
    gnd: Port

    def __init__(self) -> None:
        self.vin = 1
        self.out = Port()
        self.gnd = Port()


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class Divider:
    @property
    def ports(self) -> DividerPorts:
        return DividerPorts()


class TwoTerminal:
    @property
    def ports(self) -> TwoTerminalPorts:
        return TwoTerminalPorts()


class BadSource:
    @property
    def ports(self) -> BadPorts:
        return BadPorts()


class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


def instantiate[I: Connectable[object]](
    name: str, definition: Definition[I]
) -> I:
    return definition.instantiate(name)


def requires_powered_source[P: PoweredSignalSource](source: Connectable[P]) -> P:
    return source.ports


def requires_powered_nominal(source: Connectable[PoweredSignalSource]) -> None:
    pass


def reject_non_connectable_definition_argument() -> None:
    instantiate("bad", object())  # expect-error


def reject_missing_instantiate_hook() -> None:
    instantiate("bad", Divider())  # expect-error


def reject_non_source_for_structural_bound() -> None:
    requires_powered_source(TwoTerminal())  # expect-error


def reject_wrong_field_type_for_structural_bound() -> None:
    requires_powered_source(BadSource())  # expect-error


def reject_non_source_for_nominal_interface() -> None:
    requires_powered_nominal(TwoTerminal())  # expect-error


def reject_wrong_field_type_for_nominal_interface() -> None:
    requires_powered_nominal(BadSource())  # expect-error
