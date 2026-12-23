from dimensional import kOhm, nF, uF

from t05_dsl import CeramicCapacitorSpec, NE555Spec, ResistorSpec, timer555_astable


def rejected() -> None:
    timer555_astable(NE555Spec(), ResistorSpec(1 * kOhm), ResistorSpec(68 * kOhm), CeramicCapacitorSpec(10 * uF), CeramicCapacitorSpec(10 * nF))  # expect-error
