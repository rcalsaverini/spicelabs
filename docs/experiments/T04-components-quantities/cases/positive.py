"""Positive alias, covariance, substitution, and dimensional inference probes."""

from typing import assert_type

from dimensional import Capacitance, Current, Inductance, Resistance, V, kOhm, nF, uF, uH

from prototype import (
    BJTPorts,
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Capacitor,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ComparatorSpec,
    Definition,
    Diode,
    DiodePorts,
    DiodeSpec,
    ElectrolyticCapacitorSpec,
    FilmCapacitor,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    Inductor,
    InductorSpec,
    NE555Functional,
    NE555Spec,
    NPNTransistor,
    NPNTransistorSpec,
    NonPolarizedCapacitor,
    NonPolarizedPorts,
    OpAmpSpec,
    PNPTransistor,
    PNPTransistorSpec,
    Port,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Resistor,
    ResistorSpec,
    accept_non_polarized,
    accept_polarized,
    nominal_parallel_capacitance,
    requires_bjt,
    requires_comparator,
    requires_electrolytic,
    requires_ideal_comparator,
    requires_ideal_opamp,
    requires_npn,
    requires_opamp,
    requires_resistor,
    requires_timer555,
    requires_two_terminals,
)


def instantiate[I](name: str, definition: Definition[I]) -> I:
    return definition.instantiate(name)


resistor_spec = ResistorSpec(10 * kOhm)
inductor_spec = InductorSpec(10 * uH)
ceramic_spec = CeramicCapacitorSpec(100 * nF, rated_voltage=50 * V)
film_spec = FilmCapacitorSpec(100 * nF)
polarized_spec = PolarizedElectrolyticCapacitorSpec(10 * uF)
bipolar_spec = BipolarElectrolyticCapacitorSpec(10 * uF)

resistor = instantiate("R1", resistor_spec)
inductor = instantiate("L1", inductor_spec)
ceramic = instantiate("C1", ceramic_spec)
film = instantiate("C2", film_spec)
polarized = instantiate("C3", polarized_spec)
bipolar = instantiate("C4", bipolar_spec)
diode = instantiate("D1", DiodeSpec())
npn = instantiate("Q1", NPNTransistorSpec())
pnp = instantiate("Q2", PNPTransistorSpec())

assert_type(resistor, Resistor)
assert_type(resistor.definition, ResistorSpec)
assert_type(resistor.ports, NonPolarizedPorts)
assert_type(inductor, Inductor)
assert_type(inductor.definition, InductorSpec)
assert_type(ceramic, CeramicCapacitor)
assert_type(ceramic.definition, CeramicCapacitorSpec)
assert_type(ceramic.ports, NonPolarizedPorts)
assert_type(film, FilmCapacitor)
assert_type(film.definition, FilmCapacitorSpec)
assert_type(polarized, PolarizedElectrolyticCapacitor)
assert_type(polarized.definition, PolarizedElectrolyticCapacitorSpec)
assert_type(polarized.ports, PolarizedPorts)
assert_type(bipolar, BipolarElectrolyticCapacitor)
assert_type(bipolar.definition, BipolarElectrolyticCapacitorSpec)
assert_type(bipolar.ports, NonPolarizedPorts)
assert_type(diode, Diode)
assert_type(diode.ports, DiodePorts)
assert_type(npn, NPNTransistor)
assert_type(npn.ports, BJTPorts)
assert_type(pnp, PNPTransistor)

assert_type(accept_non_polarized(ceramic_spec), NonPolarizedCapacitor)
assert_type(accept_non_polarized(film_spec), NonPolarizedCapacitor)
assert_type(accept_non_polarized(bipolar_spec), NonPolarizedCapacitor)
assert_type(accept_polarized(polarized_spec).ports, PolarizedPorts)


def broad_capacitors(
    ceramic: CeramicCapacitor,
    film: FilmCapacitor,
    polarized: PolarizedElectrolyticCapacitor,
    bipolar: BipolarElectrolyticCapacitor,
) -> None:
    broad: tuple[Capacitor, Capacitor, Capacitor, Capacitor] = (
        ceramic,
        film,
        polarized,
        bipolar,
    )
    assert_type(broad[0].definition.capacitance, Capacitance)
    assert_type(nominal_parallel_capacitance(ceramic, polarized), Capacitance)
    non_polarized: tuple[NonPolarizedCapacitor, ...] = (ceramic, film, bipolar)
    assert_type(non_polarized[0].ports, NonPolarizedPorts)
    assert_type(requires_electrolytic(polarized), ElectrolyticCapacitorSpec)
    assert_type(requires_electrolytic(bipolar), ElectrolyticCapacitorSpec)


def structural_two_terminal_consumers() -> None:
    assert_type(requires_two_terminals(resistor), tuple[Port, Port])
    assert_type(requires_two_terminals(inductor), tuple[Port, Port])
    assert_type(requires_two_terminals(ceramic), tuple[Port, Port])
    assert_type(requires_two_terminals(film), tuple[Port, Port])
    assert_type(requires_two_terminals(polarized), tuple[Port, Port])
    assert_type(requires_two_terminals(bipolar), tuple[Port, Port])
    assert_type(requires_two_terminals(diode), tuple[Port, Port])


def exact_and_broad_active_definitions() -> None:
    requires_resistor(resistor)
    requires_npn(npn)
    requires_bjt(npn)
    requires_bjt(pnp)
    requires_ideal_opamp(IdealOpAmpSpec())
    requires_opamp(IdealOpAmpSpec())
    requires_opamp(OpAmpSpec("OPA197"))
    requires_ideal_comparator(IdealComparatorSpec())
    requires_comparator(IdealComparatorSpec())
    requires_comparator(ComparatorSpec("LM393"))
    requires_timer555(NE555Spec())
    requires_timer555(NE555Functional())


assert_type(5 * V / (10 * kOhm), Current)
assert_type(100 * nF + 100 * nF, Capacitance)
assert_type(10 * kOhm, Resistance)
assert_type(10 * uH, Inductance)
