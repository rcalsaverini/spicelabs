from dimensional import uF

from t05_dsl import PolarizedElectrolyticCapacitorSpec, ResistorSpec, rc_lowpass


def rejected(resistor: ResistorSpec) -> None:
    rc_lowpass(resistor, PolarizedElectrolyticCapacitorSpec(10 * uF))  # expect-error
