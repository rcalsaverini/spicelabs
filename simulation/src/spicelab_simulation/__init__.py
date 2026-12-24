"""Typed passive circuit simulation using ngspice."""

from math import isclose, isfinite, log10
from pathlib import Path
from types import MappingProxyType
from typing import overload

from circuit import BlockInstance
from dimensional import A, Hz, V, s

from .adapters.ngspice import run
from .adapters.raw import RawPlot
from .compiler import BranchCurrent, CompiledNetlist, compile_netlist, decade_steps
from .model import (
    AcResult,
    AcSpacing,
    AcSweep,
    AcVoltage,
    Analysis,
    Bench,
    DcVoltage,
    InvalidSimulationRequest,
    OperatingPoint,
    OperatingPointResult,
    Probe,
    RunEvidence,
    SimulationError,
    SimulatorUnavailable,
    SourceCurrent,
    StepVoltage,
    Transient,
    TransientResult,
    UnsupportedComponent,
    VoltageProbe,
)

__all__ = [
    "AcResult",
    "AcSpacing",
    "AcSweep",
    "AcVoltage",
    "Analysis",
    "Bench",
    "CompiledNetlist",
    "DcVoltage",
    "InvalidSimulationRequest",
    "OperatingPoint",
    "OperatingPointResult",
    "Probe",
    "RunEvidence",
    "SimulationError",
    "SimulatorUnavailable",
    "SourceCurrent",
    "StepVoltage",
    "Transient",
    "TransientResult",
    "UnsupportedComponent",
    "VoltageProbe",
    "compile_netlist",
    "simulate",
]


def _vector(plot: RawPlot, name: str, unit: str) -> tuple[complex, ...]:
    if plot.units.get(name) != unit:
        raise ValueError(f"Missing {unit} vector {name!r}")
    return plot.vectors[name]


def _axis(plot: RawPlot, analysis: Analysis) -> tuple[float, ...]:
    if isinstance(analysis, OperatingPoint):
        if plot.name != "Operating Point" or plot.is_complex or plot.count != 1:
            raise ValueError("Expected one real operating-point sample")
        return ()
    if isinstance(analysis, Transient):
        if plot.name != "Transient Analysis" or plot.is_complex:
            raise ValueError("Expected a real transient plot")
        times = tuple(value.real for value in _vector(plot, "time", "time"))
        stop = analysis.stop.value
        if (
            len(times) < 2
            or abs(times[0]) > 1e-12 * stop
            or not isclose(times[-1], stop, rel_tol=1e-10)
            or any(b < a for a, b in zip(times, times[1:]))
        ):
            raise ValueError("Incomplete or nonmonotone transient time axis")
        return times

    if plot.name != "AC Analysis" or not plot.is_complex:
        raise ValueError("Expected a complex AC plot")
    values = _vector(plot, "frequency", "frequency")
    frequencies = tuple(value.real for value in values)
    start, stop = analysis.start.value, analysis.stop.value
    if any(freq <= 0 for freq in frequencies) or any(value.imag for value in values):
        raise ValueError("Invalid AC frequency axis")
    if analysis.spacing is AcSpacing.LINEAR:
        count = analysis.points
        offsets = ((freq - start) / ((stop - start) / (count - 1)) for freq in frequencies)
    else:
        count = decade_steps(analysis) + 1
        offsets = ((log10(freq) - log10(start)) * analysis.points for freq in frequencies)
    if len(frequencies) != count or any(
        not isclose(offset, i, rel_tol=0, abs_tol=1e-6) for i, offset in enumerate(offsets)
    ):
        raise ValueError("Incomplete or incorrect AC frequency grid")
    return frequencies


def _results(
    deck: CompiledNetlist, plot: RawPlot, evidence: RunEvidence
) -> OperatingPointResult | AcResult | TransientResult:
    axis = _axis(plot, deck.analysis)
    ground = (0j,) * plot.count
    voltage: dict[str, tuple[complex, ...]] = {}
    current: dict[str, tuple[complex, ...]] = {}
    for name, probe in deck.probes.items():
        if isinstance(probe, BranchCurrent):
            vector = f"i({probe.element})"
            if vector not in plot.units:
                vector = f"{probe.element}#branch"
            current[name] = _vector(plot, vector, "current")
        else:
            a, b = (
                ground if node == "0" else _vector(plot, f"v({node})", "voltage")
                for node in (probe.positive, probe.negative)
            )
            values = tuple(x - y for x, y in zip(a, b, strict=True))
            if any(not isfinite(value.real) or not isfinite(value.imag) for value in values):
                raise ValueError(f"Nonfinite differential voltage for {name!r}")
            voltage[name] = values
    if isinstance(deck.analysis, OperatingPoint):
        return OperatingPointResult(
            evidence,
            MappingProxyType({name: values[0].real * V for name, values in voltage.items()}),
            MappingProxyType({name: values[0].real * A for name, values in current.items()}),
        )
    if isinstance(deck.analysis, AcSweep):
        return AcResult(
            evidence,
            tuple(value * Hz for value in axis),
            MappingProxyType(voltage),
            MappingProxyType(current),
        )
    return TransientResult(
        evidence,
        tuple(value * s for value in axis),
        MappingProxyType(
            {name: tuple(value.real for value in values) for name, values in voltage.items()}
        ),
        MappingProxyType(
            {name: tuple(value.real for value in values) for name, values in current.items()}
        ),
    )


@overload
def simulate(
    circuit: BlockInstance[object],
    *,
    bench: Bench,
    analysis: OperatingPoint,
    probes: tuple[Probe, ...],
    executable: str | Path = ...,
    timeout: float = ...,
    artifacts_dir: Path | None = ...,
) -> OperatingPointResult: ...


@overload
def simulate(
    circuit: BlockInstance[object],
    *,
    bench: Bench,
    analysis: AcSweep,
    probes: tuple[Probe, ...],
    executable: str | Path = ...,
    timeout: float = ...,
    artifacts_dir: Path | None = ...,
) -> AcResult: ...


@overload
def simulate(
    circuit: BlockInstance[object],
    *,
    bench: Bench,
    analysis: Transient,
    probes: tuple[Probe, ...],
    executable: str | Path = ...,
    timeout: float = ...,
    artifacts_dir: Path | None = ...,
) -> TransientResult: ...


def simulate(
    circuit: BlockInstance[object],
    *,
    bench: Bench,
    analysis: Analysis,
    probes: tuple[Probe, ...],
    executable: str | Path = "ngspice",
    timeout: float = 30,
    artifacts_dir: Path | None = None,
) -> OperatingPointResult | AcResult | TransientResult:
    """Compile a bench, run ngspice, and return validated physical results."""
    if type(timeout) not in (int, float) or not isfinite(timeout) or timeout <= 0:
        raise InvalidSimulationRequest("Timeout must be finite and positive")
    deck = compile_netlist(circuit, bench=bench, analysis=analysis, probes=probes)
    plot, evidence = run(deck, executable, timeout, artifacts_dir)
    try:
        return _results(deck, plot, evidence)
    except ValueError as error:
        raise SimulationError(f"Invalid ngspice result: {error}", evidence) from error
