"""Explicit uncertainty distributions and reproducible trial draws."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from math import isfinite

import numpy as np
from scipy import special, stats


@dataclass(frozen=True)
class Fixed:
    value: float
    provenance: str

    def __post_init__(self) -> None:
        if not isfinite(self.value):
            raise ValueError("Fixed value must be finite")

    @property
    def support(self) -> tuple[float, float]:
        return self.value, self.value

    def quantile(self, probability: float) -> float:
        return self.value


@dataclass(frozen=True)
class Uniform:
    low: float
    high: float
    provenance: str

    def __post_init__(self) -> None:
        if not (isfinite(self.low) and isfinite(self.high) and self.low < self.high):
            raise ValueError("Uniform requires finite low < high")
        if not isfinite(self.high - self.low):
            raise ValueError("Uniform span must be finite")

    @property
    def support(self) -> tuple[float, float]:
        return self.low, self.high

    def quantile(self, probability: float) -> float:
        return self.low + (self.high - self.low) * probability


@dataclass(frozen=True)
class Normal:
    mean: float
    sigma: float
    provenance: str
    bounds: tuple[float, float] | None = None

    def __post_init__(self) -> None:
        if not (isfinite(self.mean) and isfinite(self.sigma) and self.sigma > 0):
            raise ValueError("Normal requires a finite mean and positive finite sigma")
        if self.bounds is not None:
            low, high = self.bounds
            if not (isfinite(low) and isfinite(high) and low < high):
                raise ValueError("Truncated normal requires finite low < high")
            a, b = self._standard_bounds()
            if not (isfinite(a) and isfinite(b) and a < b):
                raise ValueError("Truncation bounds need a finite, nonempty standardized interval")

    @property
    def support(self) -> tuple[float, float]:
        return self.bounds if self.bounds is not None else (-np.inf, np.inf)

    def _standard_bounds(self) -> tuple[float, float]:
        low, high = self.support
        return (low - self.mean) / self.sigma, (high - self.mean) / self.sigma

    def quantile(self, probability: float) -> float:
        if self.bounds is None:
            return float(self.mean + self.sigma * special.ndtri(probability))
        a, b = self._standard_bounds()
        return float(stats.truncnorm.ppf(probability, a, b, loc=self.mean, scale=self.sigma))


Distribution = Fixed | Uniform | Normal


# All supported device parameters here are strictly positive in SI units.
DEVICE_PARAMETERS = {
    "r": {"resistance": "ohm"},
    "l": {"inductance": "H"},
    "c": {"capacitance": "F"},
    "q": {"bf": "1", "br": "1", "is": "A"},
}


@dataclass(frozen=True)
class DeviceParameter:
    """One supported parameter of a stable, top-level SPICE element reference."""

    reference: str
    parameter: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "reference", self.reference.lower())
        object.__setattr__(self, "parameter", self.parameter.lower())
        if self.parameter not in DEVICE_PARAMETERS.get(self.reference[:1], {}):
            raise ValueError(f"Unsupported device parameter {self.reference}.{self.parameter}")

    @property
    def unit(self) -> str:
        return DEVICE_PARAMETERS[self.reference[0]][self.parameter]


@dataclass(frozen=True)
class Correlation:
    """Gaussian copula correlation in the order given by variables."""

    variables: tuple[str, ...]
    matrix: tuple[tuple[float, ...], ...]

    def __post_init__(self) -> None:
        names = tuple(self.variables)
        matrix = np.asarray(self.matrix, dtype=float)
        size = len(names)
        if size < 2 or len(set(names)) != size:
            raise ValueError("Correlation requires at least two distinct variables")
        if (
            matrix.shape != (size, size)
            or not np.isfinite(matrix).all()
            or not np.array_equal(matrix, matrix.T)
            or not np.array_equal(matrix.diagonal(), np.ones(size))
            or np.any(np.abs(matrix) > 1)
            or np.linalg.eigvalsh(matrix).min() < -1e-12
        ):
            raise ValueError("Expected a finite positive semidefinite correlation matrix")
        object.__setattr__(self, "variables", names)
        object.__setattr__(self, "matrix", tuple(tuple(map(float, row)) for row in matrix))


@dataclass(frozen=True)
class Uncertainty:
    """Bind reusable named draws to bench inputs and/or individual devices."""

    variables: Mapping[str, Distribution] = field(default_factory=dict)
    bench: Mapping[str, str] = field(default_factory=dict)
    devices: Mapping[DeviceParameter, str] = field(default_factory=dict)
    correlations: tuple[Correlation, ...] = ()

    def validate(self) -> None:
        bound = set(self.bench.values()) | set(self.devices.values())
        if bound != set(self.variables):
            raise ValueError("Every uncertainty variable must be declared and bound to a target")
        for name, distribution in self.variables.items():
            if not name or not isinstance(distribution, (Fixed, Uniform, Normal)):
                raise ValueError(f"Invalid uncertainty variable {name!r}")
            if not distribution.provenance.strip():
                raise ValueError(f"Missing provenance for uncertainty variable {name!r}")
        for target, name in self.devices.items():
            if self.variables[name].support[0] <= 0:
                raise ValueError(f"{target.reference}.{target.parameter} requires positive support")
        correlated: set[str] = set()
        for group in self.correlations:
            names = set(group.variables)
            if names & correlated or not names <= bound:
                raise ValueError("Correlation groups must be disjoint and reference declared draws")
            if any(isinstance(self.variables[name], Fixed) for name in names):
                raise ValueError("Fixed variables cannot have correlation")
            correlated.update(names)

    def draw(self, rng: np.random.Generator) -> dict[str, float]:
        probabilities = {name: rng.random() for name in sorted(self.variables)}
        for group in self.correlations:
            gaussian = rng.multivariate_normal(
                np.zeros(len(group.variables)), group.matrix, method="eigh"
            )
            probabilities.update(zip(group.variables, special.ndtr(gaussian), strict=True))
        low, high = np.finfo(float).tiny, np.nextafter(1.0, 0.0)
        return {
            name: self.variables[name].quantile(float(np.clip(probability, low, high)))
            for name, probability in probabilities.items()
        }
