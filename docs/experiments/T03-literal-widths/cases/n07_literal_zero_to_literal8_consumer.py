"""Negative T03: Literal[0] is statically representable but not 8 bits."""

from typing import Literal

from t03_widths import Block, DACPorts, requires_8bits


def rejected(block: Block[DACPorts[Literal[0]]]) -> None:
    requires_8bits(block)  # expect-error
