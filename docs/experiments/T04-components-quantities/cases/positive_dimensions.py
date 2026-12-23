"""Positive real-dimensional annotations and constructor-compatible forms."""

from typing import assert_type

from dimensional import (
    Capacitance,
    Current,
    Inductance,
    Power,
    Resistance,
    Time,
    V,
    Voltage,
    kOhm,
    mA,
    mH,
    mW,
    nF,
    uF,
    uH,
)

from prototype import (
    BJTSpec,
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitorSpec,
    ComparatorSpec,
    DiodeSpec,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    InductorSpec,
    NE555Spec,
    NPNTransistorSpec,
    OpAmpSpec,
    PNPTransistorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
)


def accepted_component_specs() -> None:
    resistor = ResistorSpec(10 * kOhm, tolerance=0.05, rated_power=250 * mW)
    inductor = InductorSpec(10 * mH, tolerance=0.1)
    ceramic = CeramicCapacitorSpec(
        100 * nF, rated_voltage=50 * V, tolerance=0.1, dielectric="X7R"
    )
    film = FilmCapacitorSpec(1 * uF, rated_voltage=63 * V, tolerance=0.05)
    polarized = PolarizedElectrolyticCapacitorSpec(10 * uF, rated_voltage=25 * V)
    bipolar = BipolarElectrolyticCapacitorSpec(10 * uF, tolerance=0.2)
    diode = DiodeSpec(
        part="1N4148", max_reverse_voltage=100 * V, max_forward_current=200 * mA
    )

    assert_type(resistor, ResistorSpec)
    assert_type(resistor.resistance, Resistance)
    assert_type(resistor.rated_power, Power | None)
    assert_type(resistor.tolerance, float | None)
    assert_type(inductor, InductorSpec)
    assert_type(inductor.inductance, Inductance)
    assert_type(ceramic, CeramicCapacitorSpec)
    assert_type(ceramic.capacitance, Capacitance)
    assert_type(ceramic.rated_voltage, Voltage | None)
    assert_type(ceramic.dielectric, str | None)
    assert_type(film, FilmCapacitorSpec)
    assert_type(polarized, PolarizedElectrolyticCapacitorSpec)
    assert_type(bipolar, BipolarElectrolyticCapacitorSpec)
    assert_type(diode, DiodeSpec)
    assert_type(diode.part, str | None)
    assert_type(diode.max_reverse_voltage, Voltage | None)
    assert_type(diode.max_forward_current, Current | None)


def inferred_quantities() -> None:
    assert_type(10 * kOhm, Resistance)
    assert_type(10 * mH, Inductance)
    assert_type(10 * uH, Inductance)
    assert_type(100 * nF, Capacitance)
    assert_type(10 * uF, Capacitance)
    assert_type(50 * V, Voltage)
    assert_type(250 * mW, Power)
    assert_type(200 * mA, Current)
    assert_type(100 * nF + 100 * nF, Capacitance)
    assert_type(5 * V / (10 * kOhm), Current)
    assert_type(10 * kOhm * 100 * nF, Time)
    assert_type(5 * V * 200 * mA, Power)


def constructor_forms() -> None:
    assert_type(ResistorSpec(10 * kOhm), ResistorSpec)
    assert_type(ResistorSpec(10 * kOhm, 0.05), ResistorSpec)
    assert_type(ResistorSpec(10 * kOhm, 0.05, 250 * mW), ResistorSpec)
    assert_type(ResistorSpec(resistance=10 * kOhm, rated_power=250 * mW), ResistorSpec)
    assert_type(InductorSpec(10 * mH), InductorSpec)
    assert_type(InductorSpec(10 * mH, 0.1), InductorSpec)
    assert_type(CeramicCapacitorSpec(100 * nF), CeramicCapacitorSpec)
    assert_type(CeramicCapacitorSpec(100 * nF, 50 * V), CeramicCapacitorSpec)
    assert_type(CeramicCapacitorSpec(100 * nF, 50 * V, 0.1), CeramicCapacitorSpec)
    assert_type(
        CeramicCapacitorSpec(100 * nF, 50 * V, 0.1, "X7R"), CeramicCapacitorSpec
    )
    assert_type(CeramicCapacitorSpec(100 * nF, dielectric="X7R"), CeramicCapacitorSpec)
    assert_type(FilmCapacitorSpec(100 * nF), FilmCapacitorSpec)
    assert_type(FilmCapacitorSpec(100 * nF, 50 * V, 0.05), FilmCapacitorSpec)
    assert_type(
        PolarizedElectrolyticCapacitorSpec(10 * uF), PolarizedElectrolyticCapacitorSpec
    )
    assert_type(
        BipolarElectrolyticCapacitorSpec(10 * uF), BipolarElectrolyticCapacitorSpec
    )
    assert_type(DiodeSpec(), DiodeSpec)
    assert_type(DiodeSpec("1N4148", 100 * V, 200 * mA), DiodeSpec)
    assert_type(BJTSpec(), BJTSpec)
    assert_type(BJTSpec("2N2222"), BJTSpec)
    assert_type(NPNTransistorSpec(), NPNTransistorSpec)
    assert_type(NPNTransistorSpec(part="BC547A"), NPNTransistorSpec)
    assert_type(PNPTransistorSpec(part="BC557"), PNPTransistorSpec)
    assert_type(IdealOpAmpSpec(), IdealOpAmpSpec)
    assert_type(OpAmpSpec("OPA197"), OpAmpSpec)
    assert_type(IdealComparatorSpec(), IdealComparatorSpec)
    assert_type(ComparatorSpec("LM393"), ComparatorSpec)
    assert_type(NE555Spec(), NE555Spec)
    assert_type(NE555Spec("NE555P"), NE555Spec)
