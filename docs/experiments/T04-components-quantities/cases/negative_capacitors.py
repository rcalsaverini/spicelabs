"""Negative capacitor technology/interface matrix and definition/alias cases."""

from prototype import (
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Capacitor,
    CapacitorSpec,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    Diode,
    ElectrolyticCapacitorSpec,
    FilmCapacitor,
    FilmCapacitorSpec,
    Inductor,
    InductorSpec,
    NonPolarizedCapacitor,
    PolarizedCapacitor,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    Resistor,
    ResistorSpec,
    accept_non_polarized,
    accept_polarized,
    half_wave_reservoir,
    rc_lowpass_design,
    rlc_lowpass_design,
    requires_capacitor,
    requires_electrolytic,
    requires_nonpolarized_interface,
    requires_nonpolarized,
    requires_polarized_interface,
    requires_polarized,
    requires_resistor,
)


def reject_polarized_for_rc(
    resistor: ResistorSpec,
    polarized: PolarizedElectrolyticCapacitorSpec,
) -> None:
    rc_lowpass_design(resistor, polarized)  # expect-error


def reject_nonpolarized_consumer_for_resistor(resistor: Resistor) -> None:
    requires_nonpolarized(resistor)  # expect-error


def reject_nonpolarized_consumer_for_inductor(inductor: Inductor) -> None:
    requires_nonpolarized(inductor)  # expect-error


def reject_nonpolarized_consumer_for_polarized(
    polarized: PolarizedCapacitor,
) -> None:
    requires_nonpolarized(polarized)  # expect-error


def reject_nonpolarized_consumer_for_diode(diode: Diode) -> None:
    requires_nonpolarized(diode)  # expect-error


def reject_polarized_consumer_for_ceramic(ceramic: CeramicCapacitor) -> None:
    requires_polarized(ceramic)  # expect-error


def reject_polarized_consumer_for_bipolar(
    bipolar: BipolarElectrolyticCapacitor,
) -> None:
    requires_polarized(bipolar)  # expect-error


def reject_polarized_consumer_for_resistor(resistor: Resistor) -> None:
    requires_polarized(resistor)  # expect-error


def reject_polarized_consumer_for_diode(diode: Diode) -> None:
    requires_polarized(diode)  # expect-error


def reject_polarized_for_rlc(
    resistor: ResistorSpec,
    inductor: InductorSpec,
    polarized: PolarizedElectrolyticCapacitorSpec,
) -> None:
    rlc_lowpass_design(resistor, inductor, polarized)  # expect-error


def reject_film_for_polarized(film: FilmCapacitorSpec) -> None:
    half_wave_reservoir(film)  # expect-error


def reject_bipolar_for_polarized(bipolar: BipolarElectrolyticCapacitorSpec) -> None:
    half_wave_reservoir(bipolar)  # expect-error


def reject_ceramic_for_polarized(ceramic: CeramicCapacitorSpec) -> None:
    half_wave_reservoir(ceramic)  # expect-error


def reject_polarized_as_nonpolarized(
    polarized: PolarizedCapacitor,
) -> NonPolarizedCapacitor:
    return polarized  # expect-error


def reject_nonpolarized_as_polarized(
    nonpolarized: NonPolarizedCapacitor,
) -> PolarizedCapacitor:
    return nonpolarized  # expect-error


def reject_bipolar_as_polarized_alias(
    bipolar: BipolarElectrolyticCapacitor,
) -> PolarizedCapacitor:
    return bipolar  # expect-error


def reject_ceramic_as_polarized_alias(
    ceramic: CeramicCapacitor,
) -> PolarizedCapacitor:
    return ceramic  # expect-error


def reject_polarized_as_nonpolarized_interface(
    polarized: PolarizedElectrolyticCapacitor,
) -> None:
    requires_nonpolarized_interface(polarized)  # expect-error


def reject_diode_as_nonpolarized_interface(diode: Diode) -> None:
    requires_nonpolarized_interface(diode)  # expect-error


def reject_ceramic_as_polarized_interface(ceramic: CeramicCapacitor) -> None:
    requires_polarized_interface(ceramic)  # expect-error


def reject_resistor_as_polarized_interface(resistor: Resistor) -> None:
    requires_polarized_interface(resistor)  # expect-error


def reject_resistor_as_capacitor(resistor: Resistor) -> None:
    requires_capacitor(resistor)  # expect-error


def reject_capacitor_as_resistor(capacitor: Capacitor) -> None:
    requires_resistor(capacitor)  # expect-error


def reject_ceramic_as_electrolytic(ceramic: CeramicCapacitor) -> None:
    requires_electrolytic(ceramic)  # expect-error


def reject_film_as_electrolytic(film: FilmCapacitor) -> None:
    requires_electrolytic(film)  # expect-error


def reject_resistor_as_electrolytic(resistor: Resistor) -> None:
    requires_electrolytic(resistor)  # expect-error


def reject_capacitor_spec_as_alias(spec: CapacitorSpec) -> Capacitor:
    return spec  # expect-error


def reject_electrolytic_spec_as_polarized_alias(
    spec: ElectrolyticCapacitorSpec,
) -> PolarizedCapacitor:
    return spec  # expect-error


def reject_spec_as_occurrence(ceramic: CeramicCapacitorSpec) -> CeramicCapacitor:
    return ceramic  # expect-error


def reject_occurrence_as_spec(ceramic: CeramicCapacitor) -> CeramicCapacitorSpec:
    return ceramic  # expect-error


def reject_capacitor_base_as_nonpolarized_def(spec: CapacitorSpec) -> None:
    accept_non_polarized(spec)  # expect-error


def reject_electrolytic_base_as_nonpolarized_def(
    spec: ElectrolyticCapacitorSpec,
) -> None:
    accept_non_polarized(spec)  # expect-error


def reject_electrolytic_base_as_polarized_def(
    spec: ElectrolyticCapacitorSpec,
) -> None:
    accept_polarized(spec)  # expect-error


def reject_occurrence_as_nonpolarized_def(ceramic: CeramicCapacitor) -> None:
    accept_non_polarized(ceramic)  # expect-error


def reject_occurrence_as_polarized_def(
    polarized: PolarizedElectrolyticCapacitor,
) -> None:
    accept_polarized(polarized)  # expect-error
