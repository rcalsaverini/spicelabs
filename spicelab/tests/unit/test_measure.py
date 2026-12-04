import numpy as np
import pandas as pd
import pytest
from spicelab.domain.measure import crossing
from spicelab.domain.results import SimulationResult

from spicelab import measure


def test_crossing_interpolation():
    df = pd.DataFrame({"sweep": [0, 1, 2, 3], "out": [0.0, 1.0, 3.0, 5.0]})
    result = SimulationResult(df, "dc")
    assert crossing(result, "out", level=2.0) == 1.5


def waveform(time, out, **signals):
    return SimulationResult(
        pd.DataFrame({"time": time, "out": out, **signals}),
        "transient",
        {"axis": "time", "units": {"time": "s", "out": "V"}},
    )


def test_plateaus_touching_and_descending_sweep():
    result = waveform([0, 1, 3, 4, 6, 9, 10, 12, 13], [-1, 0, 0, 1, 0, -1, 0, -1, 0])
    np.testing.assert_array_equal(measure.crossings(result, "OUT", level=0), [1])
    np.testing.assert_array_equal(
        measure.crossings(result, "out", level=0, direction="falling"), [6]
    )
    assert crossing(result, "out", level=0, window=(1, 2)) == 1
    assert not measure.crossings(result, "out", level=0, window=(1.5, 2.5)).size

    dc = SimulationResult(pd.DataFrame({"sweep": [4, 2, 1], "out": [0, 1, 3]}), "dc")
    assert crossing(dc, "out", level=2) == 1.5


def test_chatter_is_rejected_without_shifting_threshold():
    result = waveform(np.arange(12), [-1, -0.1, 0.1, -0.1, 0.2, 1, 0.1, -0.1, 0.1, -0.2, -1, -0.1])
    np.testing.assert_allclose(measure.crossings(result, "out", level=0), [1.5, 3 + 1 / 3, 7.5])
    assert crossing(result, "out", level=0, hysteresis=0.5) == pytest.approx(3 + 1 / 3)
    assert crossing(result, "out", level=0, direction="falling", hysteresis=0.5) == pytest.approx(
        8 + 1 / 3
    )
    assert not measure.crossings(result, "out", level=0, hysteresis=2).size


def test_nonuniform_square_wave_with_incomplete_cycles():
    # Rises at 2, 12, 22 and 32. Falls at 5, 15 and 25. Capture ends mid-high.
    time = [
        0,
        1.5,
        2.5,
        3,
        4.5,
        5.5,
        9,
        11.5,
        12.5,
        14.5,
        15.5,
        21.5,
        22.5,
        24.5,
        25.5,
        31.5,
        32.5,
        33,
    ]
    out = [0, 0, 4, 4, 4, 0, 0, 0, 4, 4, 0, 0, 4, 4, 0, 0, 4, 4]
    result = waveform(time, out)
    np.testing.assert_array_equal(measure.crossings(result, "out", level=2), [2, 12, 22, 32])
    assert crossing(result, "out", level=2, occurrence=3) == 22
    assert measure.period(result, "out", level=2) == 10
    assert measure.frequency(result, "out", level=2, direction="falling") == 0.1
    assert measure.duty_cycle(result, "out", low=0, high=4, window=(3, 33)) == 0.3
    assert measure.pulse_width(result, "out", level=2, occurrence=3) == 3
    assert measure.pulse_width(result, "out", level=2, direction="falling") == 7
    assert measure.rise_time(result, "out", low=0.4, high=3.6) == pytest.approx(0.8)
    assert measure.fall_time(result, "out", low=0.4, high=3.6) == pytest.approx(0.8)
    assert measure.mean(result, "out", window=(2, 12)) == pytest.approx(1.2)
    # Two unit-length ramps contribute 2*16/3 to the integral of the square.
    assert measure.rms(result, "out", window=(2, 12)) == pytest.approx(np.sqrt(64 / 15))
    with pytest.raises(ValueError, match="complete pulse"):
        measure.pulse_width(result, "out", level=2, occurrence=4)
    for fn, levels in [(measure.period, {"level": 2}), (measure.duty_cycle, {"low": 0, "high": 4})]:
        with pytest.raises(ValueError, match="complete cycle"):
            fn(result, "out", window=(3, 18), **levels)


def test_transition_does_not_pair_different_edges():
    result = waveform([0, 1, 2, 3, 5], [0, 2, 0, 0, 4])
    assert measure.rise_time(result, "out", low=1, high=3) == pytest.approx(1)
    with pytest.raises(ValueError, match="complete rising"):
        measure.rise_time(result, "out", low=1, high=3, window=(0, 3))


def test_propagation_pairs_edges_and_rejects_a_missing_target():
    result = waveform(
        np.arange(10),
        [0, 2, 0, 0, 0, 2, 0, 0, 2, 0],
        flipped=[2, 2, 0, 2, 2, 2, 0, 2, 2, 2],
        late=[0, 0, 0, 0, 0, 0, 2, 0, 0, 0],
    )
    assert (
        measure.propagation_delay(
            result, "out", "flipped", trigger_level=1, target_level=1, target_direction="falling"
        )
        == 1
    )
    assert (
        measure.propagation_delay(
            result, "out", "late", trigger_level=1, target_level=1, occurrence=2
        )
        == 1
    )
    assert measure.propagation_delay(result, "out", "out", trigger_level=1, target_level=1) == 0
    with pytest.raises(ValueError, match="target crossing"):
        measure.propagation_delay(result, "out", "late", trigger_level=1, target_level=1)


def test_irregular_sine_window_and_dc_offset():
    time = 4 * np.linspace(0, 1, 4001) ** 1.7
    result = waveform(time, 2 + 3 * np.sin(2 * np.pi * time))
    window = (0.23, 3.23)
    assert measure.mean(result, "out", window=window) == pytest.approx(2, abs=1e-5)
    assert measure.dc_offset(result, "out", window=window) == pytest.approx(2, abs=1e-5)
    assert measure.rms(result, "out", window=window) == pytest.approx(np.sqrt(8.5), abs=1e-5)
    assert measure.peak_to_peak(result, "out", window=window) == pytest.approx(6, abs=1e-4)
    assert measure.period(result, "out", level=2, window=window) == pytest.approx(1, abs=1e-7)


def test_irregular_ramp_with_interpolated_window_boundaries():
    result = waveform([0, 0.1, 0.2, 2.8, 3], [0, 0.1, 0.2, 2.8, 3])
    window = (0.5, 2.5)  # No interior samples
    assert measure.mean(result, "out", window=window) == 1.5
    assert measure.rms(result, "out", window=window) == pytest.approx(np.sqrt(31 / 12))
    assert measure.minimum(result, "out", window=window) == 0.5
    assert measure.maximum(result, "out", window=window) == 2.5
    assert measure.peak_to_peak(result, "out", window=window) == 2


@pytest.mark.parametrize(("initial", "final"), [(1, 5), (5, -1)])
def test_shifted_rc_step(initial, final):
    time = np.r_[0, 0.5, 0.5 + np.geomspace(1e-4, 1, 300)]
    response = final + (initial - final) * np.exp(-np.maximum(time - 0.5, 0) / 0.2)
    result = waveform(time, response)
    assert measure.time_constant(
        result, "out", initial=initial, final=final, start=0.5
    ) == pytest.approx(0.2, rel=2e-4)
    with pytest.raises(ValueError, match="RC threshold"):
        measure.time_constant(
            result, "out", initial=initial, final=final, start=0.5, window=(0, 0.6)
        )


def test_constant_is_valid_for_statistics_but_has_no_timing():
    result = waveform([0, 0.2, 3], [2, 2, 2])
    assert measure.rms(result, "out") == 2
    assert measure.peak_to_peak(result, "out") == 0
    assert not measure.crossings(result, "out", level=2).size
    with pytest.raises(ValueError, match="crossing"):
        crossing(result, "out", level=2)
    with pytest.raises(ValueError, match="complete cycle"):
        measure.duty_cycle(result, "out", low=0, high=2)


@pytest.mark.parametrize("time", [[0], [0, 0], [0, -1], [0, np.nan]])
def test_invalid_time_axes(time):
    result = waveform(time, np.ones(len(time)))
    with pytest.raises(ValueError):
        measure.mean(result, "out")


def test_invalid_signal_window_and_missing_coordinate():
    result = waveform([0, 1], [-1, 1])
    with pytest.raises(ValueError, match="window"):
        crossing(result, "out", level=0, window=(-1, 1))
    with pytest.raises(ValueError, match="one-based"):
        crossing(result, "out", level=0, occurrence=0)
    with pytest.raises(ValueError, match="must be real"):
        measure.mean(waveform([0, 1], [1j, 2j]), "out")
    with pytest.raises(ValueError, match="finite"):
        measure.rms(waveform([0, 1], [0, np.inf]), "out")
    with pytest.raises(KeyError):
        measure.mean(result, "missing")
    with pytest.raises(ValueError, match="coordinate"):
        crossing(SimulationResult(pd.DataFrame({"out": [0, 1]}), "dc"), "out", level=0.5)


def test_ac_transfer_and_cutoff_between_samples():
    freq = [10, 100, 1000]
    response = np.array([1, 0.8, 0.4]) * np.exp(-1j * np.pi / 4)
    reference = np.array([1j, -1, -1j]) * 2
    result = SimulationResult(
        pd.DataFrame({"frequency": freq, "out": response * reference, "vin": reference}), "ac"
    )
    np.testing.assert_allclose(measure.gain(result, "out", "vin"), abs(response))
    assert measure.gain(result, "out", "vin", frequency_hz=100, db=True) == pytest.approx(
        20 * np.log10(0.8)
    )
    assert measure.phase(
        result, "out", "vin", frequency_hz=np.sqrt(100 * 1000), degrees=True
    ) == pytest.approx(-45)
    assert measure.db_cutoff_3(result, "out", reference="vin") == pytest.approx(
        100 * 10 ** ((0.8 - 1 / np.sqrt(2)) / 0.4)
    )
    with pytest.raises(ValueError, match="outside"):
        measure.phase(result, "out", frequency_hz=1)
    with pytest.raises(ValueError, match="half-power"):
        measure.db_cutoff_3(result, "out", reference="vin", passband=2)


def test_zero_ac_response_and_highpass():
    result = SimulationResult(
        pd.DataFrame({"frequency": [10, 100, 1000], "out": [0, 0.6j, 1j], "vin": [1, 1, 1]}),
        "ac",
    )
    assert measure.gain(result, "out", "vin", frequency_hz=10) == 0
    assert measure.gain(result, "out", "vin", frequency_hz=10, db=True) == -np.inf
    with pytest.raises(ValueError, match="Phase is undefined"):
        measure.phase(result, "out", frequency_hz=10)
    with pytest.raises(ValueError, match="zero reference"):
        measure.gain(result, "vin", "out")
    assert measure.db_cutoff_3(result, "out", direction="rising") == pytest.approx(
        100 * 10 ** ((1 / np.sqrt(2) - 0.6) / 0.4)
    )


def test_signed_power_and_energy_with_nonuniform_sampling():
    time = np.array([0, 0.3, 2, 3])
    result = waveform(time, time, ret=-time, amps=-time, watts=-2 * time**2)
    result.metadata["units"].update(ret="V", amps="A", watts="W")
    window = (0.5, 2.5)
    np.testing.assert_allclose(
        measure.instantaneous_power(result, "out", "ret", current="AMPS"), -2 * time**2
    )
    expected = -2 / 3 * (2.5**3 - 0.5**3)
    assert measure.energy(result, "out", "ret", current="amps", window=window) == pytest.approx(
        expected
    )
    assert measure.average_power(
        result, "out", "ret", current="amps", window=window
    ) == pytest.approx(expected / 2)
    np.testing.assert_allclose(
        measure.instantaneous_power(result, power_signal="watts"), -2 * time**2
    )
    # Saved watts are already power samples; on [.3, 2] their interpolant is linear.
    assert measure.energy(result, power_signal="watts", window=(0.3, 2)) == pytest.approx(
        -(2**2 + 0.3**2) * (2 - 0.3)
    )
    with pytest.raises(ValueError, match="amperes"):
        measure.energy(result, "out", current="watts")
    with pytest.raises(ValueError, match="watts"):
        measure.energy(result, power_signal="amps")
    with pytest.raises(KeyError):
        measure.energy(result, "out", current="absent")


def test_duty_cycle_weights_complete_cycles_by_duration():
    # Complete cycles in the window are [3, 7] and [7, 15], high for 1 and 6 s.
    # The preceding pulse starts outside the window, and the final pulse has no following rise.
    edges = np.array([0.5, 1.5, 3, 4, 7, 13, 15, 16, 17])
    time = np.r_[0, (edges[:, None] + [-0.1, 0.1]).ravel(), 18]
    out = np.r_[0, np.tile([0, 1, 1, 0], 4), 0, 1, 1]
    result = waveform(time, out)
    assert measure.period(result, "out", level=0.5, window=(2, 18)) == pytest.approx(14 / 3)
    assert measure.duty_cycle(result, "out", low=0, high=1, window=(2, 15.5)) == pytest.approx(
        7 / 12
    )


def test_current_sweep_coordinate_cannot_be_used_as_branch_current():
    result = SimulationResult(
        pd.DataFrame({"sweep": [0, 1], "out": [0, 2]}),
        "dc",
        {"axis": "sweep", "units": {"sweep": "A", "out": "V"}},
    )
    with pytest.raises(ValueError, match="amperes"):
        measure.instantaneous_power(result, "out", current="sweep")


@pytest.mark.parametrize("unit", ["V", "A"])
def test_db_gain_accepts_matching_known_units(unit):
    result = SimulationResult(
        pd.DataFrame({"frequency": [10, 100], "out": [2j, -4], "ref": [1, 2j]}),
        "ac",
        {"units": {"out": unit, "ref": unit}},
    )
    np.testing.assert_allclose(measure.gain(result, "OUT", "REF", db=True), 20 * np.log10(2))


def test_db_gain_rejects_known_voltage_current_ratio():
    result = SimulationResult(
        pd.DataFrame({"frequency": [10, 100], "out": [2j, -4], "i(v1)": [1j, -2]}),
        "ac",
        {"units": {"out": "V", "i(v1)": "A"}},
    )
    np.testing.assert_allclose(measure.gain(result, "OUT", "I(V1)"), 2)
    np.testing.assert_allclose(measure.gain(result, "I(V1)", "OUT"), 0.5)
    with pytest.raises(ValueError, match=r"dB gain requires matching units.*V.*A"):
        measure.gain(result, "OUT", "I(V1)", db=True)


@pytest.mark.parametrize("units", [{}, {"out": "V"}, {"out": "V", "ref": None}])
def test_db_gain_accepts_legacy_results_with_unknown_units(units):
    result = SimulationResult(
        pd.DataFrame({"frequency": [10, 100], "out": [2j, -4], "ref": [1, 2j]}),
        "ac",
        {"units": units},
    )
    assert measure.gain(result, "out", "ref", frequency_hz=10, db=True) == pytest.approx(
        20 * np.log10(2)
    )
