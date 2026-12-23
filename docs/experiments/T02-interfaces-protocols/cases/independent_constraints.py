"""Independent D and P constraints do not couple a definition to its interface."""

from typing import assert_type

from prototype import (
    DividerPorts,
    NonPolarizedPorts,
    PolarizedPorts,
    Reified,
    Resistor,
    ResistorSpec,
    VoltageRegulatorPorts,
    requires_resistance,
    requires_two_terminal_resistive,
    terminal_ports,
)


def positive_resistor(resistor: Resistor) -> None:
    assert_type(requires_resistance(resistor), float)
    assert_type(requires_two_terminal_resistive(resistor), float)
    assert_type(terminal_ports(resistor), NonPolarizedPorts)


def positive_uncoupled_pairs(
    divider: Reified[ResistorSpec, DividerPorts],
    polarized: Reified[ResistorSpec, PolarizedPorts],
    regulator: Reified[ResistorSpec, VoltageRegulatorPorts],
) -> None:
    # ResistorSpec produces NonPolarizedPorts, yet each independent constraint
    # accepts a pair whose P was never checked against D's produced interface.
    assert_type(requires_resistance(divider), float)
    assert_type(requires_resistance(regulator), float)
    assert_type(requires_two_terminal_resistive(polarized), float)
    assert_type(terminal_ports(polarized), PolarizedPorts)
