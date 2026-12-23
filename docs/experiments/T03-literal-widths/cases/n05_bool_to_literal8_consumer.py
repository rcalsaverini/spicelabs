"""Negative T03: bool width (an int subtype) cannot satisfy Literal[8]."""

from t03_widths import Block, DACPorts, requires_8bits


def rejected(block: Block[DACPorts[bool]]) -> None:
    requires_8bits(block)  # expect-error
