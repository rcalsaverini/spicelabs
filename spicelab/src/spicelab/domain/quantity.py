from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, Self, TypeVar, final, overload

from .dimension import Dimension
from .prefixes import ENGINEERING_PREFIXES

# BEGIN GENERATED imports
if TYPE_CHECKING:
    from .quantities import (
        Capacitance,
        Charge,
        Conductance,
        Current,
        Energy,
        Frequency,
        Inductance,
        MagneticFlux,
        Power,
        Resistance,
        Time,
        Voltage,
    )
# END GENERATED imports


class DimensionError(TypeError):
    """Raised when an operation involves incompatible dimensions."""


_QUANTITIES: dict[Dimension, type[Quantity]] = {}


_D = TypeVar("_D", covariant=True, default=object)


@dataclass(frozen=True, slots=True, repr=False)
class Quantity(Generic[_D]):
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

    # BEGIN GENERATED __mul__
    @overload
    def __mul__(self, other: float) -> Self: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> float: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Current: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> Quantity[Literal["0,0,0,2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Time: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-2,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Time: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Quantity[Literal["0,0,2,0,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-2,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> Current: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["0,0,2,0,0,0,0"]],
    ) -> Time: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,0,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Quantity[Literal["0,0,0,2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,0,2,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Quantity[Literal["0,0,2,0,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Current: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["0,0,2,0,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Time: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> float: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Time: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["0,0,0,2,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-3,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Current: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-3,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Quantity[Literal["0,0,0,2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Time: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Quantity[Literal["0,0,2,0,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["0,0,0,2,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["2,4,-6,-3,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __mul__(
        self: Quantity[Literal["2,4,-6,-3,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __mul__(
        self: Quantity[Literal["2,4,-6,-3,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __mul__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Power: ...

    @overload
    def __mul__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __mul__(self, other: Quantity) -> Quantity | float: ...

    # END GENERATED __mul__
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

    # BEGIN GENERATED __truediv__
    @overload
    def __truediv__(self, other: float) -> Self: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Frequency: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Time: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["-1,-2,4,2,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,0,1,0,0"]],
        other: Quantity[Literal["0,0,0,0,1,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> Frequency: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,2,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Power: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,2,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,2,0,0,0"]],
        other: Quantity[Literal["0,0,0,2,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,0,2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Quantity[Literal["0,0,2,0,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["0,0,2,0,0,0,0"]],
    ) -> Frequency: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Time: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,1,1,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,2,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,2,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Time: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,2,0,0,0,0"]],
        other: Quantity[Literal["0,0,2,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["0,0,2,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,0,-2,-1,0,0,0"]],
        other: Quantity[Literal["1,0,-2,-1,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Frequency: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-3,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> Frequency: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,3,2,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["0,0,-1,0,0,0,0"]],
    ) -> Energy: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["0,0,0,2,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Quantity[Literal["0,0,0,2,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,0,0,0,0"]],
    ) -> Frequency: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-3,0,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-2,0,0,0"]],
    ) -> Conductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Time: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-3,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Time: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,-1,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["-1,-2,4,2,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> MagneticFlux: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["0,0,0,2,0,0,0"]],
    ) -> Inductance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,0,0,0,0"]],
    ) -> Power: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["0,0,1,1,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Charge: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> Time: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-2,0,0,0"]],
    ) -> Quantity[Literal["0,0,0,2,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,-1,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["1,2,-2,0,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["1,2,-2,0,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-2,0,0,0"]],
    ) -> Capacitance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-3,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-3,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-3,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["0,0,0,1,0,0,0"]],
    ) -> Quantity[Literal["2,4,-6,-3,0,0,0"]]: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-2,0,0,0"]],
    ) -> Power: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,-1,0,0,0"]],
    ) -> Voltage: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["1,2,-3,0,0,0,0"]],
    ) -> Resistance: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-3,0,0,0"]],
    ) -> Current: ...

    @overload
    def __truediv__(
        self: Quantity[Literal["2,4,-6,-2,0,0,0"]],
        other: Quantity[Literal["2,4,-6,-2,0,0,0"]],
    ) -> float: ...

    @overload
    def __truediv__(self, other: Quantity) -> Quantity | float: ...

    # END GENERATED __truediv__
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

    # BEGIN GENERATED __rtruediv__
    @overload
    def __rtruediv__(self: Quantity[Literal["-1,-2,3,2,0,0,0"]], other: float) -> Resistance: ...

    @overload
    def __rtruediv__(self: Quantity[Literal["0,0,-1,0,0,0,0"]], other: float) -> Time: ...

    @overload
    def __rtruediv__(self: Quantity[Literal["0,0,1,0,0,0,0"]], other: float) -> Frequency: ...

    @overload
    def __rtruediv__(self: Quantity[Literal["1,2,-3,-2,0,0,0"]], other: float) -> Conductance: ...

    @overload
    def __rtruediv__(self, other: float) -> Quantity: ...

    # END GENERATED __rtruediv__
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

    # BEGIN GENERATED __pow__
    @overload
    def __pow__(self, exponent: Literal[0]) -> float: ...

    @overload
    def __pow__(self, exponent: Literal[1]) -> Self: ...

    @overload
    def __pow__(
        self: Quantity[Literal["-1,-2,3,2,0,0,0"]],
        exponent: Literal[-1],
    ) -> Resistance: ...

    @overload
    def __pow__(
        self: Quantity[Literal["0,0,-1,0,0,0,0"]],
        exponent: Literal[-2],
    ) -> Quantity[Literal["0,0,2,0,0,0,0"]]: ...

    @overload
    def __pow__(self: Quantity[Literal["0,0,-1,0,0,0,0"]], exponent: Literal[-1]) -> Time: ...

    @overload
    def __pow__(
        self: Quantity[Literal["0,0,0,1,0,0,0"]],
        exponent: Literal[2],
    ) -> Quantity[Literal["0,0,0,2,0,0,0"]]: ...

    @overload
    def __pow__(self: Quantity[Literal["0,0,1,0,0,0,0"]], exponent: Literal[-1]) -> Frequency: ...

    @overload
    def __pow__(
        self: Quantity[Literal["0,0,1,0,0,0,0"]],
        exponent: Literal[2],
    ) -> Quantity[Literal["0,0,2,0,0,0,0"]]: ...

    @overload
    def __pow__(
        self: Quantity[Literal["1,2,-3,-2,0,0,0"]],
        exponent: Literal[-1],
    ) -> Conductance: ...

    @overload
    def __pow__(
        self: Quantity[Literal["1,2,-3,-1,0,0,0"]],
        exponent: Literal[2],
    ) -> Quantity[Literal["2,4,-6,-2,0,0,0"]]: ...

    @overload
    def __pow__(self, exponent: int) -> Quantity | float: ...

    # END GENERATED __pow__
    def __pow__(self, exponent: int) -> Quantity | float:
        if not isinstance(exponent, int):
            return NotImplemented

        return _make_quantity(
            self.value**exponent,
            self.dimension**exponent,
        )

    # BEGIN GENERATED sqrt
    @overload
    def sqrt(self: Quantity[Literal["0,0,0,2,0,0,0"]]) -> Current: ...

    @overload
    def sqrt(self: Quantity[Literal["0,0,2,0,0,0,0"]]) -> Time: ...

    @overload
    def sqrt(self: Quantity[Literal["2,4,-6,-2,0,0,0"]]) -> Voltage: ...

    @overload
    def sqrt(self) -> Quantity: ...

    # END GENERATED sqrt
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
