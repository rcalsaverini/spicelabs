"""Port protocols implemented by adapters."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import pandas as pd

from spicelab.domain.analysis import AcSweep, DcSweep, OperatingPoint, SolverOptions, Transient
from spicelab.domain.live import LiveOptions, LiveTrace
from spicelab.domain.netlist import Netlist
from spicelab.domain.results import BreadboardPlan, SimulationResult
from spicelab.domain.tolerance import DeviceParameter

Bench = Callable[..., None]
MeasureFn = Callable[[SimulationResult], float]


@runtime_checkable
class LiveViewer(Protocol):
    options: LiveOptions

    def watch(self, trace: LiveTrace) -> None: ...


@runtime_checkable
class Simulator(Protocol):
    def run(
        self,
        bench: Bench,
        analysis: OperatingPoint | DcSweep | AcSweep | Transient,
        *,
        models_dir: Path,
        bench_params: dict[str, Any],
        model_includes: list[str] | None = None,
        live: LiveViewer | None = None,
        save_signals: tuple[str, ...] = (),
        solver_options: SolverOptions | None = None,
        device_parameters: Mapping[DeviceParameter, float] | None = None,
    ) -> SimulationResult: ...


@runtime_checkable
class NetlistReader(Protocol):
    def read(self, bench: Bench, *, models_dir: Path, bench_params: dict[str, Any]) -> Netlist: ...


@runtime_checkable
class BreadboardPlanner(Protocol):
    def plan(self, netlist: Netlist, *, board: str) -> BreadboardPlan: ...


@runtime_checkable
class Reporter(Protocol):
    def ensure_run_dir(self, name: str) -> Path: ...

    def save_csv(self, name: str, frame: pd.DataFrame, filename: str) -> Path: ...

    def save_text(self, name: str, text: str, filename: str) -> Path: ...

    def save_figure(self, name: str, fig: Any, filename: str) -> Path: ...
