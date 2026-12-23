from dimensional import kOhm, nF, uF

from t05_dsl import (
    CeramicCapacitorSpec,
    PolarizedElectrolyticCapacitorSpec,
    ResistorSpec,
    timer555_astable,
    voltage_divider,
)


def rejected() -> None:
    timer555_astable(voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm)), ResistorSpec(1 * kOhm), ResistorSpec(68 * kOhm), PolarizedElectrolyticCapacitorSpec(10 * uF), CeramicCapacitorSpec(10 * nF))  # expect-error
