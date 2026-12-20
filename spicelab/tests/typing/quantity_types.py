# pyright: strict, reportUnnecessaryTypeIgnoreComment=true
"""Static contracts checked by both mypy and Pyright."""

from math import pi
from typing import Literal, assert_type

from spicelab.domain import (
    Capacitance,
    Current,
    Energy,
    Frequency,
    Power,
    Quantity,
    Resistance,
    Time,
    V,
    Voltage,
    kOhm,
    mA,
    mAh,
    mH,
    nF,
    uF,
)


def ohms_law(r: Resistance, v: Voltage) -> Current:
    return v / r


def scale[Q: Quantity](quantity: Q, factor: float) -> Q:
    return quantity * factor


def electrical_formulas() -> None:
    r = assert_type(10 * kOhm, Resistance)
    v = assert_type(5 * V, Voltage)
    i = assert_type(v / r, Current)
    c = assert_type(100 * nF, Capacitance)

    assert_type(r / r, float)
    assert_type(r + r, Resistance)
    assert_type(r - r, Resistance)
    assert_type(r * 2, Resistance)
    assert_type(2 * r, Resistance)
    assert_type(r / 2, Resistance)
    assert_type(scale(r, 2), Resistance)
    assert_type(r * c, Time)
    assert_type(c * r, Time)
    assert_type(v * r / (r + r), Voltage)
    assert_type(1 / (1 / r + 1 / r), Resistance)
    assert_type(v * i, Power)
    assert_type(i**2 * r, Power)
    assert_type(v**2 / r, Power)
    assert_type(0.5 * (470 * uF) * (12 * V)**2, Energy)
    assert_type(1 / (2 * pi * r * c), Frequency)
    assert_type(1 / (2 * pi * ((10 * mH) * c).sqrt()), Frequency)
    assert_type((2500 * mAh) / (50 * mA), Time)


def tagged_dimensions(
    resistance: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    voltage: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    unknown: Quantity,
    exponent: int,
) -> None:
    assert_type(resistance / resistance, float)
    assert_type(resistance * 2, Quantity[Literal["1,2,-3,-2,0,0,0"]])
    assert_type(voltage / resistance, Current)
    assert_type(voltage * resistance, Quantity[Literal["2,4,-6,-3,0,0,0"]])
    assert_type(unknown / unknown, Quantity | float)
    assert_type(unknown * voltage, Quantity | float)
    assert_type(unknown**exponent, Quantity | float)
    assert_type(unknown**0, float)
    assert_type(unknown**1, Quantity)


def rejected_operations(r: Resistance, v: Voltage) -> None:
    # Each ignore must be necessary. Both checkers flag unused ignores.
    _ = r + v  # type: ignore[operator]
    _ = r < v  # type: ignore[operator]
    wrong: Current = r  # type: ignore[assignment]
    wrong = r * v  # type: ignore[assignment]
    assert_type(wrong, Current)
