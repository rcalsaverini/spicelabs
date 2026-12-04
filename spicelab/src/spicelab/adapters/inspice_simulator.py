"""Run SKiDL benches through InSpice/ngspice."""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from spicelab.adapters.device_variation import apply_device_variation
from spicelab.adapters.ngspice_env import ensure_spice_sandbox_env
from spicelab.adapters.ngspice_live import StreamingNgSpice, shared_ngspice
from spicelab.adapters.skidl_build import build_circuit
from spicelab.domain.live import LiveTrace, Pacer

if TYPE_CHECKING:
    from spicelab.ports import LiveViewer
from spicelab.domain.analysis import AcSweep, DcSweep, OperatingPoint, SolverOptions, Transient
from spicelab.domain.results import SimulationError, SimulationResult
from spicelab.domain.tolerance import DeviceParameter
from spicelab.ports import Bench

Analysis = OperatingPoint | DcSweep | AcSweep | Transient


def _attach_models(circuit, models_dir: Path, includes: list[str]) -> None:
    for name in includes:
        path = (models_dir / name).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"SPICE model include not found: {path}")
        circuit.include(str(path))


_AXES = {"transient": "time", "ac": "frequency", "dc": "sweep"}
_AXIS_UNITS = {"time": "s", "frequency": "Hz", "sweep": None}
_DEVICE_UNITS = {"i": "A", "p": "W"}
_SAVE_SIGNAL = re.compile(r"(?:i\([a-z0-9_.$:+-]+\)|@[a-z0-9_.$:+-]+\[[a-z0-9_]+\])")


def _to_result(wave, analysis: str, metadata: dict) -> SimulationResult:
    columns: dict[str, np.ndarray] = {}
    units: dict[str, str | None] = {}

    def add(name: str, vector, unit: str | None) -> None:
        if name in columns:
            raise ValueError(f"Duplicate ngspice signal or axis name {name!r}")
        values = np.array(vector)
        if not values.size:
            raise KeyError(f"ngspice returned no samples for {name!r} in {analysis} result")
        if values.ndim != 1 or not np.isfinite(values).all():
            raise ValueError(f"Invalid ngspice vector {name!r} in {analysis} result")
        if columns and len(values) != len(next(iter(columns.values()))):
            raise ValueError(f"ngspice vector {name!r} does not match the {analysis} sample count")
        columns[name] = values
        units[name] = unit

    axis = _AXES.get(analysis)
    if axis is not None:
        coordinate = getattr(wave, axis, None)
        if coordinate is None:
            raise ValueError(f"ngspice {analysis} result has no physical {axis} vector")
        unit = str(coordinate.prefixed_unit or "") if axis == "sweep" else _AXIS_UNITS[axis]
        add(axis, coordinate, unit or None)

    for key, node in wave.nodes.items():
        if axis != "sweep" or node.name.lower() != coordinate.name.lower():
            add(key.lower(), node, "V")
    for key, branch in wave.branches.items():
        # InSpice also classifies i-sweep as a branch and simplifies its name to "".
        if axis != "sweep" or branch.name != coordinate.name:
            add(f"i({key.lower()})", branch, "A")
    for key, vector in wave.internal_parameters.items():
        parameter = key.lower().partition("[")[2].removesuffix("]")
        native_unit = getattr(vector, "prefixed_unit", None)
        unit = _DEVICE_UNITS.get(parameter) or (str(native_unit) if native_unit else None)
        add(key.lower(), vector, unit)
    if not columns or (axis is not None and len(columns) == 1):
        raise ValueError(f"ngspice {analysis} result has no signal vectors")
    if analysis == "operating_point" and any(len(values) != 1 for values in columns.values()):
        raise ValueError("ngspice operating point must have one sample per signal")

    metadata.update(axis=axis, units=units)
    return SimulationResult(pd.DataFrame(columns), analysis, metadata)


def _validate_coverage(result: SimulationResult, analysis: Analysis) -> None:
    axis_name = result.metadata["axis"]
    if axis_name is None:
        return
    axis = result.data[axis_name].to_numpy()

    if isinstance(analysis, Transient):
        tolerance = 64 * np.finfo(float).eps * max(abs(analysis.start_s), abs(analysis.stop_s))
        first_sample_delay = axis[0] - analysis.start_s
        # At zero ngspice saves the initial sample. For later starts it saves
        # the first integrator sample at or after the requested capture time.
        max_delay = _transient_max_step(analysis) if analysis.start_s else 0.0
        complete = (
            (analysis.start_s > 0 or len(axis) >= 2)
            and -tolerance <= first_sample_delay <= max_delay + tolerance
            and abs(axis[-1] - analysis.stop_s) <= tolerance
            and np.all(np.diff(axis) >= 0)
        )
    elif isinstance(analysis, DcSweep):
        # ngspice stops at the last grid point inside the requested interval.
        intervals = (analysis.stop - analysis.start) / analysis.step
        count = _grid_count(intervals)
        offsets = (axis - analysis.start) / analysis.step
        complete = len(axis) == count and _matches_grid(offsets)
    else:
        assert isinstance(analysis, AcSweep)
        if analysis.variation.lower() == "lin":
            count = analysis.points
            if count == 1 or analysis.start_hz == analysis.stop_hz:
                complete = len(axis) == 1 and np.isclose(
                    axis[0], analysis.start_hz, rtol=1e-10, atol=0
                )
            else:
                step = (analysis.stop_hz - analysis.start_hz) / (count - 1)
                offsets = (axis - analysis.start_hz) / step
                complete = len(axis) == count and _matches_grid(offsets)
        else:
            base = 2 if analysis.variation.lower() == "oct" else 10
            if np.any(axis <= 0):
                complete = False
            else:
                scale = analysis.points / np.log(base)
                start = np.log(analysis.start_hz)
                count = _grid_count(scale * (np.log(analysis.stop_hz) - start))
                offsets = scale * (np.log(axis) - start)
                complete = len(axis) == count and _matches_grid(offsets)

    if not complete:
        detail = "\n".join(result.metadata["diagnostics"])
        raise SimulationError(
            f"ngspice {result.analysis} did not complete the requested {axis_name} range "
            f"for {analysis!r} (returned {len(axis)} samples, {axis[0]:g} to {axis[-1]:g})"
            + (f"\n{detail}" if detail else ""),
            result.metadata["diagnostics"],
            metadata=result.metadata,
        )


def _grid_count(intervals: float) -> int:
    # Allow roundoff at an integer endpoint without accepting an extra grid step.
    tolerance = min(1e-6, 64 * np.finfo(float).eps * max(1, abs(intervals)))
    return int(np.floor(intervals + tolerance)) + 1


def _matches_grid(offsets: np.ndarray) -> bool:
    # Check normalized coordinates so the rounding allowance is a fraction of a grid step.
    return bool(np.allclose(offsets, np.arange(len(offsets)), rtol=0, atol=1e-6))


def _transient_max_step(analysis: Transient) -> float:
    if analysis.max_step_s is not None:
        return analysis.max_step_s
    # ngspice's .tran default under the normal step-size limit.
    return min(analysis.step_s, (analysis.stop_s - analysis.start_s) / 50)


def _transient_args(analysis: Transient) -> dict:
    return {
        "step_time": analysis.step_s,
        "end_time": analysis.stop_s,
        "start_time": analysis.start_s,
        "max_time": analysis.max_step_s,
    }


class InSpiceSimulator:
    """Adapter implementing :class:`~spicelab.ports.Simulator`."""

    def __init__(self, electronics_dir: Path) -> None:
        ensure_spice_sandbox_env()
        self.electronics_dir = electronics_dir
        self.models_dir = electronics_dir / "models"

    def run(
        self,
        bench: Bench,
        analysis: Analysis,
        *,
        models_dir: Path,
        bench_params: dict[str, Any],
        model_includes: list[str] | None = None,
        live: LiveViewer | None = None,
        save_signals: tuple[str, ...] = (),
        solver_options: SolverOptions | None = None,
        device_parameters: Mapping[DeviceParameter, float] | None = None,
    ) -> SimulationResult:
        from InSpice import Simulator
        from skidl import SPICE

        if live is not None and not isinstance(analysis, Transient):
            print(
                "Live view applies only to transient analyses; running without scope.",
                file=sys.stderr,
            )

        includes = list(model_includes or [])
        if not includes and hasattr(bench, "spicelab_models"):
            includes = list(bench.spicelab_models)  # type: ignore[attr-defined]

        circuit = build_circuit(bench, bench_params).generate_netlist(tool=SPICE, do_backup=False)
        _attach_models(circuit, models_dir, includes)
        model_configuration = (
            apply_device_variation(circuit, device_parameters, list(circuit.includes), models_dir)
            if device_parameters is not None
            else None
        )

        requested = tuple(signal.lower() for signal in save_signals)
        for signal in requested:
            if not _SAVE_SIGNAL.fullmatch(signal):
                raise ValueError(
                    f"Invalid SPICE save signal {signal!r}; use i(source) or @device[param]"
                )
            if isinstance(analysis, AcSweep) and signal.startswith("@"):
                raise ValueError(
                    f"AC device parameter {signal!r} may contain DC operating-point data; "
                    "use a voltage-source current probe for AC"
                )

        ngspice = shared_ngspice()
        simulation = Simulator.factory(ngspice_shared=ngspice).simulation(circuit)
        options = solver_options or SolverOptions()
        simulation.options(
            **{
                name: value
                for name, value in (
                    ("reltol", options.relative_tolerance),
                    ("abstol", options.current_tolerance_a),
                    ("vntol", options.voltage_tolerance_v),
                )
                if value is not None
            }
        )
        if requested:
            simulation.save_internal_parameters(*requested)
        meta: dict[str, Any] = {
            "analysis": analysis,
            "solver_options": options,
            "simulator_version": ngspice.ngspice_version,
        }

        if model_configuration is not None:
            meta["model_configuration"] = model_configuration

        with ngspice.capture_diagnostics() as diagnostics:
            try:
                kind, wave = self._execute(simulation, ngspice, analysis, meta, live)
            except (NameError, KeyError, NotImplementedError, RuntimeError) as exc:
                detail = "\n".join(diagnostics)
                raise SimulationError(
                    f"ngspice {type(analysis).__name__} failed: {exc}\n{detail}",
                    tuple(diagnostics),
                    metadata=meta,
                ) from exc
        if any(
            fragment in line.lower()
            for line in diagnostics
            for fragment in ("timestep too small", "simulation interrupted", "aborted")
        ):
            detail = "\n".join(diagnostics)
            raise SimulationError(
                f"ngspice {kind} did not complete:\n{detail}", tuple(diagnostics), metadata=meta
            )

        meta["diagnostics"] = tuple(diagnostics)
        try:
            result = _to_result(wave, kind, meta)
            _validate_coverage(result, analysis)
            for signal in requested:
                if signal not in result.data.columns:
                    raise KeyError(f"ngspice did not return requested signal {signal!r}")
        except (ValueError, KeyError) as exc:
            if model_configuration is None:
                raise
            raise SimulationError(
                str(exc), tuple(diagnostics), converged=None, metadata=meta
            ) from exc
        return result

    def _execute(
        self,
        simulation,
        ngspice: StreamingNgSpice,
        analysis: Analysis,
        meta: dict,
        live: LiveViewer | None,
    ):
        if isinstance(analysis, OperatingPoint):
            return "operating_point", simulation.operating_point()
        if isinstance(analysis, DcSweep):
            meta["sweep_source"] = analysis.source
            sweep = slice(analysis.start, analysis.stop, analysis.step)
            return "dc", simulation.dc(**{analysis.source: sweep})
        if isinstance(analysis, Transient):
            if live is not None:
                return "transient", self._run_live_transient(simulation, ngspice, analysis, live)
            return "transient", simulation.transient(**_transient_args(analysis))
        if isinstance(analysis, AcSweep):
            return "ac", simulation.ac(
                analysis.variation,
                analysis.points,
                analysis.start_hz,
                analysis.stop_hz,
            )
        raise ValueError(f"Unknown analysis {analysis!r}")

    def _run_live_transient(
        self,
        simulation,
        ngspice: StreamingNgSpice,
        analysis: Transient,
        live: LiveViewer,
    ):
        simulation.transient(**_transient_args(analysis), run=False)
        trace = LiveTrace(stop_s=analysis.stop_s, options=live.options)
        pacer = Pacer(analysis.stop_s, live.options.duration_s)
        try:
            ngspice.destroy()
            ngspice.load_circuit(str(simulation))
            ngspice.start_streaming(trace, pacer)
            live.watch(trace)
            if not ngspice.wait_idle():
                raise RuntimeError("Timed out waiting for live transient simulation")
        except BaseException:
            ngspice.halt_if_running()
            raise
        finally:
            ngspice.detach_trace()
        plot_name = ngspice.last_plot
        if plot_name == "const":
            raise RuntimeError("Live transient simulation produced no plot")
        return ngspice.plot(simulation, plot_name).to_analysis()
