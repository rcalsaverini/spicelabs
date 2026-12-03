"""Run SKiDL benches through InSpice/ngspice."""

from __future__ import annotations

import builtins
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from spicelab.adapters.ngspice_env import (
    ensure_ngspice_library_path,
    ensure_spice_sandbox_env,
    reset_skidl,
)
from spicelab.adapters.ngspice_live import shared_ngspice
from spicelab.domain.live import LiveTrace, Pacer

if TYPE_CHECKING:
    from spicelab.ports import LiveViewer
from spicelab.domain.analysis import AcSweep, DcSweep, OperatingPoint, Transient
from spicelab.domain.results import SimulationResult
from spicelab.domain.tolerance import trial_transistor_bf
from spicelab.ports import Bench

Analysis = OperatingPoint | DcSweep | AcSweep | Transient


def _build_pyspice_circuit(bench: Bench, bench_params: dict[str, Any]):
    ensure_spice_sandbox_env()
    reset_skidl()
    bench(**bench_params)
    from skidl import SPICE

    return builtins.default_circuit.generate_netlist(tool=SPICE)


def _attach_models(circuit, models_dir: Path, includes: list[str]) -> None:
    for name in includes:
        path = models_dir / name
        if path.is_file():
            circuit.include(str(path.resolve()))


def _apply_bf_override(circuit) -> None:
    bf = trial_transistor_bf()
    if bf is not None and hasattr(circuit, "parameter"):
        circuit.parameter("BC547_BF", str(bf))


def _normalize(name: str) -> str:
    return name.lower()


def _wave_to_dataframe(wave, analysis: str, metadata: dict) -> pd.DataFrame:
    if hasattr(wave, "nodes"):
        columns: dict[str, np.ndarray] = {}
        for key, node in wave.nodes.items():
            if key.startswith("v-") and key.endswith("sweep"):
                continue
            data = np.asarray(node.data, dtype=float).reshape(-1)
            columns[_normalize(key)] = data
        frame = pd.DataFrame(columns)
        x_vals: np.ndarray | None = None
        for key, node in wave.nodes.items():
            if "sweep" in key.lower():
                x_vals = np.asarray(node.data, dtype=float).reshape(-1)
                break
        if x_vals is None:
            for node in wave.nodes.values():
                if hasattr(node, "x") and node.x is not None:
                    x_vals = np.asarray(node.x, dtype=float).reshape(-1)
                    break
        if x_vals is not None and len(x_vals) == len(frame):
            if analysis == "transient":
                frame.insert(0, "time", x_vals)
            elif analysis == "ac":
                frame.insert(0, "frequency", x_vals)
            else:
                frame.insert(0, "sweep", x_vals)
        elif analysis == "dc":
            frame.insert(0, "sweep", np.arange(len(frame), dtype=float))
        return frame
    raise TypeError(f"Unexpected analysis result type: {type(wave)}")


def _op_to_dataframe(wave) -> pd.DataFrame:
    rows = {k.lower(): float(v.data[0]) for k, v in wave.nodes.items()}
    return pd.DataFrame([rows])


class InSpiceSimulator:
    """Adapter implementing :class:`~spicelab.ports.Simulator`."""

    def __init__(self, electronics_dir: Path) -> None:
        ensure_spice_sandbox_env()
        self.electronics_dir = electronics_dir
        self.models_dir = electronics_dir / "models"
        ensure_ngspice_library_path()

    def run(
        self,
        bench: Bench,
        analysis: Analysis,
        *,
        models_dir: Path,
        bench_params: dict[str, Any],
        model_includes: list[str] | None = None,
        live: LiveViewer | None = None,
    ) -> SimulationResult:
        from InSpice import Simulator

        if live is not None and not isinstance(analysis, Transient):
            print(
                "Live view applies only to transient analyses; running without scope.",
                file=sys.stderr,
            )

        includes = list(model_includes or [])
        if not includes and hasattr(bench, "spicelab_models"):
            includes = list(bench.spicelab_models)  # type: ignore[attr-defined]

        circuit = _build_pyspice_circuit(bench, bench_params)
        _attach_models(circuit, models_dir, includes)
        _apply_bf_override(circuit)

        simulator = Simulator.factory(ngspice_shared=shared_ngspice())
        simulation = simulator.simulation(circuit)
        meta: dict[str, Any] = {"analysis": analysis}

        if isinstance(analysis, OperatingPoint):
            op = simulation.operating_point()
            frame = _op_to_dataframe(op)
            return SimulationResult(frame, "operating_point", meta)

        nodes_to_save = _discover_save_nodes(bench_params)
        if nodes_to_save:
            simulation.save(*nodes_to_save)

        if isinstance(analysis, DcSweep):
            meta["sweep_source"] = analysis.source
            src = analysis.source
            wave = simulation.dc(**{src: slice(analysis.start, analysis.stop, analysis.step)})
            frame = _wave_to_dataframe(wave, "dc", meta)
            return SimulationResult(frame, "dc", meta)

        if isinstance(analysis, Transient):
            if live is not None:
                return self._run_live_transient(
                    simulation,
                    analysis,
                    meta,
                    live,
                )
            wave = simulation.transient(step_time=analysis.step_s, end_time=analysis.stop_s)
            frame = _wave_to_dataframe(wave, "transient", meta)
            return SimulationResult(frame, "transient", meta)

        if isinstance(analysis, AcSweep):
            wave = simulation.ac(
                analysis.variation,
                analysis.points,
                analysis.start_hz,
                analysis.stop_hz,
            )
            frame = _wave_to_dataframe(wave, "ac", meta)
            return SimulationResult(frame, "ac", meta)

        raise ValueError(f"Unknown analysis {analysis!r}")

    def _run_live_transient(
        self,
        simulation,
        analysis: Transient,
        meta: dict[str, Any],
        live: LiveViewer,
    ) -> SimulationResult:
        ngspice = shared_ngspice()

        simulation.transient(
            step_time=analysis.step_s,
            end_time=analysis.stop_s,
            run=False,
        )

        trace = LiveTrace(stop_s=analysis.stop_s, options=live.options)
        pacer = Pacer(analysis.stop_s, live.options.duration_s)
        try:
            ngspice.destroy()
            ngspice.load_circuit(str(simulation))
            ngspice.start_streaming(trace, pacer)
            live.watch(trace)
            ngspice.wait_idle()
        except KeyboardInterrupt:
            ngspice.halt_if_running()
            raise
        finally:
            ngspice.detach_trace()
        plot_name = ngspice.last_plot
        if plot_name == "const":
            raise RuntimeError("Live transient simulation failed")
        wave = ngspice.plot(simulation, plot_name).to_analysis()
        frame = _wave_to_dataframe(wave, "transient", meta)
        return SimulationResult(frame, "transient", meta)


def _discover_save_nodes(bench_params: dict[str, Any]) -> list[str]:
    return []
