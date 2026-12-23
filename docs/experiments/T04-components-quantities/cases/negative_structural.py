"""Negative two-terminal structural and nominal interface cases."""

from prototype import (
    BJT,
    BJTPorts,
    CeramicCapacitor,
    Diode,
    FilmCapacitor,
    IdealComparator,
    IdealOpAmp,
    IdealOpAmpSpec,
    Inductor,
    NE555,
    NPNTransistor,
    PolarizedElectrolyticCapacitor,
    Reified,
    Resistor,
    ResistorSpec,
    requires_nonpolarized_interface,
    requires_polarized_interface,
    requires_two_terminal_resistive,
    requires_two_terminals,
)


def reject_npn_for_two_terminals(npn: NPNTransistor) -> None:
    requires_two_terminals(npn)  # expect-error


def reject_generic_bjt_for_two_terminals(bjt: BJT) -> None:
    requires_two_terminals(bjt)  # expect-error


def reject_opamp_for_two_terminals(opamp: IdealOpAmp) -> None:
    requires_two_terminals(opamp)  # expect-error


def reject_comparator_for_two_terminals(comparator: IdealComparator) -> None:
    requires_two_terminals(comparator)  # expect-error


def reject_timer_for_two_terminals(timer: NE555) -> None:
    requires_two_terminals(timer)  # expect-error


def reject_resistor_spec_for_two_terminals(spec: ResistorSpec) -> None:
    requires_two_terminals(spec)  # expect-error


def reject_opamp_spec_for_two_terminals(spec: IdealOpAmpSpec) -> None:
    requires_two_terminals(spec)  # expect-error


def reject_ceramic_for_two_terminal_resistive(ceramic: CeramicCapacitor) -> None:
    requires_two_terminal_resistive(ceramic)  # expect-error


def reject_polarized_for_two_terminal_resistive(
    polarized: PolarizedElectrolyticCapacitor,
) -> None:
    requires_two_terminal_resistive(polarized)  # expect-error


def reject_diode_for_two_terminal_resistive(diode: Diode) -> None:
    requires_two_terminal_resistive(diode)  # expect-error


def reject_inconsistent_resistor_pair_for_resistive(
    value: Reified[ResistorSpec, BJTPorts],
) -> None:
    requires_two_terminal_resistive(value)  # expect-error


def reject_polarized_for_nonpolarized_interface(
    polarized: PolarizedElectrolyticCapacitor,
) -> None:
    requires_nonpolarized_interface(polarized)  # expect-error


def reject_bjt_for_nonpolarized_interface(bjt: BJT) -> None:
    requires_nonpolarized_interface(bjt)  # expect-error


def reject_film_for_polarized_interface(film: FilmCapacitor) -> None:
    requires_polarized_interface(film)  # expect-error


def reject_resistor_for_polarized_interface(resistor: Resistor) -> None:
    requires_polarized_interface(resistor)  # expect-error


def reject_inductor_for_polarized_interface(inductor: Inductor) -> None:
    requires_polarized_interface(inductor)  # expect-error


def reject_diode_for_polarized_interface(diode: Diode) -> None:
    requires_polarized_interface(diode)  # expect-error
