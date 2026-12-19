from . import dimension as dim
from .quantity import Quantity


class Resistance(Quantity, dimension=dim.RESISTANCE, symbol="Ω"):
    """Electrical resistance."""

    __slots__ = ()


class Conductance(Quantity, dimension=dim.CONDUCTANCE, symbol="S"):
    """Electrical conductance."""

    __slots__ = ()


class Voltage(Quantity, dimension=dim.VOLTAGE, symbol="V"):
    """Electric potential difference."""

    __slots__ = ()


class Current(Quantity, dimension=dim.CURRENT, symbol="A"):
    """Electric current."""

    __slots__ = ()


class Capacitance(Quantity, dimension=dim.CAPACITANCE, symbol="F"):
    """Electrical capacitance."""

    __slots__ = ()


class Inductance(Quantity, dimension=dim.INDUCTANCE, symbol="H"):
    """Electrical inductance."""

    __slots__ = ()


class Charge(Quantity, dimension=dim.CHARGE, symbol="C"):
    """Electric charge."""

    __slots__ = ()


class Power(Quantity, dimension=dim.POWER, symbol="W"):
    """Power."""

    __slots__ = ()


class Energy(Quantity, dimension=dim.ENERGY, symbol="J"):
    """Energy."""

    __slots__ = ()


class Time(Quantity, dimension=dim.TIME, symbol="s"):
    """Time interval."""

    __slots__ = ()


class Frequency(Quantity, dimension=dim.FREQUENCY, symbol="Hz"):
    """Frequency."""

    __slots__ = ()


class Temperature(Quantity, dimension=dim.TEMPERATURE, symbol="K"):
    """Temperature expressed in kelvin."""

    __slots__ = ()


class MagneticFlux(
    Quantity,
    dimension=dim.MAGNETIC_FLUX,
    symbol="Wb",
):
    """Magnetic flux."""

    __slots__ = ()


class MagneticFluxDensity(
    Quantity,
    dimension=dim.MAGNETIC_FLUX_DENSITY,
    symbol="T",
):
    """Magnetic flux density."""

    __slots__ = ()
