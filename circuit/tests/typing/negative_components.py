"""Exact occurrence aliases, nominal specification families and physical units."""

from contract_helpers import (
    accepts_capacitor_def,
    accepts_two_terminal_def,
    requires_electrolytic,
    requires_npn,
    requires_two_terminal_resistance,
)
from dimensional import Ohm, V, kOhm, mA, nF, uH

from circuit import (
    BJT,
    BipolarElectrolyticCapacitorSpec,
    BJTPorts,
    Capacitor,
    CapacitorSpec,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    Diode,
    DiodeSpec,
    ElectrolyticCapacitorSpec,
    FilmCapacitorSpec,
    Inductor,
    InductorSpec,
    NonPolarizedCapacitor,
    NPNTransistor,
    NPNTransistorSpec,
    PNPTransistor,
    PolarizedCapacitor,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Reified,
    Resistor,
    ResistorSpec,
)


def reject_primitive_alias_calls() -> None:
    Resistor()  # E[operator;reportCallIssue]
    CeramicCapacitor()  # E[operator;reportCallIssue]


def reject_alias_instance_check(value: Resistor, other: CeramicCapacitor) -> None:
    isinstance(value, Resistor)  # E[misc|arg-type;reportArgumentType]
    isinstance(other, CeramicCapacitor)  # E[misc|arg-type;reportArgumentType]


def reject_wrong_terminal(value: CeramicCapacitor) -> None:
    _ = value.ports.positive  # E[attr-defined;reportAttributeAccessIssue]


def reject_capacitor_to_ceramic(value: Capacitor) -> CeramicCapacitor:
    return value  # E[return-value;reportReturnType]


def reject_nonpolarized_to_polarized(value: NonPolarizedCapacitor) -> PolarizedCapacitor:
    return value  # E[return-value;reportReturnType]


def reject_polarized_to_nonpolarized(value: PolarizedCapacitor) -> NonPolarizedCapacitor:
    return value  # E[return-value;reportReturnType]


def reject_nonpolarized_to_ceramic(value: NonPolarizedCapacitor) -> CeramicCapacitor:
    return value  # E[return-value;reportReturnType]


def reject_resistor_to_inductor(value: Resistor) -> Inductor:
    return value  # E[return-value;reportReturnType]


def reject_wrong_specification(value: CeramicCapacitor) -> CeramicCapacitorSpec:
    return value  # E[return-value;reportReturnType]


def reject_definition_to_occurrence(value: CeramicCapacitorSpec) -> CeramicCapacitor:
    return value  # E[return-value;reportReturnType]


def reject_bjt_narrowing(value: BJT) -> NPNTransistor:
    return value  # E[return-value;reportReturnType]


def reject_pnp_as_npn(value: PNPTransistor) -> None:
    requires_npn(value)  # E[arg-type;reportArgumentType]


def reject_generic_as_npn(value: Reified[NPNTransistorSpec, PolarizedPorts]) -> None:
    requires_npn(value)  # E[arg-type;reportArgumentType]


def reject_family_declarations(
    capacitor: CapacitorSpec, electrolytic: ElectrolyticCapacitorSpec,
) -> None:
    accepts_capacitor_def(capacitor)  # E[arg-type;reportArgumentType]
    accepts_capacitor_def(electrolytic)  # E[arg-type;reportArgumentType]
    accepts_two_terminal_def(capacitor)  # E[arg-type;reportArgumentType]


def reject_wrong_axes(
    capacitor: CeramicCapacitor, diode: Diode, resistor: Reified[ResistorSpec, BJTPorts],
) -> None:
    requires_two_terminal_resistance(capacitor)  # E[type-var|arg-type;reportArgumentType]
    requires_two_terminal_resistance(diode)  # E[type-var|arg-type;reportArgumentType]
    requires_two_terminal_resistance(resistor)  # E[arg-type;reportArgumentType]
    requires_electrolytic(capacitor)  # E[arg-type;reportArgumentType]


def reject_resistance_dimensions() -> None:
    ResistorSpec(5 * V)  # E[arg-type;reportArgumentType]
    ResistorSpec(5.0)  # E[arg-type;reportArgumentType]
    ResistorSpec(10 * uH)  # E[arg-type;reportArgumentType]


def reject_inductance_dimensions() -> None:
    InductorSpec(5 * V)  # E[arg-type;reportArgumentType]
    InductorSpec(10 * nF)  # E[arg-type;reportArgumentType]
    InductorSpec(10 * kOhm)  # E[arg-type;reportArgumentType]


def reject_capacitance_dimensions() -> None:
    CeramicCapacitorSpec(10 * kOhm)  # E[arg-type;reportArgumentType]
    CeramicCapacitorSpec(100.0)  # E[arg-type;reportArgumentType]
    FilmCapacitorSpec(10 * uH)  # E[arg-type;reportArgumentType]
    FilmCapacitorSpec(5 * V)  # E[arg-type;reportArgumentType]
    PolarizedElectrolyticCapacitorSpec(5 * V)  # E[arg-type;reportArgumentType]
    BipolarElectrolyticCapacitorSpec(5 * V)  # E[arg-type;reportArgumentType]


def reject_rating_dimensions() -> None:
    CeramicCapacitorSpec(100 * nF, rated_voltage=5 * Ohm)  # E[arg-type;reportArgumentType]
    CeramicCapacitorSpec(100 * nF, tolerance=5 * V)  # E[arg-type;reportArgumentType]
    ResistorSpec(10 * kOhm, rated_power=5 * V)  # E[arg-type;reportArgumentType]
    DiodeSpec(max_reverse_voltage=5 * Ohm)  # E[arg-type;reportArgumentType]
    DiodeSpec(max_reverse_voltage=200 * mA)  # E[arg-type;reportArgumentType]
    DiodeSpec(max_forward_current=5 * V)  # E[arg-type;reportArgumentType]


def reject_incompatible_quantity_arithmetic() -> None:
    _ = 5 * V + 10 * Ohm  # E[operator;reportOperatorIssue]
