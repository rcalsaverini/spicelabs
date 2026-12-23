from dimensional import kOhm, nF

from t05_dsl import (
    CeramicCapacitorSpec,
    IdealComparatorSpec,
    IncandescentLampSpec,
    ResistorSpec,
    wien_bridge_oscillator,
)


def rejected() -> None:
    wien_bridge_oscillator(IdealComparatorSpec(), ResistorSpec(10 * kOhm), CeramicCapacitorSpec(10 * nF), ResistorSpec(10 * kOhm), IncandescentLampSpec())  # expect-error
