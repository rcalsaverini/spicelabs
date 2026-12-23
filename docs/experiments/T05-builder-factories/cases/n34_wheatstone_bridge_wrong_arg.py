from dimensional import kOhm, nF

from t05_dsl import CeramicCapacitorSpec, ResistorSpec, wheatstone_bridge


def rejected() -> None:
    wheatstone_bridge(CeramicCapacitorSpec(100 * nF), ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))  # expect-error
