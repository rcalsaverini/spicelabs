"""Negative T03: unknown-width DAC cannot satisfy an 8-bit consumer."""

from t03_widths import Connectable, DACPorts, requires_8bits


def rejected(dac: Connectable[DACPorts[int]]) -> None:
    requires_8bits(dac)  # expect-error
