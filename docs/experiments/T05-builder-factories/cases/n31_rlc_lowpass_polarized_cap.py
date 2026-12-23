from dimensional import Ohm, mH, uF

from t05_dsl import InductorSpec, PolarizedElectrolyticCapacitorSpec, ResistorSpec, rlc_lowpass


def rejected() -> None:
    rlc_lowpass(ResistorSpec(100 * Ohm), InductorSpec(10 * mH), PolarizedElectrolyticCapacitorSpec(10 * uF))  # expect-error
