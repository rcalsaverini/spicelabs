from __future__ import annotations

import math
from dataclasses import dataclass
from typing import ClassVar, Self, overload


@dataclass(frozen=True, slots=True)
class Quantity:
    """Immutable physical quantity stored in SI units."""

    value: float

    symbol: ClassVar[str]

    def __init_subclass__(cls, *, symbol: str, **kwargs: object) -> None:
        super(Quantity, cls).__init_subclass__(**kwargs)
        cls.symbol = symbol

    def __post_init__(self) -> None:
        if not math.isfinite(self.value):
            raise ValueError("Quantity must be finite")

    def __str__(self) -> str:
        return f"{self.value:g} {self.symbol}"

    def __format__(self, format_spec: str) -> str:
        return f"{self.value:{format_spec}} {self.symbol}"

    def __add__(self, other: Self) -> Self:
        if type(self) is not type(other):
            return NotImplemented

        return type(self)(self.value + other.value)

    def __sub__(self, other: Self) -> Self:
        if type(self) is not type(other):
            return NotImplemented

        return type(self)(self.value - other.value)

    def __mul__(self, other: float) -> Self:
        if not isinstance(other, (int, float)):
            return NotImplemented

        return type(self)(self.value * other)

    def __rmul__(self, other: float) -> Self:
        return self * other

    @overload
    def __truediv__(self, other: float) -> Self: ...

    @overload
    def __truediv__(self, other: Self) -> float: ...

    def __truediv__(self, other: float | Self) -> Self | float:
        if isinstance(other, (int, float)):
            return type(self)(self.value / other)

        if type(self) is type(other):
            return self.value / other.value

        return NotImplemented

    def __neg__(self) -> Self:
        return type(self)(-self.value)

    def __pos__(self) -> Self:
        return self

    def __abs__(self) -> Self:
        return type(self)(abs(self.value))

    def __lt__(self, other: Self) -> bool:
        if type(self) is not type(other):
            return NotImplemented

        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        if type(self) is not type(other):
            return NotImplemented

        return self.value <= other.value

    def __gt__(self, other: Self) -> bool:
        if type(self) is not type(other):
            return NotImplemented

        return self.value > other.value

    def __ge__(self, other: Self) -> bool:
        if type(self) is not type(other):
            return NotImplemented

        return self.value >= other.value

    def in_units(self, unit: Self) -> float:
        """Return the numerical value expressed in the given unit."""
        if type(self) is not type(unit):
            raise TypeError(f"Cannot express {self.symbol} in {unit.symbol}")

        return self.value / unit.value

    def is_close(
        self,
        other: Self,
        *,
        rel_tol: float = 1e-9,
        abs_tol: Self | None = None,
    ) -> bool:
        """Compare quantities with numerical tolerances."""
        if type(self) is not type(other):
            raise TypeError("Quantities must have the same type")

        if abs_tol is not None and type(self) is not type(abs_tol):
            raise TypeError("Absolute tolerance has incompatible dimensions")

        return math.isclose(
            self.value,
            other.value,
            rel_tol=rel_tol,
            abs_tol=abs_tol.value if abs_tol is not None else 0.0,
        )


class Resistance(Quantity, symbol="Ω"):
    __slots__ = ()


class Capacitance(Quantity, symbol="F"):
    __slots__ = ()


class Inductance(Quantity, symbol="H"):
    __slots__ = ()


class Voltage(Quantity, symbol="V"):
    __slots__ = ()


class Current(Quantity, symbol="A"):
    __slots__ = ()


class Power(Quantity, symbol="W"):
    __slots__ = ()


class Energy(Quantity, symbol="J"):
    __slots__ = ()


class Charge(Quantity, symbol="C"):
    __slots__ = ()


class Frequency(Quantity, symbol="Hz"):
    __slots__ = ()


class Time(Quantity, symbol="s"):
    __slots__ = ()


class Conductance(Quantity, symbol="S"):
    __slots__ = ()
