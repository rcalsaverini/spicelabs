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
    BJT,
    NE555,
    BipolarElectrolyticCapacitor,
    BipolarElectrolyticCapacitorSpec,
    Block,
    BlockInstance,
    CapacitorSpec,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ComparatorPorts,
    ComparatorSpec,
    ControlledSink,
    ControlledSinkSpec,
    Diode,
    ElectrolyticCapacitorSpec,
    FilmCapacitor,
    FilmCapacitorSpec,
    IdealComparator,
    IdealComparatorSpec,
    IdealOpAmp,
    IdealOpAmpSpec,
    IncandescentLamp,
    Inductor,
    NE555Spec,
    NPNTransistor,
    OpAmpPorts,
    OpAmpSpec,
    OutputBuffer,
    OutputBufferSpec,
    PhysicalComparator,
    PhysicalOpAmp,
    PNPTransistor,
    PolarizedElectrolyticCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    Resistor,
    ResistorSpec,
    Timer555Ports,
    TimerLatch,
    TimerLatchSpec,
)


def occurrence_Resistor(value: Resistor) -> None:
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_Inductor(value: Inductor) -> None:
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_CeramicCapacitor(value: CeramicCapacitor) -> None:
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_FilmCapacitor(value: FilmCapacitor) -> None:
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_PolarizedElectrolyticCapacitor(value: PolarizedElectrolyticCapacitor) -> None:
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_BipolarElectrolyticCapacitor(value: BipolarElectrolyticCapacitor) -> None:
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_Diode(value: Diode) -> None:
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_IncandescentLamp(value: IncandescentLamp) -> None:
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_NPNTransistor(value: NPNTransistor) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_PNPTransistor(value: PNPTransistor) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_BJT(value: BJT) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_IdealOpAmp(value: IdealOpAmp) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_PhysicalOpAmp(value: PhysicalOpAmp) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_BlockInstance_OpAmpPorts(value: BlockInstance[OpAmpPorts]) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_IdealComparator(value: IdealComparator) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_PhysicalComparator(value: PhysicalComparator) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_BlockInstance_ComparatorPorts(value: BlockInstance[ComparatorPorts]) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_NE555(value: NE555) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_BlockInstance_Timer555Ports(value: BlockInstance[Timer555Ports]) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_TimerLatch(value: TimerLatch) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_OutputBuffer(value: OutputBuffer) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def occurrence_ControlledSink(value: ControlledSink) -> None:
    requires_two_terminals(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized_interface(value)  # E[arg-type|type-var;reportArgumentType]
    requires_resistor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_capacitor(value)  # E[arg-type|type-var;reportArgumentType]
    requires_polarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_nonpolarized(value)  # E[arg-type|type-var;reportArgumentType]
    requires_electrolytic(value)  # E[arg-type|type-var;reportArgumentType]


def definition_CeramicCapacitorSpec(value: CeramicCapacitorSpec) -> None:
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_FilmCapacitorSpec(value: FilmCapacitorSpec) -> None:
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_BipolarElectrolyticCapacitorSpec(value: BipolarElectrolyticCapacitorSpec) -> None:
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_PolarizedElectrolyticCapacitorSpec(
    value: PolarizedElectrolyticCapacitorSpec,
) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_CapacitorSpec(value: CapacitorSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_ElectrolyticCapacitorSpec(value: ElectrolyticCapacitorSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_CeramicCapacitor(value: CeramicCapacitor) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_ResistorSpec(value: ResistorSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_IdealOpAmpSpec(value: IdealOpAmpSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_OpAmpSpec(value: OpAmpSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_Block_OpAmpPorts(value: Block[OpAmpPorts]) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_IdealComparatorSpec(value: IdealComparatorSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_ComparatorSpec(value: ComparatorSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_Block_ComparatorPorts(value: Block[ComparatorPorts]) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_NE555Spec(value: NE555Spec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]


def definition_Block_Timer555Ports(value: Block[Timer555Ports]) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]


def definition_TimerLatchSpec(value: TimerLatchSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_OutputBufferSpec(value: OutputBufferSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]


def definition_ControlledSinkSpec(value: ControlledSinkSpec) -> None:
    accepts_nonpolarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_polarized_def(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_opamp(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_ideal_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_comparator(value)  # E[arg-type|type-var;reportArgumentType]
    accepts_timer(value)  # E[arg-type|type-var;reportArgumentType]
