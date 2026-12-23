"""Independent D/P parameters on Reified, as in specification section 8.5."""

from typing import Protocol, assert_type


class Resistance:
    pass


class Port:
    pass


class TwoTerminalPorts:
    a: Port
    b: Port

    def __init__(self) -> None:
        self.a = Port()
        self.b = Port()


class HasResistance(Protocol):
    @property
    def resistance(self) -> Resistance: ...


class ResistorSpec:
    @property
    def resistance(self) -> Resistance:
        return Resistance()


class Reified[D, P]:
    def __init__(self, definition: D, ports: P) -> None:
        self._definition = definition
        self._ports = ports

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


def requires_resistance[D: HasResistance, P](c: Reified[D, P]) -> Resistance:
    return c.definition.resistance


def requires_two_terminal_resistive[D: HasResistance](
    c: Reified[D, TwoTerminalPorts],
) -> Resistance:
    return c.definition.resistance


resistor = Reified(ResistorSpec(), TwoTerminalPorts())
assert_type(requires_resistance(resistor), Resistance)
assert_type(requires_two_terminal_resistive(resistor), Resistance)
