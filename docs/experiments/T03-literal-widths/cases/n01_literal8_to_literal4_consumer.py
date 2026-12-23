"""Negative T03: an 8-bit DAC cannot satisfy a 4-bit consumer."""

from typing import Literal

from t03_widths import Block, DACPorts, requires_4bits


def rejected(block: Block[DACPorts[Literal[8]]]) -> None:
    requires_4bits(block)  # expect-error
