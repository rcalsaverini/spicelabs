"""Analytical reference circuits evaluated by the real ngspice adapter."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from skidl.pyspice import C, DeviceModel, I, L, Net, R, S, V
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

    np.testing.assert_allclose(measure.gain(result, "vin", "i(v1)"), abs(1000 + impedance))
    with pytest.raises(ValueError, match="dB gain requires matching units"):
        measure.gain(result, "vin", "i(v1)", db=True)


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


def test_rc_measurements_against_first_order_response():
    tau = 1e-3
    cutoff = 1 / (2 * np.pi * tau)
    # Offset the frequency grid from cutoff, but sample far enough into the DC passband.
    ac = simulate(
        _series_bench, AcSweep("dec", 25, cutoff / 130, cutoff * 1000 / 130), drive="DC 0 AC 2"
    )
    assert measure.db_cutoff_3(ac, "out", reference="vin", passband=1) == pytest.approx(
        cutoff, rel=8e-4
    )
    assert measure.gain(ac, "out", "vin", frequency_hz=cutoff) == pytest.approx(
        1 / np.sqrt(2), rel=2e-3
    )
    assert measure.phase(ac, "out", "vin", frequency_hz=cutoff, degrees=True) == pytest.approx(
        -45, abs=0.06
    )

    delay, ramp = 0.5e-3, 1e-7
    result = simulate(
        _series_bench,
        Transient(1e-5, 0.014, max_step_s=1e-5),
        drive="PULSE(0 1 0.5m 100n 100n 6m 20m)",
    )
    # A finite input ramp shifts charging by approximately half its duration.
    assert measure.time_constant(result, "out", final=1, start=delay) == pytest.approx(
        tau + ramp / 2, rel=2e-4
    )
    assert measure.propagation_delay(
        result, "vin", "out", trigger_level=0.5, target_level=0.5
    ) == pytest.approx(tau * np.log(2), rel=2e-4)
    assert measure.rise_time(result, "out", low=0.1, high=0.9) == pytest.approx(
        tau * np.log(9), rel=2e-4
    )
    # After 6 tau of charging the decaying initial voltage is still well above 90%.
    assert measure.fall_time(result, "out", low=0.1, high=0.9) == pytest.approx(
        tau * np.log(9), rel=2e-4
    )


def test_switching_load_energy_and_source_sign():
    result = simulate(
        _series_bench,
        Transient(1e-5, 0.011, max_step_s=1e-5),
        load="resistor",
        drive="PULSE(0 4 1m 2u 2u 1.5m 4m)",
        save_signals=("@r1[i]", "@r1[p]"),
    )
    period = 0.004
    width = 0.001502  # Half of each 2 us ramp is above threshold.
    assert measure.period(result, "out", level=1) == pytest.approx(period, rel=1e-6)
    assert measure.pulse_width(result, "out", level=1) == pytest.approx(width, rel=1e-6)
    assert measure.duty_cycle(result, "out", low=0, high=2) == pytest.approx(width / period)
    peak_watts = 4**2 / 2000
    # Squaring a linear voltage ramp gives one third of its peak power on average.
    expected = peak_watts * (0.0015 + 2 * 0.000002 / 3)
    window = (0.001, 0.005)
    assert measure.energy(result, "vin", current="i(v1)", window=window) == pytest.approx(-expected)
    assert measure.energy(result, "vin", "out", current="@r1[i]", window=window) == pytest.approx(
        expected / 2
    )
    assert measure.average_power(result, power_signal="@r1[p]", window=window) == pytest.approx(
        expected / 2 / period, rel=2e-4
    )


def _relaxation_bench():
    gnd = Net.fetch("0", fixed_name=True)
    supply, out, capacitor = Net("SUPPLY"), Net("OUT"), Net("CAP")
    source = V(value="PULSE(0 5 10u 1u 1u 1 2)")
    source["p"] += supply
    source["n"] += gnd
    pullup = R(value=100)
    pullup[1] += supply
    pullup[2] += out
    timing_resistor = R(value=2000)
    timing_resistor[1] += out
    timing_resistor[2] += capacitor
    timing_capacitor = C(value=1e-6)
    timing_capacitor[1] += capacitor
    timing_capacitor[2] += gnd
    switch = S(model=DeviceModel("schmitt", "SW", VT=2.5, VH=5 / 6, RON=1, ROFF=1e9))
    switch["ip"] += capacitor
    switch["in"] += gnd
    switch["op"] += out
    switch["on"] += gnd


def test_relaxation_oscillator_ignores_startup_and_partial_cycles():
    result = simulate(_relaxation_bench, Transient(2e-6, 0.011, max_step_s=2e-6))
    # Capacitor charges toward 5 V through (2k + 100) ohms and discharges toward
    # the divider's 5/101 V through (2k + 100 || 1) ohms, between 5/3 and 10/3 V.
    lower, upper = 5 / 3, 10 / 3
    low_target = 5 / 101
    high_time = 0.0021 * np.log((5 - lower) / (5 - upper))
    low_time = (2000 + 100 / 101) * 1e-6 * np.log((upper - low_target) / (lower - low_target))
    expected_period = high_time + low_time
    window = (0.0031, 0.0107)
    assert measure.period(result, "out", level=2.5, window=window) == pytest.approx(
        expected_period, rel=0.003
    )
    assert measure.period(result, "cap", level=2.5, window=window) == pytest.approx(
        expected_period, rel=0.003
    )
    assert measure.duty_cycle(result, "out", low=0, high=5, window=window) == pytest.approx(
        high_time / expected_period, rel=0.003
    )
