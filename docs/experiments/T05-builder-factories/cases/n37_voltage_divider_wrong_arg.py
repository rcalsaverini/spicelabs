from dimensional import kOhm, nF

from t05_dsl import CeramicCapacitorSpec, ResistorSpec, voltage_divider


def rejected() -> None:
    voltage_divider(CeramicCapacitorSpec(100 * nF), ResistorSpec(10 * kOhm))  # expect-error
