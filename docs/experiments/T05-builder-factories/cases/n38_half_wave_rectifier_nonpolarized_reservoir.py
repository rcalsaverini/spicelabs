from dimensional import kOhm, nF

from t05_dsl import CeramicCapacitorSpec, DiodeSpec, ResistorSpec, half_wave_rectifier


def rejected() -> None:
    half_wave_rectifier(DiodeSpec(), CeramicCapacitorSpec(100 * nF), ResistorSpec(10 * kOhm))  # expect-error
