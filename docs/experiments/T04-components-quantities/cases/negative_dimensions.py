"""Negative real-dimensional constructor and factory inputs."""

from dimensional import V, Ohm, kOhm, mA, nF, uH

from prototype import (
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitorSpec,
    DiodeSpec,
    FilmCapacitorSpec,
    InductorSpec,
    NE555Spec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
    rc_lowpass_design,
    timer555_astable_parts,
)


def reject_voltage_as_resistance() -> None:
    ResistorSpec(5 * V)  # expect-error


def reject_float_as_resistance() -> None:
    ResistorSpec(5.0)  # expect-error


def reject_inductance_as_resistance() -> None:
    ResistorSpec(10 * uH)  # expect-error


def reject_voltage_as_inductance() -> None:
    InductorSpec(5 * V)  # expect-error


def reject_capacitance_as_inductance() -> None:
    InductorSpec(10 * nF)  # expect-error


def reject_resistance_as_inductance() -> None:
    InductorSpec(10 * kOhm)  # expect-error


def reject_resistance_as_ceramic_capacitance() -> None:
    CeramicCapacitorSpec(10 * kOhm)  # expect-error


def reject_inductance_as_film_capacitance() -> None:
    FilmCapacitorSpec(10 * uH)  # expect-error


def reject_voltage_as_film_capacitance() -> None:
    FilmCapacitorSpec(5 * V)  # expect-error


def reject_voltage_as_polarized_capacitance() -> None:
    PolarizedElectrolyticCapacitorSpec(5 * V)  # expect-error


def reject_voltage_as_bipolar_capacitance() -> None:
    BipolarElectrolyticCapacitorSpec(5 * V)  # expect-error


def reject_float_as_ceramic_capacitance() -> None:
    CeramicCapacitorSpec(100.0)  # expect-error


def reject_ohm_as_rated_voltage() -> None:
    CeramicCapacitorSpec(100 * nF, rated_voltage=5 * Ohm)  # expect-error


def reject_voltage_as_tolerance() -> None:
    CeramicCapacitorSpec(100 * nF, tolerance=5 * V)  # expect-error


def reject_voltage_as_rated_power() -> None:
    ResistorSpec(10 * kOhm, rated_power=5 * V)  # expect-error


def reject_ohm_as_max_reverse_voltage() -> None:
    DiodeSpec(max_reverse_voltage=5 * Ohm)  # expect-error


def reject_current_as_max_reverse_voltage() -> None:
    DiodeSpec(max_reverse_voltage=200 * mA)  # expect-error


def reject_voltage_as_max_forward_current() -> None:
    DiodeSpec(max_forward_current=5 * V)  # expect-error


def reject_inductance_as_rc_resistor() -> None:
    rc_lowpass_design(10 * uH, CeramicCapacitorSpec(100 * nF))  # expect-error


def reject_voltage_as_rc_capacitor() -> None:
    rc_lowpass_design(ResistorSpec(10 * kOhm), 5 * V)  # expect-error


def reject_mixed_addition_as_resistance() -> None:
    ResistorSpec(5 * V + 10 * Ohm)  # expect-error


def reject_voltage_as_astable_timing_cap() -> None:
    timer555_astable_parts(NE555Spec(), ResistorSpec(1 * kOhm), ResistorSpec(68 * kOhm), 5 * V, CeramicCapacitorSpec(10 * nF))  # expect-error
