"""Application use cases — depend on domain and ports only."""

from __future__ import annotations

from dataclasses import asdict
from math import isfinite
from numbers import Integral, Real
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import scipy

from spicelab.domain.analysis import AcSweep, DcSweep, OperatingPoint, SolverOptions, Transient
from spicelab.domain.results import BreadboardPlan, SimulationError, SimulationResult
from spicelab.domain.tolerance import Uncertainty
from spicelab.ports import Bench, BreadboardPlanner, LiveViewer, MeasureFn, NetlistReader, Simulator

Analysis = OperatingPoint | DcSweep | AcSweep | Transient


def simulate(
    simulator: Simulator,
    bench: Bench,
    analysis: Analysis,
    *,
    models_dir: Path,
    model_includes: list[str] | None = None,
    live: LiveViewer | None = None,
    save_signals: tuple[str, ...] = (),
    solver_options: SolverOptions | None = None,
    **bench_params: Any,
) -> SimulationResult:
    return simulator.run(
        bench,
        analysis,
        models_dir=models_dir,
        bench_params=bench_params,
        model_includes=model_includes,
        live=live,
        save_signals=save_signals,
        solver_options=solver_options,
    )


def monte_carlo(
    simulator: Simulator,
    bench: Bench,
    analysis: Analysis,
    measure_fn: MeasureFn,
    *,
    trials: int,
    seed: int,
    models_dir: Path,
    model_includes: list[str] | None = None,
    uncertainty: Uncertainty | None = None,
    save_signals: tuple[str, ...] = (),
    solver_options: SolverOptions | None = None,
    **bench_params: Any,
) -> pd.DataFrame:
    if isinstance(trials, bool) or not isinstance(trials, Integral) or trials < 1:
        raise ValueError("Expected a positive integer trial count")
    if isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0:
        raise ValueError("Expected a nonnegative integer seed")
    if "bf_range" in bench_params:
        raise ValueError("Replace bf_range with explicit device parameter bindings")
    model = uncertainty if uncertainty is not None else Uncertainty()
    model.validate()
    if model.bench.keys() & bench_params.keys():
        raise ValueError("Bench arguments cannot be both fixed and sampled")

    rows = []
    for trial in range(trials):
        spawn_key = (trial,)
        rng = np.random.Generator(
            np.random.PCG64(np.random.SeedSequence(seed, spawn_key=spawn_key))
        )
        samples = model.draw(rng)
        varied_bench = {target: samples[name] for target, name in model.bench.items()}
        varied_devices = {target: samples[name] for target, name in model.devices.items()}
        row = {
            "trial": trial,
            "seed": seed,
            "spawn_key": spawn_key,
            "samples": samples,
            "bench_samples": varied_bench,
            "device_samples": {
                f"{target.reference}.{target.parameter}": value
                for target, value in varied_devices.items()
            },
            "status": "ok",
            "converged": None,
            "measurement": None,
            "diagnostics": (),
            "error_type": None,
            "error": None,
            "simulation_metadata": {},
        }
        try:
            if not all(isfinite(value) for value in samples.values()):
                raise ValueError("Uncertainty draw produced a nonfinite value")
            result = simulator.run(
                bench,
                analysis,
                models_dir=models_dir,
                bench_params=bench_params | varied_bench,
                model_includes=model_includes,
                save_signals=save_signals,
                solver_options=solver_options,
                device_parameters=varied_devices,
            )
        except SimulationError as exc:
            row.update(
                status="simulation_failed",
                converged=exc.converged,
                diagnostics=exc.diagnostics,
                simulation_metadata=exc.metadata,
                error_type=type(exc).__name__,
                error=str(exc),
            )
        except Exception as exc:
            row.update(status="simulation_failed", error_type=type(exc).__name__, error=str(exc))
        else:
            row.update(
                converged=True,
                diagnostics=result.metadata.get("diagnostics", ()),
                simulation_metadata=result.metadata,
            )
            try:
                value = measure_fn(result)
                if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
                    raise ValueError("Measurement must return a finite real scalar")
                row["measurement"] = float(value)
            except Exception as exc:
                row.update(
                    status="measurement_failed", error_type=type(exc).__name__, error=str(exc)
                )
        rows.append(row)

    frame = pd.DataFrame(rows)
    frame["measurement"] = pd.array(frame["measurement"], dtype="Float64")

    def callable_name(function):
        kind = function if hasattr(function, "__qualname__") else type(function)
        return f"{kind.__module__}.{kind.__qualname__}"

    frame.attrs["configuration"] = {
        "seed": int(seed),
        "trials": int(trials),
        "generator": "PCG64",
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "bench": callable_name(bench),
        "measure": callable_name(measure_fn),
        "analysis": {"kind": type(analysis).__name__, **asdict(analysis)},
        "solver_options": asdict(solver_options or SolverOptions()),
        "model_includes": list(model_includes or getattr(bench, "spicelab_models", ())),
        "save_signals": tuple(save_signals),
        "fixed_bench": bench_params.copy(),
        "variables": {
            name: {"distribution": type(distribution).__name__, **asdict(distribution)}
            for name, distribution in sorted(model.variables.items())
        },
        "bench_bindings": dict(model.bench),
        "device_bindings": [
            {**asdict(target), "unit": target.unit, "variable": variable}
            for target, variable in model.devices.items()
        ],
        "correlations": [asdict(group) for group in model.correlations],
    }
    return frame


def plan_breadboard(
    reader: NetlistReader,
    planner: BreadboardPlanner,
    bench: Bench,
    *,
    board: str,
    models_dir: Path,
    **bench_params: Any,
) -> BreadboardPlan:
    netlist = reader.read(bench, models_dir=models_dir, bench_params=bench_params)
    return planner.plan(netlist, board=board)
