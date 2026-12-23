from t05_dsl import CeramicCapacitor


def rejected(value: CeramicCapacitor) -> None:
    _ = value.ports.positive  # expect-error
