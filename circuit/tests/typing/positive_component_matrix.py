"""Explicit cross-product of nominal component and structural port consumers."""

from contract_helpers import (
    accepts_comparator,
    accepts_ideal_comparator,
    accepts_ideal_opamp,
    accepts_nonpolarized_def,
    accepts_opamp,
    accepts_polarized_def,
    accepts_timer,
    requires_capacitor,
    requires_electrolytic,
    requires_nonpolarized,
    requires_nonpolarized_interface,
    requires_polarized,
    requires_polarized_interface,
    requires_resistor,
    requires_two_terminals,
)

from circuit import (
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Block,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ComparatorPorts,
    ComparatorSpec,
    Diode,
    FilmCapacitor,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLamp,
    Inductor,
    NE555Spec,
    OpAmpPorts,
    OpAmpSpec,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    Resistor,
    Timer555Ports,
)


def occurrence_Resistor(value: Resistor) -> None:
    requires_two_terminals(value)
    requires_nonpolarized_interface(value)
    requires_resistor(value)


def occurrence_Inductor(value: Inductor) -> None:
    requires_two_terminals(value)
    requires_nonpolarized_interface(value)


def occurrence_CeramicCapacitor(value: CeramicCapacitor) -> None:
    requires_two_terminals(value)
    requires_nonpolarized_interface(value)
    requires_capacitor(value)
    requires_nonpolarized(value)


def occurrence_FilmCapacitor(value: FilmCapacitor) -> None:
    requires_two_terminals(value)
    requires_nonpolarized_interface(value)
    requires_capacitor(value)
    requires_nonpolarized(value)


def occurrence_PolarizedElectrolyticCapacitor(value: PolarizedElectrolyticCapacitor) -> None:
    requires_two_terminals(value)
    requires_polarized_interface(value)
    requires_capacitor(value)
    requires_polarized(value)
    requires_electrolytic(value)


def occurrence_BipolarElectrolyticCapacitor(value: BipolarElectrolyticCapacitor) -> None:
    requires_two_terminals(value)
    requires_nonpolarized_interface(value)
    requires_capacitor(value)
    requires_nonpolarized(value)
    requires_electrolytic(value)


def occurrence_Diode(value: Diode) -> None:
    requires_two_terminals(value)


def occurrence_IncandescentLamp(value: IncandescentLamp) -> None:
    requires_two_terminals(value)
    requires_nonpolarized_interface(value)


def definition_CeramicCapacitorSpec(value: CeramicCapacitorSpec) -> None:
    accepts_nonpolarized_def(value)


def definition_FilmCapacitorSpec(value: FilmCapacitorSpec) -> None:
    accepts_nonpolarized_def(value)


def definition_BipolarElectrolyticCapacitorSpec(value: BipolarElectrolyticCapacitorSpec) -> None:
    accepts_nonpolarized_def(value)


def definition_PolarizedElectrolyticCapacitorSpec(
    value: PolarizedElectrolyticCapacitorSpec,
) -> None:
    accepts_polarized_def(value)


def definition_IdealOpAmpSpec(value: IdealOpAmpSpec) -> None:
    accepts_ideal_opamp(value)
    accepts_opamp(value)


def definition_OpAmpSpec(value: OpAmpSpec) -> None:
    accepts_opamp(value)


def definition_Block_OpAmpPorts(value: Block[OpAmpPorts]) -> None:
    accepts_opamp(value)


def definition_IdealComparatorSpec(value: IdealComparatorSpec) -> None:
    accepts_ideal_comparator(value)
    accepts_comparator(value)


def definition_ComparatorSpec(value: ComparatorSpec) -> None:
    accepts_comparator(value)


def definition_Block_ComparatorPorts(value: Block[ComparatorPorts]) -> None:
    accepts_comparator(value)


def definition_NE555Spec(value: NE555Spec) -> None:
    accepts_timer(value)


def definition_Block_Timer555Ports(value: Block[Timer555Ports]) -> None:
    accepts_timer(value)
