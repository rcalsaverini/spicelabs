"""Negative T03: unknown-width DAC cannot satisfy a 4-bit consumer."""

from t03_widths import Connectable, DACPorts, requires_4bits


def rejected(dac: Connectable[DACPorts[int]]) -> None:
    requires_4bits(dac)  # expect-error
