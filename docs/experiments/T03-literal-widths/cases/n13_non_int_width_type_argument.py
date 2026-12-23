"""Negative T03: the N: int upper bound rejects non-integer width types."""

from t03_widths import DACPorts, Port, PortVector


def rejected_vector(value: PortVector[Port, str]) -> None:  # expect-error
    pass


def rejected_dac(value: DACPorts[str]) -> None:  # expect-error
    pass
