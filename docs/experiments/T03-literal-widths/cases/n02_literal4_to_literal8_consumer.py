"""Negative T03: a 4-bit DAC cannot satisfy an 8-bit consumer."""

from typing import Literal

from t03_widths import Block, DACPorts, requires_8bits


def rejected(block: Block[DACPorts[Literal[4]]]) -> None:
    requires_8bits(block)  # expect-error
