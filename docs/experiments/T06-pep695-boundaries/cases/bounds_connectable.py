"""PEP 695 bounds: Connectable[object], PoweredSignalSource, independent D/P."""

from typing import Protocol, assert_type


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

    def __init__(self, vin: Port, out: Port, gnd: Port) -> None:
        self.vin = vin
        self.out = out
        self.gnd = gnd


class TwoTerminalPorts:
    a: Port
    b: Port

    def __init__(self, a: Port, b: Port) -> None:
        self.a = a
        self.b = b


class BadPorts:
    vin: int
    out: Port
    gnd: Port

    def __init__(self, vin: int, out: Port, gnd: Port) -> None:
        self.vin = vin
        self.out = out
        self.gnd = gnd


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


class Divider:
    @property
    def ports(self) -> DividerPorts:
        return DividerPorts(Port(), Port(), Port())


class TwoTerminal:
    @property
    def ports(self) -> TwoTerminalPorts:
        return TwoTerminalPorts(Port(), Port())


class BadSource:
    @property
    def ports(self) -> BadPorts:
        return BadPorts(1, Port(), Port())


class ResistorPorts:
    pass


class Resistor:
    @property
    def ports(self) -> ResistorPorts:
        return ResistorPorts()


class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


class ResistorDefinition:
    def instantiate(self, name: str) -> Resistor:
        return Resistor()


def requires_powered_source[P: PoweredSignalSource](source: Connectable[P]) -> P:
    return source.ports


def requires_powered_nominal(source: Connectable[PoweredSignalSource]) -> None:
    pass


def extract_ports[P](source: Connectable[P]) -> P:
    return source.ports


def instantiate[I: Connectable[object]](
    name: str, definition: Definition[I]
) -> I:
    return definition.instantiate(name)


divider = Divider()
assert_type(requires_powered_source(divider), DividerPorts)
assert_type(extract_ports(divider), DividerPorts)
requires_powered_nominal(divider)

assert_type(instantiate("R1", ResistorDefinition()), Resistor)
