from t05_dsl import PolarizedElectrolyticCapacitor, requires_nonpolarized


def rejected(value: PolarizedElectrolyticCapacitor) -> None:
    requires_nonpolarized(value)  # expect-error
