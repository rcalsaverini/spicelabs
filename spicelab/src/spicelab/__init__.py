"""Public API for electronics experiments and tests."""

from spicelab.adapters.ngspice_env import ensure_spice_sandbox_env

ensure_spice_sandbox_env()

from spicelab import testing
from spicelab.adapters import plots as plots
from spicelab.adapters.skidl_build import circuit_block
from spicelab.bootstrap import get_bootstrap
from spicelab.domain import measure, statistics, tolerance
from spicelab.domain.analysis import AcSweep, DcSweep, OperatingPoint, SolverOptions, Transient
from spicelab.domain.results import BreadboardPlan, SimulationResult

_b = get_bootstrap()


def simulate(bench, analysis, **params) -> SimulationResult:
    return _b.simulate(bench, analysis, **params)


def monte_carlo(bench, analysis, measure_fn, *, trials: int, seed: int, **params):
    return _b.monte_carlo(bench, analysis, measure_fn, trials=trials, seed=seed, **params)


def breadboard(bench, board: str, **params) -> BreadboardPlan:
    return _b.breadboard(bench, board, **params)


def save_csv(name: str, frame, filename: str):
    return _b.reporter.save_csv(name, frame, filename)


def save_text(name: str, text: str, filename: str):
    return _b.reporter.save_text(name, text, filename)


def save_figure(name: str, fig, filename: str):
    return _b.reporter.save_figure(name, fig, filename)


__all__ = [
    "AcSweep",
    "BreadboardPlan",
    "DcSweep",
    "OperatingPoint",
    "SimulationResult",
    "SolverOptions",
    "Transient",
    "breadboard",
    "circuit_block",
    "measure",
    "monte_carlo",
    "plots",
    "save_csv",
    "save_figure",
    "save_text",
    "simulate",
    "testing",
    "statistics",
    "tolerance",
]
