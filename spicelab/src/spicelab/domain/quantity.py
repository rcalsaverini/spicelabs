from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import ClassVar, Self, final, overload

from .dimension import Dimension
from .prefixes import ENGINEERING_PREFIXES


class DimensionError(TypeError):
    """Raised when an operation involves incompatible dimensions."""


_QUANTITIES: dict[Dimension, type[Quantity]] = {}


@dataclass(frozen=True, slots=True, repr=False)
class Quantity:
    """An immutable physical quantity stored in coherent SI units."""

    value: float

    dimension: ClassVar[Dimension]
    symbol: ClassVar[str]

    def __init_subclass__(
        cls,
        *,
        dimension: Dimension,
        symbol: str,
    ) -> None:
        super(Quantity, cls).__init_subclass__()

        if dimension.is_dimensionless:
            raise ValueError("Dimensionless quantities are represented by floats")

        if dimension in _QUANTITIES:
            existing = _QUANTITIES[dimension]

            raise ValueError(f"Dimension {dimension} already registered by {existing.__name__}")

        cls.dimension = dimension
        cls.symbol = symbol

        _QUANTITIES[dimension] = cls

    def __post_init__(self) -> None:
        if type(self) is Quantity:
            raise TypeError("Instantiate a concrete quantity")

        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise TypeError("Magnitude must be a real scalar")

        if not math.isfinite(self.value):
            raise ValueError("Magnitude must be finite")

        object.__setattr__(self, "value", float(self.value))

    @final
    def _require_compatible(self, other: Quantity) -> None:
        if not isinstance(other, Quantity):
            raise TypeError("Expected a physical quantity")

        if self.dimension != other.dimension:
            raise DimensionError(
                f"Incompatible quantities: {type(self).__name__} and {type(other).__name__}"
            )

    def __add__(self, other: Self) -> Self:
        self._require_compatible(other)

        return type(self)(self.value + other.value)

    def __sub__(self, other: Self) -> Self:
        self._require_compatible(other)

        return type(self)(self.value - other.value)

    def __neg__(self) -> Self:
        return type(self)(-self.value)

    def __pos__(self) -> Self:
        return self

    def __abs__(self) -> Self:
        return type(self)(abs(self.value))

    @overload
    def __mul__(self, other: float) -> Self: ...

    @overload
    def __mul__(self, other: Quantity) -> Quantity | float: ...

    def __mul__(
        self,
        other: float | Quantity,
    ) -> Quantity | float:
        if isinstance(other, (int, float)):
            return type(self)(self.value * other)

        if isinstance(other, Quantity):
            return _make_quantity(
                self.value * other.value,
                self.dimension * other.dimension,
            )

        return NotImplemented

    def __rmul__(self, other: float) -> Self:
        if not isinstance(other, (int, float)):
            return NotImplemented

        return type(self)(self.value * other)

    @overload
    def __truediv__(self, other: float) -> Self: ...

    @overload
    def __truediv__(self, other: Self) -> float: ...

    @overload
    def __truediv__(
        self,
        other: Quantity,
    ) -> Quantity | float: ...

    def __truediv__(
        self,
        other: float | Quantity,
    ) -> Quantity | float:
        if isinstance(other, (int, float)):
            return type(self)(self.value / other)

        if isinstance(other, Quantity):
            return _make_quantity(
                self.value / other.value,
                self.dimension / other.dimension,
            )

        return NotImplemented

    def __rtruediv__(self, other: float) -> Quantity:
        if not isinstance(other, (int, float)):
            return NotImplemented

        result = _make_quantity(
            other / self.value,
            self.dimension**-1,
        )

        if not isinstance(result, Quantity):
            raise DimensionError("Unexpected dimensionless inverse")

        return result

    def __pow__(self, exponent: int) -> Quantity | float:
        if not isinstance(exponent, int):
            return NotImplemented

        return _make_quantity(
            self.value**exponent,
            self.dimension**exponent,
        )

    def sqrt(self) -> Quantity:
        """Return the square root when dimensionally valid."""
        result = _make_quantity(
            math.sqrt(self.value),
            self.dimension ** Fraction(1, 2),
        )

        if not isinstance(result, Quantity):
            raise DimensionError("Unexpected dimensionless root")

        return result

    def __lt__(self, other: Self) -> bool:
        self._require_compatible(other)
        return self.value < other.value

    def __le__(self, other: Self) -> bool:
        self._require_compatible(other)
        return self.value <= other.value

    def __gt__(self, other: Self) -> bool:
        self._require_compatible(other)
        return self.value > other.value

    def __ge__(self, other: Self) -> bool:
        self._require_compatible(other)
        return self.value >= other.value

    def in_units(self, unit: Self) -> float:
        """Express this quantity in multiples of another quantity."""
        self._require_compatible(unit)

        return self.value / unit.value

    def is_close(
        self,
        other: Self,
        *,
        rel_tol: float = 1e-9,
        abs_tol: Self | None = None,
    ) -> bool:
        """Compare two quantities with numerical tolerances."""
        self._require_compatible(other)

        if abs_tol is not None:
            self._require_compatible(abs_tol)

        return math.isclose(
            self.value,
            other.value,
            rel_tol=rel_tol,
            abs_tol=abs_tol.value if abs_tol is not None else 0.0,
        )

    def engineering(self, *, precision: int = 6) -> str:
        """Format this quantity using engineering notation."""
        if precision < 1:
            raise ValueError("Precision must be positive")

        if self.value == 0:
            return f"0 {self.symbol}"

        exponent = 3 * math.floor(math.log10(abs(self.value)) / 3)

        exponent = max(-30, min(30, exponent))

        scaled = self.value / (10**exponent)

        rounded = float(f"{scaled:.{precision}g}")

        if abs(rounded) >= 1000 and exponent < 30:
            exponent += 3
            scaled = self.value / (10**exponent)

        prefix = ENGINEERING_PREFIXES[exponent]

        return f"{scaled:.{precision}g} {prefix}{self.symbol}"

    def __str__(self) -> str:
        return self.engineering()

    def __repr__(self) -> str:
        return self.engineering()

    def __format__(self, format_spec: str) -> str:
        if not format_spec:
            return self.engineering()

        return f"{self.value:{format_spec}} {self.symbol}"


def _make_quantity(
    value: float,
    dimension: Dimension,
) -> Quantity | float:
    """Construct the appropriate quantity for a resulting dimension."""
    if dimension.is_dimensionless:
        return float(value)

    quantity_type = _QUANTITIES.get(dimension)

    if quantity_type is None:
        quantity_type = _anonymous_quantity_type(dimension)

    return quantity_type(value)


def _anonymous_quantity_type(
    physical_dimension: Dimension,
) -> type[Quantity]:
    """Create and register a type for an intermediate dimension."""

    class DerivedQuantity(
        Quantity,
        dimension=physical_dimension,
        symbol=str(physical_dimension),
    ):
        __slots__ = ()

        def engineering(self, *, precision: int = 6) -> str:
            return f"{self.value:.{precision}g} {self.symbol}"

    return DerivedQuantity
