"""Positive two-terminal structural and nominal interface consumers."""

from typing import assert_type

from dimensional import Resistance, kOhm, nF, uF, uH

from prototype import (
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    Connectable,
    Diode,
    DiodePorts,
    DiodeSpec,
    FilmCapacitor,
    FilmCapacitorSpec,
    Inductor,
    InductorSpec,
    NonPolarizedPorts,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Port,
    Resistor,
    ResistorSpec,
    TwoTerminalPorts,
    requires_nonpolarized_interface,
    requires_polarized_interface,
    requires_inductor,
    requires_two_terminal_resistive,
    requires_two_terminals,
)


def endpoint_pair(connectable: Connectable[TwoTerminalPorts]) -> tuple[Port, Port]:
    return connectable.ports.terminals


def accept_all_two_terminal_types(
    resistor: Resistor,
    inductor: Inductor,
    ceramic: CeramicCapacitor,
    film: FilmCapacitor,
    polarized: PolarizedElectrolyticCapacitor,
    bipolar: BipolarElectrolyticCapacitor,
    diode: Diode,
) -> None:
    assert_type(requires_two_terminals(resistor), tuple[Port, Port])
    assert_type(requires_two_terminals(inductor), tuple[Port, Port])
    assert_type(requires_two_terminals(ceramic), tuple[Port, Port])
    assert_type(requires_two_terminals(film), tuple[Port, Port])
    assert_type(requires_two_terminals(polarized), tuple[Port, Port])
    assert_type(requires_two_terminals(bipolar), tuple[Port, Port])
    assert_type(requires_two_terminals(diode), tuple[Port, Port])
    assert_type(endpoint_pair(resistor), tuple[Port, Port])
    assert_type(endpoint_pair(diode), tuple[Port, Port])

    assert_type(requires_nonpolarized_interface(resistor), NonPolarizedPorts)
    assert_type(requires_nonpolarized_interface(inductor), NonPolarizedPorts)
    assert_type(requires_nonpolarized_interface(ceramic), NonPolarizedPorts)
    assert_type(requires_nonpolarized_interface(film), NonPolarizedPorts)
    assert_type(requires_nonpolarized_interface(bipolar), NonPolarizedPorts)
    assert_type(requires_polarized_interface(polarized), PolarizedPorts)

    assert_type(requires_two_terminal_resistive(resistor), Resistance)
    assert_type(requires_inductor(inductor), InductorSpec)
    assert_type(diode.ports, DiodePorts)
    assert_type(diode.ports.terminals, tuple[Port, Port])


def structural_consumer_smoke() -> None:
    resistor = ResistorSpec(10 * kOhm).instantiate("R1")
    inductor = InductorSpec(10 * uH).instantiate("L1")
    ceramic = CeramicCapacitorSpec(100 * nF).instantiate("C1")
    film = FilmCapacitorSpec(1 * uF).instantiate("C2")
    polarized = PolarizedElectrolyticCapacitorSpec(10 * uF).instantiate("C3")
    bipolar = BipolarElectrolyticCapacitorSpec(10 * uF).instantiate("C4")
    diode = DiodeSpec().instantiate("D1")
    accept_all_two_terminal_types(
        resistor,
        inductor,
        ceramic,
        film,
        polarized,
        bipolar,
        diode,
    )
