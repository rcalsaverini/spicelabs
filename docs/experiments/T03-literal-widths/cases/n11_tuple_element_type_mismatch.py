"""Negative T03: tuple length is unchecked, but element type is checked."""

from typing import Literal

from t03_widths import Port, PortVector


def rejected(width8: Literal[8]) -> PortVector[Port, Literal[8]]:
    return PortVector(width=width8, ports=("not-a-port",) * 8)  # expect-error
