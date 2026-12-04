"""Analytical reference circuits evaluated by the real ngspice adapter."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from skidl.pyspice import C, I, L, Net, R, V
from spicelab.adapters.fs_reporter import FsReporter
from spicelab.adapters.inspice_simulator import InSpiceSimulator
from spicelab.bootstrap import find_electronics_dir
from spicelab.domain.live import LiveOptions

from spicelab import (
    AcSweep,
    DcSweep,
    OperatingPoint,
    SolverOptions,
    Transient,
    measure,
    plots,
    simulate,
)

pytestmark = pytest.mark.integration


def _series_bench(*, drive="DC 2 AC 1", load="capacitor"):
    gnd = Net.fetch("0", fixed_name=True)
    vin, out = Net("VIN"), Net("OUT")
    source = V(value=drive)
    source.ref = "V1"
    source["p"] += vin
    source["n"] += gnd
    resistor = R(value=1000)
    resistor.ref = "R1"
    resistor[1] += vin
    if load == "rlc":
        midpoint = Net("MID")
        resistor[2] += midpoint
        inductor = L(value=1e-2)
        inductor[1] += midpoint
        inductor[2] += out
    else:
        resistor[2] += out
    if load in ("capacitor", "rlc"):
        element = C(value=1e-6)
    elif load == "inductor":
        element = L(value=1e-2)
    else:
        element = R(value=1000)
    element[1] += out
    element[2] += gnd


def test_rc_ac_retains_frequency_phase_and_complex_csv(tmp_path):
    cutoff = 1 / (2 * np.pi * 1000 * 1e-6)
    result = simulate(_series_bench, AcSweep("dec", 40, cutoff / 10, cutoff * 10))
    frequency = result["frequency"].to_numpy()
    expected = 1 / (1 + 1j * frequency / cutoff)
    np.testing.assert_allclose(result["out"], expected, rtol=1e-7)
    np.testing.assert_allclose(np.angle(result["out"]), np.angle(expected), rtol=1e-7)
    assert measure.db_cutoff_3(result, "out") == pytest.approx(cutoff, rel=0.062)
    assert result.metadata["axis"] == "frequency"
    assert result.metadata["units"]["frequency"] == "Hz"

    path = FsReporter(tmp_path).save_csv("rc", result.data, "ac.csv")
    recovered = pd.read_csv(path, converters={"out": complex})
    np.testing.assert_array_equal(recovered["out"], result["out"])

    figure = plots.bode_plot(result.data, "OUT")
    np.testing.assert_allclose(figure.axes[0].lines[0].get_ydata(), 20 * np.log10(abs(expected)))


def test_rl_ac_retains_signed_current_and_inductor_voltage():
    result = simulate(_series_bench, AcSweep("dec", 8, 100, 1e5), load="inductor")
    impedance = 1j * 2 * np.pi * result["frequency"] * 1e-2
    np.testing.assert_allclose(result["out"], impedance / (1000 + impedance), rtol=1e-7)
    np.testing.assert_allclose(result["i(v1)"], -1 / (1000 + impedance), rtol=1e-7)


def test_rc_transient_retains_nonuniform_time_and_honors_capture_window():
    options = SolverOptions(relative_tolerance=1e-5)
    analysis = Transient(1e-5, 5e-3, start_s=5e-4, max_step_s=2e-5)
    result = simulate(
        _series_bench,
        analysis,
        drive="PULSE(0 1 0 1n 1n 10m 20m)",
        solver_options=options,
    )
    time = result["time"].to_numpy()
    assert time[0] >= analysis.start_s
    assert time[-1] == pytest.approx(analysis.stop_s)
    assert np.diff(time).max() <= analysis.max_step_s + 1e-12
    assert np.ptp(np.diff(time)) > 1e-9
    np.testing.assert_allclose(result["out"], 1 - np.exp(-time / 1e-3), atol=2e-4)
    assert result.metadata["analysis"] == analysis
    assert result.metadata["solver_options"] == options
    assert isinstance(result.metadata["diagnostics"], tuple)
    assert result.metadata["units"]["time"] == "s"


def test_divider_operating_point_resistor_current_and_power():
    result = simulate(
        _series_bench, OperatingPoint(), load="resistor", save_signals=("@R1[i]", "@R1[p]")
    )
    assert len(result.data) == 1
    assert result.metadata["axis"] is None
    assert result["OUT"].iloc[0] == pytest.approx(1)
    assert result["i(V1)"].iloc[0] == pytest.approx(-1e-3)
    assert result["@r1[i]"].iloc[0] == pytest.approx(1e-3)
    assert result["@r1[p]"].iloc[0] == pytest.approx(1e-3)
    assert result.differential_voltage("VIN", "OUT").iloc[0] == pytest.approx(1)
    assert result.differential_voltage("0", "OUT").iloc[0] == pytest.approx(-1)
    assert result.metadata["units"]["@r1[p]"] == "W"
    with pytest.raises(ValueError, match="not a node voltage"):
        result.differential_voltage("i(V1)", "OUT")


def test_dc_voltage_sweep_preserves_signed_coordinates():
    result = simulate(_series_bench, DcSweep("V1", -1, 0.5, 0.25), load="resistor")
    np.testing.assert_allclose(result["sweep"], np.linspace(-1, 0.5, 7))
    np.testing.assert_allclose(result["out"], result["sweep"] / 2, atol=1e-12)
    assert result.metadata["units"]["sweep"] == "V"


def test_dc_current_sweep_uses_amperes():
    def current_bench():
        gnd = Net.fetch("0", fixed_name=True)
        out = Net("OUT")
        current = I(value=0)
        current.ref = "I1"
        current["p"] += gnd
        current["n"] += out
        resistor = R(value=1000)
        resistor[1] += out
        resistor[2] += gnd

    result = simulate(current_bench, DcSweep("I1", 1e-3, 3e-3, 1e-3))
    np.testing.assert_allclose(result["sweep"], [1e-3, 2e-3, 3e-3])
    np.testing.assert_allclose(result["out"], [1, 2, 3])
    assert result.metadata["units"]["sweep"] == "A"
    assert list(result.data.columns) == ["sweep", "out"]


def test_missing_model_and_signals_report_names():
    with pytest.raises(FileNotFoundError, match="missing.lib"):
        simulate(_series_bench, OperatingPoint(), model_includes=["missing.lib"])
    with pytest.raises((KeyError, RuntimeError), match=r"@absent\[i\]"):
        simulate(_series_bench, OperatingPoint(), save_signals=("@absent[i]",))
    result = simulate(_series_bench, OperatingPoint(), load="resistor")
    with pytest.raises(KeyError, match="missing_node"):
        result["missing_node"]


def test_solver_failure_reports_backend_diagnostic():
    with pytest.raises(RuntimeError, match="(?i)vabsent"):
        simulate(_series_bench, DcSweep("VABSENT", 0, 1, 0.1))


def test_rlc_ac_matches_series_transfer_function():
    analysis = AcSweep("lin", 5, 500, 2500)
    result = simulate(_series_bench, analysis, load="rlc")
    omega = 2 * np.pi * result["frequency"]
    z_cap = 1 / (1j * omega * 1e-6)
    total = 1000 + 1j * omega * 1e-2 + z_cap
    np.testing.assert_allclose(result["frequency"], np.linspace(500, 2500, 5))
    np.testing.assert_allclose(result["out"], z_cap / total, rtol=1e-7)


def test_explicit_source_current_save_keeps_default_voltages():
    result = simulate(_series_bench, OperatingPoint(), load="resistor", save_signals=("i(V1)",))
    assert result["i(v1)"].iloc[0] == pytest.approx(-1e-3)
    assert result["out"].iloc[0] == pytest.approx(1)


def test_ac_rejects_device_parameters_that_could_contain_dc_bias():
    with pytest.raises(ValueError, match=r"AC device parameter .*DC operating-point"):
        simulate(_series_bench, AcSweep(), save_signals=("@r1[i]",))


class _SilentViewer:
    options = LiveOptions(duration_s=0)

    def watch(self, trace):
        pass


@pytest.mark.parametrize("live", [False, True], ids=["batch", "live"])
@pytest.mark.parametrize(
    ("analysis", "retained"),
    [
        pytest.param(Transient(1e-5, 5e-3), slice(None, -8), id="missing-tail"),
        pytest.param(Transient(1e-5, 5e-3), slice(-1, None), id="final-sample-only"),
        pytest.param(Transient(1e-5, 5e-3), slice(1, None), id="missing-zero"),
        pytest.param(Transient(1e-5, 5e-3, start_s=5.03e-4), slice(3, None), id="late-start"),
    ],
)
def test_transient_rejects_finite_partial_solver_plot(monkeypatch, live, analysis, retained):
    execute = InSpiceSimulator._execute

    def truncate(self, *args):
        kind, wave = execute(self, *args)
        # Exercise the result path with real solver vectors cut short and no abort message.
        return kind, SimpleNamespace(
            time=np.asarray(wave.time)[retained],
            **{
                group: {
                    key: np.asarray(vector)[retained]
                    for key, vector in getattr(wave, group).items()
                }
                for group in ("nodes", "branches", "internal_parameters")
            },
        )

    monkeypatch.setattr(InSpiceSimulator, "_execute", truncate)
    with pytest.raises(RuntimeError, match="did not complete the requested time range"):
        simulator = InSpiceSimulator(find_electronics_dir())
        simulator.run(
            _series_bench,
            analysis,
            models_dir=simulator.models_dir,
            bench_params={},
            live=_SilentViewer() if live else None,
        )


def test_sweeps_allow_stops_between_grid_points():
    dc = simulate(_series_bench, DcSweep("V1", 1, 0, -0.3))
    np.testing.assert_allclose(dc["sweep"], [1, 0.7, 0.4, 0.1])
    ac = simulate(_series_bench, AcSweep("oct", 2, 10, 45))
    np.testing.assert_allclose(ac["frequency"], [10, 10 * 2**0.5, 20, 20 * 2**0.5, 40])


def test_transient_accepts_first_solver_sample_after_off_grid_start():
    analysis = Transient(1e-5, 5e-3, start_s=5.03e-4)
    result = simulate(_series_bench, analysis)
    assert analysis.start_s < result["time"].iloc[0] <= analysis.start_s + analysis.step_s
