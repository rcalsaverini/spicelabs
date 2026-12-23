"""Negative T03: covariance in N does not make Literal[8] a Literal[4]."""

from typing import Literal

from t03_widths import Port, PortVector


def rejected(value: PortVector[Port, Literal[8]]) -> None:
    target: PortVector[Port, Literal[4]] = value  # expect-error
    _ = target
