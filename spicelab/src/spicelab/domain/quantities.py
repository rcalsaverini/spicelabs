from __future__ import annotations

from typing import Literal

from . import dimension as dim
from .quantity import Quantity


class Resistance(Quantity[Literal["1,2,-3,-2,0,0,0"]], dimension=dim.RESISTANCE, symbol="Ω"):
    """Electrical resistance."""

    __slots__ = ()


class Conductance(Quantity[Literal["-1,-2,3,2,0,0,0"]], dimension=dim.CONDUCTANCE, symbol="S"):
    """Electrical conductance."""

    __slots__ = ()


class Voltage(Quantity[Literal["1,2,-3,-1,0,0,0"]], dimension=dim.VOLTAGE, symbol="V"):
    """Electric potential difference."""

    __slots__ = ()


class Current(Quantity[Literal["0,0,0,1,0,0,0"]], dimension=dim.CURRENT, symbol="A"):
    """Electric current."""

    __slots__ = ()


class Capacitance(Quantity[Literal["-1,-2,4,2,0,0,0"]], dimension=dim.CAPACITANCE, symbol="F"):
    """Electrical capacitance."""

    __slots__ = ()


class Inductance(Quantity[Literal["1,2,-2,-2,0,0,0"]], dimension=dim.INDUCTANCE, symbol="H"):
    """Electrical inductance."""

    __slots__ = ()


class Charge(Quantity[Literal["0,0,1,1,0,0,0"]], dimension=dim.CHARGE, symbol="C"):
    """Electric charge."""

    __slots__ = ()


class Power(Quantity[Literal["1,2,-3,0,0,0,0"]], dimension=dim.POWER, symbol="W"):
    """Power."""

    __slots__ = ()


class Energy(Quantity[Literal["1,2,-2,0,0,0,0"]], dimension=dim.ENERGY, symbol="J"):
    """Energy."""

    __slots__ = ()


class Time(Quantity[Literal["0,0,1,0,0,0,0"]], dimension=dim.TIME, symbol="s"):
    """Time interval."""

    __slots__ = ()


class Frequency(Quantity[Literal["0,0,-1,0,0,0,0"]], dimension=dim.FREQUENCY, symbol="Hz"):
    """Frequency."""

    __slots__ = ()


class Temperature(Quantity[Literal["0,0,0,0,1,0,0"]], dimension=dim.TEMPERATURE, symbol="K"):
    """Temperature expressed in kelvin."""

    __slots__ = ()


class MagneticFlux(
    Quantity[Literal["1,2,-2,-1,0,0,0"]],
    dimension=dim.MAGNETIC_FLUX,
    symbol="Wb",
):
    """Magnetic flux."""

    __slots__ = ()


class MagneticFluxDensity(
    Quantity[Literal["1,0,-2,-1,0,0,0"]],
    dimension=dim.MAGNETIC_FLUX_DENSITY,
    symbol="T",
):
    """Magnetic flux density."""

    __slots__ = ()
