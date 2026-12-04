"""Wire adapters to use cases."""

from __future__ import annotations

from pathlib import Path

from spicelab.adapters.bblayout_planner import BblayoutPlanner
from spicelab.adapters.fs_reporter import FsReporter
from spicelab.adapters.inspice_simulator import InSpiceSimulator
from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.adapters.scope_view import MatplotlibScope
from spicelab.adapters.skidl_circuit import SkidlNetlistReader
from spicelab.app import usecases
from spicelab.domain.live import LiveOptions
from spicelab.ports import LiveViewer


def find_electronics_dir() -> Path:
    here = Path(__file__).resolve().parents[3]
    cand = here / "electronics"
    if cand.is_dir():
        return cand
    root = Path.cwd()
    if (root / "electronics").is_dir():
        return root / "electronics"
    return cand


class _Bootstrap:
    def __init__(self, electronics_dir: Path | None = None) -> None:
        self.electronics_dir = electronics_dir or find_electronics_dir()
        self.models_dir = self.electronics_dir / "models"
        catalog = PartsCatalog(self.models_dir)
        self.simulator = InSpiceSimulator(self.electronics_dir)
        self.netlist_reader = SkidlNetlistReader(catalog)
        self.breadboard_planner = BblayoutPlanner()
        self.reporter = FsReporter(self.electronics_dir)

    def simulate(self, bench, analysis, **params):
        return usecases.simulate(
            self.simulator,
            bench,
            analysis,
            models_dir=self.models_dir,
            live=_live_viewer,
            **params,
        )

    def monte_carlo(self, bench, analysis, measure_fn, *, trials, seed, **params):
        return usecases.monte_carlo(
            self.simulator,
            bench,
            analysis,
            measure_fn,
            trials=trials,
            seed=seed,
            models_dir=self.models_dir,
            **params,
        )

    def physical_netlist(self, bench, **params):
        return self.netlist_reader.read(bench, models_dir=self.models_dir, bench_params=params)

    def breadboard(self, bench, board: str, **params):
        return usecases.plan_breadboard(
            self.netlist_reader,
            self.breadboard_planner,
            bench,
            board=board,
            models_dir=self.models_dir,
            **params,
        )


_CTX = _Bootstrap()
_live_viewer: LiveViewer | None = None


def enable_live(options: LiveOptions | None = None) -> MatplotlibScope:
    """Attach a live scope to ``simulate()`` calls until cleared."""
    global _live_viewer
    _live_viewer = MatplotlibScope(options or LiveOptions())
    return _live_viewer  # type: ignore[return-value]


def disable_live() -> None:
    global _live_viewer
    _live_viewer = None


def get_bootstrap() -> _Bootstrap:
    return _CTX
