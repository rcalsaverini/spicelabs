from __future__ import annotations

import threading
import time

import numpy as np
import pytest
from skidl.pyspice import C, Net, R, V
from spicelab.adapters.inspice_simulator import InSpiceSimulator
from spicelab.adapters.ngspice_env import ensure_spice_sandbox_env
from spicelab.app import usecases
from spicelab.bootstrap import find_electronics_dir
from spicelab.domain.live import LiveOptions, LiveTrace
from spicelab.ports import LiveViewer

from spicelab import Transient


class RecordingViewer:
    """Fake scope that records snapshots while the solver runs."""

    options = LiveOptions(duration_s=1.0, signals=("vout",))

    def __init__(self) -> None:
        self.snapshots: list[tuple[list[float], dict[str, list[float]], bool, bool, str]] = []
        self._stop = threading.Event()

    def watch(self, trace: LiveTrace) -> None:
        seen_growth = False
        while not self._stop.is_set():
            snap = trace.snapshot()
            self.snapshots.append(snap)
            times, _, finished, _, _ = snap
            if len(times) >= 3:
                seen_growth = True
            if seen_growth and len(times) >= 30 and not finished:
                trace.request_skip()
            if finished:
                break
            time.sleep(0.005)
        self._stop.set()


def _rc_bench(*, r_ohm=10e3, c_f=100e-9):
    gnd = Net.fetch("0", fixed_name=True)
    ensure_spice_sandbox_env()
    vin = Net("VIN")
    vout = Net("VOUT")
    vsrc = V()
    vsrc.ref = "V1"
    vsrc.value = "PULSE(0 5 0 1u 1u 20m 40m)"
    vsrc["p"] += vin
    vsrc["n"] += gnd
    r1 = R(value=r_ohm)
    r1.ref = "R1"
    r1[1] += vin
    r1[2] += vout
    c1 = C(value=c_f)
    c1.ref = "C1"
    c1[1] += vout
    c1[2] += gnd


@pytest.mark.integration
@pytest.mark.parametrize(
    "analysis",
    [Transient(2e-6, 0.02), Transient(2e-6, 0.02, start_s=1e-3, max_step_s=5e-6)],
)
def test_live_transient_matches_batch(analysis):
    electronics = find_electronics_dir()
    sim = InSpiceSimulator(electronics)
    params = {"r_ohm": 10e3, "c_f": 100e-9}

    viewer = RecordingViewer()
    live = usecases.simulate(
        sim,
        _rc_bench,
        analysis,
        models_dir=electronics / "models",
        live=viewer,  # type: ignore[arg-type]
        **params,
    )
    batch = usecases.simulate(
        sim,
        _rc_bench,
        analysis,
        models_dir=electronics / "models",
        **params,
    )

    assert len(viewer.snapshots) >= 3
    lengths = [len(s[0]) for s in viewer.snapshots]
    assert lengths[-1] > lengths[0]

    time = live["time"].to_numpy()
    np.testing.assert_array_equal(time, batch["time"])
    assert time[0] >= analysis.start_s
    if analysis.max_step_s is not None:
        assert np.diff(time).max() <= analysis.max_step_s + 1e-12

    np.testing.assert_allclose(
        live.data["vout"].to_numpy(),
        batch.data["vout"].to_numpy(),
        rtol=1e-4,
        atol=1e-6,
    )


@pytest.mark.integration
def test_live_viewer_protocol_typing():
    viewer = RecordingViewer()
    assert isinstance(viewer, LiveViewer)
