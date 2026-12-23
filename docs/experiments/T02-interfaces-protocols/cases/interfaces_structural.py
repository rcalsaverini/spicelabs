from typing import assert_type

from prototype import (
    Connectable,
    DiodePorts,
    DiodeSpec,
    NonPolarizedPorts,
    PolarizedPorts,
    Port,
    Resistor,
    ResistorSpec,
    TwoTerminalPorts,
    VoltageRegulatorPorts,
    accept_two_terminal_interface,
    extract_ports,
    make_instance,
    requires_nonpolarized,
    requires_polarized_ports,
    requires_regulator,
    requires_resistor,
    requires_two_terminals,
)


def accepts_interface(value: TwoTerminalPorts) -> None:
    assert_type(value.terminals, tuple[Port, Port])


def positive_interfaces() -> None:
    nonpolarized = NonPolarizedPorts(Port("a"), Port("b"))
    polarized = PolarizedPorts(Port("positive"), Port("negative"))
    diode = DiodePorts(Port("anode"), Port("cathode"))
    accepts_interface(nonpolarized)
    accepts_interface(polarized)
    accepts_interface(diode)
    assert_type(nonpolarized.terminals, tuple[Port, Port])
    assert_type(polarized.terminals, tuple[Port, Port])
    assert_type(diode.terminals, tuple[Port, Port])
    assert_type(accept_two_terminal_interface(diode), tuple[Port, Port])


def positive_occurrences() -> None:
    resistor = make_instance("R1", ResistorSpec(10_000.0))
    diode = make_instance("D1", DiodeSpec())
    assert_type(resistor, Resistor)
    assert_type(extract_ports(resistor), NonPolarizedPorts)
    assert_type(extract_ports(diode), DiodePorts)
    requires_two_terminals(resistor)
    requires_two_terminals(diode)
    requires_resistor(resistor)
    requires_nonpolarized(resistor)


def positive_alias(resistor: Resistor) -> None:
    requires_two_terminals(resistor)
    requires_resistor(resistor)
    requires_nonpolarized(resistor)


def positive_nominal_interface_consumers(
    regulator: Connectable[VoltageRegulatorPorts],
    polarized: Connectable[PolarizedPorts],
    nonpolarized: Connectable[NonPolarizedPorts],
    diode: Connectable[DiodePorts],
) -> None:
    requires_regulator(regulator)
    requires_polarized_ports(polarized)
    requires_nonpolarized(nonpolarized)
    requires_two_terminals(nonpolarized)
    requires_two_terminals(polarized)
    requires_two_terminals(diode)
