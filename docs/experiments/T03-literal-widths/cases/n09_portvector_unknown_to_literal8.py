"""Negative T03: unknown width cannot narrow to Literal[8]."""

from typing import Literal

from t03_widths import Port, PortVector


def rejected(value: PortVector[Port, int]) -> None:
    target: PortVector[Port, Literal[8]] = value  # expect-error
    _ = target
