"""Positive capacitor technology/interface matrix and alias covariance."""

from typing import assert_type

from dimensional import Capacitance, V, Voltage, kOhm, mH, nF, uF

from prototype import (
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Capacitor,
    CapacitorSpec,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ElectrolyticCapacitorSpec,
    FilmCapacitor,
    FilmCapacitorSpec,
    Inductor,
    InductorSpec,
    NonPolarizedCapacitor,
    NonPolarizedCapacitorDef,
    NonPolarizedPorts,
    PolarizedCapacitor,
    PolarizedCapacitorDef,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Port,
    Resistor,
    ResistorSpec,
    accept_non_polarized,
    accept_polarized,
    half_wave_reservoir,
    nominal_parallel_capacitance,
    rc_lowpass_design,
    rlc_lowpass_design,
    requires_capacitor,
    requires_electrolytic,
    requires_nonpolarized,
    requires_polarized,
)

ceramic_spec = CeramicCapacitorSpec(
    100 * nF, rated_voltage=50 * V, tolerance=0.1, dielectric="X7R"
)
film_spec = FilmCapacitorSpec(1 * uF, rated_voltage=63 * V, tolerance=0.05)
polarized_spec = PolarizedElectrolyticCapacitorSpec(10 * uF, rated_voltage=25 * V)
bipolar_spec = BipolarElectrolyticCapacitorSpec(10 * uF, tolerance=0.2)
base_spec = CapacitorSpec(100 * nF)
electrolytic_base_spec = ElectrolyticCapacitorSpec(10 * uF)

ceramic = ceramic_spec.instantiate("C1")
film = film_spec.instantiate("C2")
polarized = polarized_spec.instantiate("C3")
bipolar = bipolar_spec.instantiate("C4")

assert_type(ceramic_spec, CeramicCapacitorSpec)
assert_type(film_spec, FilmCapacitorSpec)
assert_type(polarized_spec, PolarizedElectrolyticCapacitorSpec)
assert_type(bipolar_spec, BipolarElectrolyticCapacitorSpec)
assert_type(base_spec, CapacitorSpec)
assert_type(electrolytic_base_spec, ElectrolyticCapacitorSpec)
assert_type(base_spec.capacitance, Capacitance)
assert_type(base_spec.rated_voltage, Voltage | None)
assert_type(base_spec.tolerance, float | None)

assert_type(ceramic, CeramicCapacitor)
assert_type(ceramic.definition, CeramicCapacitorSpec)
assert_type(ceramic.definition.capacitance, Capacitance)
assert_type(ceramic.definition.dielectric, str | None)
assert_type(ceramic.ports, NonPolarizedPorts)
assert_type(ceramic.ports.terminals, tuple[Port, Port])
assert_type(film, FilmCapacitor)
assert_type(film.definition, FilmCapacitorSpec)
assert_type(film.ports, NonPolarizedPorts)
assert_type(polarized, PolarizedElectrolyticCapacitor)
assert_type(polarized.definition, PolarizedElectrolyticCapacitorSpec)
assert_type(polarized.ports, PolarizedPorts)
assert_type(polarized.ports.positive, Port)
assert_type(polarized.ports.negative, Port)
assert_type(polarized.ports.terminals, tuple[Port, Port])
assert_type(bipolar, BipolarElectrolyticCapacitor)
assert_type(bipolar.definition, BipolarElectrolyticCapacitorSpec)
assert_type(bipolar.ports, NonPolarizedPorts)


def common_capacitor_fields(capacitor: Capacitor) -> None:
    assert_type(capacitor, Capacitor)
    assert_type(capacitor.definition, CapacitorSpec)
    assert_type(capacitor.definition.capacitance, Capacitance)
    assert_type(capacitor.definition.rated_voltage, Voltage | None)
    assert_type(capacitor.definition.tolerance, float | None)


def non_polarized_fields(capacitor: NonPolarizedCapacitor) -> None:
    assert_type(capacitor, NonPolarizedCapacitor)
    assert_type(capacitor.ports, NonPolarizedPorts)


def polarized_fields(capacitor: PolarizedCapacitor) -> None:
    assert_type(capacitor, PolarizedCapacitor)
    assert_type(capacitor.ports, PolarizedPorts)


def covariance_matrix(
    ceramic: CeramicCapacitor,
    film: FilmCapacitor,
    polarized: PolarizedElectrolyticCapacitor,
    bipolar: BipolarElectrolyticCapacitor,
) -> None:
    common_capacitor_fields(ceramic)
    common_capacitor_fields(film)
    common_capacitor_fields(polarized)
    common_capacitor_fields(bipolar)
    non_polarized_fields(ceramic)
    non_polarized_fields(film)
    non_polarized_fields(bipolar)
    polarized_fields(polarized)


def interface_consumers(
    ceramic: CeramicCapacitor,
    film: FilmCapacitor,
    polarized: PolarizedElectrolyticCapacitor,
    bipolar: BipolarElectrolyticCapacitor,
) -> None:
    requires_capacitor(ceramic)
    requires_capacitor(film)
    requires_capacitor(polarized)
    requires_capacitor(bipolar)
    requires_nonpolarized(ceramic)
    requires_nonpolarized(film)
    requires_nonpolarized(bipolar)
    requires_polarized(polarized)
    assert_type(requires_nonpolarized(ceramic), NonPolarizedPorts)
    assert_type(requires_polarized(polarized), PolarizedPorts)
    assert_type(requires_capacitor(polarized), CapacitorSpec)


def electrolytic_consumers(
    polarized: PolarizedElectrolyticCapacitor,
    bipolar: BipolarElectrolyticCapacitor,
) -> None:
    assert_type(requires_electrolytic(polarized), ElectrolyticCapacitorSpec)
    assert_type(requires_electrolytic(bipolar), ElectrolyticCapacitorSpec)


def accepts_nonpolarized_definition(
    definition: NonPolarizedCapacitorDef,
) -> NonPolarizedCapacitor:
    return accept_non_polarized(definition)


def accepts_polarized_definition(
    definition: PolarizedCapacitorDef,
) -> PolarizedCapacitor:
    return accept_polarized(definition)


def factories_and_widening() -> None:
    ceramic_parts = rc_lowpass_design(ResistorSpec(10 * kOhm), ceramic_spec)
    film_parts = rc_lowpass_design(ResistorSpec(10 * kOhm), film_spec)
    bipolar_parts = rc_lowpass_design(ResistorSpec(10 * kOhm), bipolar_spec)
    rlc_ceramic = rlc_lowpass_design(
        ResistorSpec(100 * kOhm), InductorSpec(10 * mH), ceramic_spec
    )
    rlc_film = rlc_lowpass_design(
        ResistorSpec(100 * kOhm), InductorSpec(10 * mH), film_spec
    )
    rlc_bipolar = rlc_lowpass_design(
        ResistorSpec(100 * kOhm), InductorSpec(10 * mH), bipolar_spec
    )

    assert_type(ceramic_parts.resistor, Resistor)
    assert_type(ceramic_parts.capacitor, NonPolarizedCapacitor)
    assert_type(ceramic_parts.capacitor.definition, CapacitorSpec)
    assert_type(ceramic_parts.capacitor.definition.capacitance, Capacitance)
    assert_type(film_parts.capacitor, NonPolarizedCapacitor)
    assert_type(bipolar_parts.capacitor, NonPolarizedCapacitor)
    assert_type(rlc_ceramic.resistor, Resistor)
    assert_type(rlc_ceramic.inductor, Inductor)
    assert_type(rlc_ceramic.capacitor, NonPolarizedCapacitor)
    assert_type(rlc_film.capacitor, NonPolarizedCapacitor)
    assert_type(rlc_bipolar.capacitor, NonPolarizedCapacitor)

    assert_type(accept_non_polarized(ceramic_spec), NonPolarizedCapacitor)
    assert_type(accept_non_polarized(film_spec), NonPolarizedCapacitor)
    assert_type(accept_non_polarized(bipolar_spec), NonPolarizedCapacitor)
    assert_type(accept_polarized(polarized_spec), PolarizedCapacitor)
    assert_type(accepts_nonpolarized_definition(film_spec), NonPolarizedCapacitor)
    assert_type(accepts_polarized_definition(polarized_spec), PolarizedCapacitor)
    assert_type(half_wave_reservoir(polarized_spec), PolarizedCapacitor)
    assert_type(
        accept_non_polarized(bipolar_spec).definition, CapacitorSpec
    )
    assert_type(accept_polarized(polarized_spec).ports.positive, Port)

    assert_type(nominal_parallel_capacitance(ceramic, film), Capacitance)
    assert_type(nominal_parallel_capacitance(ceramic, polarized), Capacitance)
    assert_type(nominal_parallel_capacitance(film, bipolar), Capacitance)
