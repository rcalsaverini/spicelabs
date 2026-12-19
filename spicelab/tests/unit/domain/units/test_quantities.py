import operator
from dataclasses import FrozenInstanceError
from math import pi

import pytest
from spicelab.domain import (
    A,
    Current,
    DimensionError,
    Energy,
    Frequency,
    Hz,
    J,
    Ohm,
    Power,
    Quantity,
    Resistance,
    Time,
    V,
    Voltage,
    W,
    hour,
    kOhm,
    mA,
    mAh,
    mH,
    ms,
    mV,
    mW,
    nF,
    s,
    uF,
)


def test_quantity_is_immutable() -> None:
    resistance = 10 * kOhm

    with pytest.raises(FrozenInstanceError):
        setattr(resistance, "value", 42)


def test_resistance_conversion() -> None:
    assert 1 * kOhm == 1000 * Ohm
    assert (4700 * Ohm).in_units(kOhm) == 4.7


def test_scalar_multiplication_preserves_type() -> None:
    resistance = 10 * kOhm

    assert isinstance(resistance, Resistance)
    assert isinstance(resistance * 2, Resistance)
    assert isinstance(2 * resistance, Resistance)


def test_same_dimension_division_is_dimensionless() -> None:
    ratio = (10 * kOhm) / (5 * kOhm)

    assert isinstance(ratio, float)
    assert ratio == 2.0


def test_incompatible_addition_fails() -> None:
    with pytest.raises(DimensionError):
        operator.add(10 * kOhm, 5 * V)  # type: ignore


def test_incompatible_subtraction_fails() -> None:
    with pytest.raises(DimensionError):
        operator.sub(10 * kOhm, 5 * V)  # type: ignore


def test_ohms_law() -> None:
    current = (5 * V) / (10 * kOhm)

    assert isinstance(current, Current)
    assert current.is_close(0.5 * mA)


def test_voltage_divider() -> None:
    vin = 12 * V
    r1 = 10 * kOhm
    r2 = 22 * kOhm

    vout = vin * r2 / (r1 + r2)

    assert isinstance(vout, Voltage)
    assert vout.is_close(8.25 * V)


def test_parallel_resistors() -> None:
    r1 = 10 * kOhm
    r2 = 22 * kOhm

    equivalent = 1 / (1 / r1 + 1 / r2)

    assert isinstance(equivalent, Resistance)
    assert equivalent.is_close(6875 * Ohm)


def test_rc_time_constant() -> None:
    tau = 10 * kOhm * (100 * nF)

    assert isinstance(tau, Time)
    assert tau.is_close(1 * ms)


def test_rc_cutoff_frequency() -> None:
    tau = 10 * kOhm * (100 * nF)

    assert isinstance(tau, Time)

    frequency = 1 / (2 * pi * tau)

    assert isinstance(frequency, Frequency)
    assert frequency.is_close(159.15494309189535 * Hz)


def test_power_equivalence() -> None:
    voltage = 12 * V
    resistance = 470 * Ohm

    current = voltage / resistance

    assert isinstance(current, Current)

    p1 = voltage * current
    p2 = current**2 * resistance
    p3 = voltage**2 / resistance

    assert isinstance(p1, Power)
    assert isinstance(p2, Power)
    assert isinstance(p3, Power)

    assert p1.is_close(p2)
    assert p2.is_close(p3)


def test_capacitor_energy() -> None:
    energy = 0.5 * (470 * uF) * (12 * V) ** 2

    assert isinstance(energy, Energy)
    assert energy.is_close(0.03384 * J)


def test_lc_resonance() -> None:
    product = (10 * mH) * (100 * nF)

    assert isinstance(product, Quantity)

    frequency = 1 / (2 * pi * product.sqrt())

    assert isinstance(frequency, Frequency)
    assert frequency.is_close(5032.921210448703 * Hz)


def test_ideal_battery_runtime() -> None:
    runtime = (2500 * mAh) / (50 * mA)

    assert isinstance(runtime, Time)
    assert runtime.in_units(hour) == pytest.approx(50)


def test_absolute_tolerance() -> None:
    assert (3.301 * V).is_close(
        3.3 * V,
        abs_tol=2 * mV,
    )


def test_division_by_zero() -> None:
    with pytest.raises(ZeroDivisionError):
        _ = (1 * V) / (0 * Ohm)


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_non_finite_values_are_rejected(value: float) -> None:
    with pytest.raises(ValueError):
        Resistance(value)


def test_engineering_notation() -> None:
    assert str(4700 * Ohm) == "4.7 kΩ"
    assert str(100 * nF) == "100 nF"
    assert str(0.000025 * A) == "25 µA"
    assert str(250 * mW) == "250 mW"
    assert str(1000 * W) == "1 kW"
    assert str(0 * s) == "0 s"
