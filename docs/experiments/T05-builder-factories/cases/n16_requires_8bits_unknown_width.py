from t05_dsl import Connectable, DACPorts, requires_8bits


def rejected(dac: Connectable[DACPorts[int]]) -> None:
    requires_8bits(dac)  # expect-error
