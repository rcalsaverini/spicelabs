from t05_dsl import CeramicCapacitor, requires_resistor


def rejected(value: CeramicCapacitor) -> None:
    requires_resistor(value)  # expect-error
