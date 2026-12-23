"""Positive NPN/PNP, BJT covariance, and active-definition substitutions."""

from typing import assert_type

from dimensional import kOhm, nF, uF

from prototype import (
    BJT,
    BJTPorts,
    BJTSpec,
    BipolarElectrolyticCapacitorSpec,
    CeramicCapacitorSpec,
    ComparatorDef,
    ComparatorPorts,
    ComparatorSpec,
    CompositeComparator,
    CompositeComparatorSpec,
    CompositeOpAmp,
    CompositeOpAmpSpec,
    Connectable,
    FilmCapacitorSpec,
    FunctionalTimer555,
    IdealComparator,
    IdealComparatorSpec,
    IdealOpAmp,
    IdealOpAmpSpec,
    NE555,
    NE555Functional,
    NE555Spec,
    NPNTransistor,
    NPNTransistorSpec,
    NonPolarizedCapacitor,
    OpAmpDef,
    OpAmpPorts,
    OpAmpSpec,
    PNPTransistor,
    PNPTransistorSpec,
    PhysicalComparator,
    PhysicalOpAmp,
    PolarizedCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    Resistor,
    ResistorSpec,
    Timer555Def,
    Timer555Ports,
    comparator_ports,
    npn_stage,
    opamp_ports,
    pnp_stage,
    requires_bjt,
    requires_comparator,
    requires_ideal_comparator,
    requires_ideal_opamp,
    requires_npn,
    requires_opamp,
    requires_pnp,
    requires_timer555,
    timer555_astable_parts,
    timer555_ports,
)


def bjt_covariance(
    npn: NPNTransistor,
    pnp: PNPTransistor,
    generic: BJT,
) -> None:
    assert_type(npn, NPNTransistor)
    assert_type(pnp, PNPTransistor)
    assert_type(generic, BJT)
    assert_type(npn.ports, BJTPorts)
    assert_type(pnp.ports, BJTPorts)
    assert_type(generic.ports, BJTPorts)
    assert_type(requires_bjt(npn), BJTSpec)
    assert_type(requires_bjt(pnp), BJTSpec)
    assert_type(requires_bjt(generic), BJTSpec)
    assert_type(requires_npn(npn), NPNTransistorSpec)
    assert_type(requires_pnp(pnp), PNPTransistorSpec)


def bjt_instances() -> None:
    npn_spec = NPNTransistorSpec(part="BC547A")
    pnp_spec = PNPTransistorSpec(part="BC557")
    generic_spec = BJTSpec(part="2N2222")
    npn = npn_spec.instantiate("Q1")
    pnp = pnp_spec.instantiate("Q2")
    generic = generic_spec.instantiate("Q3")
    assert_type(npn.definition, NPNTransistorSpec)
    assert_type(pnp.definition, PNPTransistorSpec)
    assert_type(generic.definition, BJTSpec)
    bjt_covariance(npn, pnp, generic)
    assert_type(npn_stage(npn_spec), NPNTransistor)
    assert_type(pnp_stage(pnp_spec), PNPTransistor)


def opamp_instances() -> None:
    ideal = IdealOpAmpSpec().instantiate("U1")
    physical = OpAmpSpec("OPA197").instantiate("U2")
    composite = CompositeOpAmpSpec().instantiate("U3")
    assert_type(ideal, IdealOpAmp)
    assert_type(physical, PhysicalOpAmp)
    assert_type(composite, CompositeOpAmp)
    assert_type(ideal.ports, OpAmpPorts)
    assert_type(physical.ports, OpAmpPorts)
    assert_type(composite.ports, OpAmpPorts)
    assert_type(ideal.definition, IdealOpAmpSpec)
    assert_type(physical.definition, OpAmpSpec)
    assert_type(composite.definition, CompositeOpAmpSpec)


def comparator_instances() -> None:
    ideal = IdealComparatorSpec().instantiate("U1")
    physical = ComparatorSpec("LM393").instantiate("U2")
    composite = CompositeComparatorSpec().instantiate("U3")
    assert_type(ideal, IdealComparator)
    assert_type(physical, PhysicalComparator)
    assert_type(composite, CompositeComparator)
    assert_type(ideal.ports, ComparatorPorts)
    assert_type(physical.ports, ComparatorPorts)
    assert_type(composite.ports, ComparatorPorts)


def timer_instances() -> None:
    ic = NE555Spec().instantiate("U1")
    functional = NE555Functional().instantiate("U2")
    assert_type(ic, NE555)
    assert_type(functional, FunctionalTimer555)
    assert_type(ic.ports, Timer555Ports)
    assert_type(functional.ports, Timer555Ports)
    assert_type(ic.definition, NE555Spec)
    assert_type(functional.definition, NE555Functional)


def definition_substitutions() -> None:
    ideal_opamp_def: OpAmpDef = IdealOpAmpSpec()
    physical_opamp_def: OpAmpDef = OpAmpSpec("OPA197")
    composite_opamp_def: OpAmpDef = CompositeOpAmpSpec()
    ideal_comparator_def: ComparatorDef = IdealComparatorSpec()
    physical_comparator_def: ComparatorDef = ComparatorSpec("LM393")
    composite_comparator_def: ComparatorDef = CompositeComparatorSpec()
    ic_timer_def: Timer555Def = NE555Spec()
    functional_timer_def: Timer555Def = NE555Functional()

    assert_type(opamp_ports(ideal_opamp_def), OpAmpPorts)
    assert_type(opamp_ports(physical_opamp_def), OpAmpPorts)
    assert_type(opamp_ports(composite_opamp_def), OpAmpPorts)
    assert_type(comparator_ports(ideal_comparator_def), ComparatorPorts)
    assert_type(comparator_ports(physical_comparator_def), ComparatorPorts)
    assert_type(comparator_ports(composite_comparator_def), ComparatorPorts)
    assert_type(timer555_ports(ic_timer_def), Timer555Ports)
    assert_type(timer555_ports(functional_timer_def), Timer555Ports)


def active_consumers() -> None:
    requires_ideal_opamp(IdealOpAmpSpec())
    requires_opamp(IdealOpAmpSpec())
    requires_opamp(OpAmpSpec("OPA197"))
    requires_opamp(CompositeOpAmpSpec())
    requires_ideal_comparator(IdealComparatorSpec())
    requires_comparator(IdealComparatorSpec())
    requires_comparator(ComparatorSpec("LM393"))
    requires_comparator(CompositeComparatorSpec())
    requires_timer555(NE555Spec())
    requires_timer555(NE555Functional())


def astable_substitutions() -> None:
    ra = ResistorSpec(1 * kOhm)
    rb = ResistorSpec(68 * kOhm)
    timing = PolarizedElectrolyticCapacitorSpec(10 * uF)
    control = CeramicCapacitorSpec(10 * nF)
    film = FilmCapacitorSpec(1 * uF)
    bipolar = BipolarElectrolyticCapacitorSpec(1 * uF)

    ic_parts = timer555_astable_parts(NE555Spec(), ra, rb, timing, control)
    functional_parts = timer555_astable_parts(
        NE555Functional(), ra, rb, timing, control
    )
    film_parts = timer555_astable_parts(NE555Spec(), ra, rb, timing, film)
    bipolar_parts = timer555_astable_parts(
        NE555Functional(), ra, rb, timing, bipolar
    )

    assert_type(ic_parts.timer, Connectable[Timer555Ports])
    assert_type(functional_parts.timer, Connectable[Timer555Ports])
    assert_type(ic_parts.ra, Resistor)
    assert_type(ic_parts.rb, Resistor)
    assert_type(ic_parts.timing_cap, PolarizedCapacitor)
    assert_type(ic_parts.control_cap, NonPolarizedCapacitor)
    assert_type(functional_parts.timing_cap, PolarizedCapacitor)
    assert_type(functional_parts.control_cap, NonPolarizedCapacitor)
    assert_type(film_parts.control_cap, NonPolarizedCapacitor)
    assert_type(bipolar_parts.control_cap, NonPolarizedCapacitor)
