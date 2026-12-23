"""Negative T03: mutable list input is not an immutable tuple."""

from typing import Literal

from t03_widths import Port, PortVector


def rejected(p: Port, width8: Literal[8]) -> PortVector[Port, Literal[8]]:
    return PortVector(width=width8, ports=[p] * 8)  # expect-error
