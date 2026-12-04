"""Application use cases — depend on domain and ports only."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import pandas as pd

from spicelab.domain.analysis import AcSweep, DcSweep, OperatingPoint, SolverOptions, Transient
from spicelab.domain.results import BreadboardPlan, SimulationResult
from spicelab.domain.tolerance import trial_context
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
    bf_range: tuple[float, float] = (200.0, 450.0),
    **bench_params: Any,
) -> pd.DataFrame:
    rng = random.Random(seed)
    rows: list[dict[str, float]] = []
    for _ in range(trials):
        bf = rng.uniform(*bf_range)
        with trial_context(rng, transistor_bf=bf):
            result = simulator.run(
                bench,
                analysis,
                models_dir=models_dir,
                bench_params=bench_params,
                model_includes=model_includes,
            )
            rows.append({"measurement": measure_fn(result), "transistor_bf": bf})
    return pd.DataFrame(rows)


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
