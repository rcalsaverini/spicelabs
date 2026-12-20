from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True, slots=True)
class Dimension:
    """Physical dimension expressed as exponents of SI base dimensions."""

    mass: int = 0
    length: int = 0
    time: int = 0
    current: int = 0
    temperature: int = 0
    amount: int = 0
    luminous_intensity: int = 0

    @property
    def exponents(self) -> tuple[int, ...]:
        return (
            self.mass,
            self.length,
            self.time,
            self.current,
            self.temperature,
            self.amount,
            self.luminous_intensity,
        )

    def __mul__(self, other: Dimension) -> Dimension:
        if not isinstance(other, Dimension):
            return NotImplemented

        return Dimension(*(a + b for a, b in zip(self.exponents, other.exponents, strict=True)))

    def __truediv__(self, other: Dimension) -> Dimension:
        if not isinstance(other, Dimension):
            return NotImplemented

        return Dimension(*(a - b for a, b in zip(self.exponents, other.exponents, strict=True)))

    def __pow__(self, exponent: int | Fraction) -> Dimension:
        powers = tuple(Fraction(x) * exponent for x in self.exponents)

        if any(p.denominator != 1 for p in powers):
            raise ValueError("Result contains fractional dimension exponents")

        return Dimension(*(int(p) for p in powers))

    @property
    def is_dimensionless(self) -> bool:
        return self == DIMENSIONLESS

    def __str__(self) -> str:
        symbols = ("kg", "m", "s", "A", "K", "mol", "cd")

        return (
            " ".join(
                symbol if exponent == 1 else f"{symbol}^{exponent}"
                for symbol, exponent in zip(symbols, self.exponents, strict=True)
                if exponent
            )
            or "1"
        )


DIMENSIONLESS = Dimension()

MASS = Dimension(mass=1)
LENGTH = Dimension(length=1)
TIME = Dimension(time=1)
CURRENT = Dimension(current=1)
TEMPERATURE = Dimension(temperature=1)
AMOUNT = Dimension(amount=1)
LUMINOUS_INTENSITY = Dimension(luminous_intensity=1)
# Mechanical quantities

VELOCITY = LENGTH / TIME
ACCELERATION = VELOCITY / TIME

FORCE = MASS * ACCELERATION
ENERGY = FORCE * LENGTH
POWER = ENERGY / TIME


# Electrical quantities

CHARGE = CURRENT * TIME
VOLTAGE = ENERGY / CHARGE

RESISTANCE = VOLTAGE / CURRENT
CONDUCTANCE = CURRENT / VOLTAGE

CAPACITANCE = CHARGE / VOLTAGE
INDUCTANCE = VOLTAGE * TIME / CURRENT

FREQUENCY = TIME**-1

MAGNETIC_FLUX = VOLTAGE * TIME
MAGNETIC_FLUX_DENSITY = MAGNETIC_FLUX / LENGTH**2

assert RESISTANCE * CAPACITANCE == TIME

assert VOLTAGE / RESISTANCE == CURRENT

assert CURRENT**2 * RESISTANCE == POWER

assert INDUCTANCE / RESISTANCE == TIME

assert INDUCTANCE * CAPACITANCE == TIME**2

assert FREQUENCY * TIME == DIMENSIONLESS
