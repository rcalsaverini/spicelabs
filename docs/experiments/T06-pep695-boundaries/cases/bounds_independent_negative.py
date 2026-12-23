"""Negative independent-D/P fixtures; local declarations keep this file self-contained."""

from typing import Protocol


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


class PlainSpec:
    pass


class PlainPorts:
    pass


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


def requires_two_terminal_resistive[D: HasResistance](
    c: Reified[D, TwoTerminalPorts],
) -> Resistance:
    return c.definition.resistance


def reject_wrong_port_type() -> None:
    requires_two_terminal_resistive(Reified(ResistorSpec(), PlainPorts()))  # expect-error


def reject_missing_resistance() -> None:
    requires_two_terminal_resistive(Reified(PlainSpec(), TwoTerminalPorts()))  # expect-error
