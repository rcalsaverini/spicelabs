from t05_dsl import CeramicCapacitor, requires_polarized


def rejected(value: CeramicCapacitor) -> None:
    requires_polarized(value)  # expect-error
