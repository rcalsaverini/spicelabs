"""Negative T03: published width is read-only."""

from typing import Literal

from t03_widths import Port, PortVector


def rejected(value: PortVector[Port, Literal[8]]) -> None:
    value.width = 4  # expect-error
