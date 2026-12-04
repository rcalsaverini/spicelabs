"""Voltage divider tests — integration, property, regression."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from circuits.comparator import comparator
from circuits.voltage_divider import voltage_divider
from hypothesis import given, settings
from hypothesis import strategies as st
from skidl.pyspice import Net, V

from spicelab import DcSweep, Transient, measure, simulate, testing

BASE = Path(__file__).parent / "baselines"


def divider_bench(*, r_top=10e3, r_bottom=10e3, vcc=5.0):
    gnd = Net.fetch("0", fixed_name=True)
    vin = Net("VIN")
    vref = Net("VREF")
    out = Net("OUT")
    vcc_net = Net("VCC")
    v1 = V()
    v1.ref = "VCCS"
    v1.value = vcc
    v1["p"] += vcc_net
    v1["n"] += gnd
    voltage_divider(vcc_net, vref, gnd, r_top=r_top, r_bottom=r_bottom)
    vin_src = V()
    vin_src.ref = "V1"
    vin_src.value = 0
    vin_src["p"] += vin
    vin_src["n"] += gnd
    comparator(vin, vref, out, vcc_net, gnd)


def test_integration_divider_sets_threshold():
    vcc = 5.0
    r_top = 10e3
    r_bottom = 10e3
    expected = vcc * r_bottom / (r_top + r_bottom)
    result = simulate(
        divider_bench,
        DcSweep("V1", 0, vcc, 0.05),
        r_top=r_top,
        r_bottom=r_bottom,
        vcc=vcc,
    )
    threshold = measure.crossing(result, "out", level=2.5)
    assert threshold == pytest.approx(expected, abs=0.15)


@settings(deadline=None)
@given(c_f=st.floats(min_value=50e-9, max_value=500e-9))
@pytest.mark.slow
def test_rc_time_increases_with_capacitance(c_f: float):
    from skidl.pyspice import C, R

    def rc_bench(*, capacitance):
        gnd = Net.fetch("0", fixed_name=True)
        vin = Net("VIN")
        node = Net("VCAP")
        vsrc = V()
        vsrc.ref = "V1"
        vsrc.value = "PULSE(0 5 0 1u 1u 50m 100m)"
        vsrc["p"] += vin
        vsrc["n"] += gnd
        r1 = R(value=10e3)
        r1[1] += vin
        r1[2] += node
        c1 = C(value=capacitance)
        c1[1] += node
        c1[2] += gnd

    fast = measure.crossing(
        simulate(rc_bench, Transient(1e-6, 0.05), capacitance=100e-9),
        "vcap",
        level=5 * 0.632,
    )
    slow = measure.crossing(
        simulate(rc_bench, Transient(1e-6, 0.05), capacitance=c_f),
        "vcap",
        level=5 * 0.632,
    )
    if c_f > 100e-9:
        assert slow >= fast


def test_regression_divider_op():
    vcc = 5.0
    result = simulate(
        divider_bench,
        DcSweep("V1", 0, vcc, 0.1),
        vcc=vcc,
    )
    mid = float(result["out"].iloc[len(result.data) // 2])
    metrics = {"mid_out_v": mid}
    if os.environ.get("SPICELAB_UPDATE_BASELINES"):
        testing.update_baseline(metrics, BASE / "voltage_divider.json")
    else:
        testing.assert_matches_baseline(metrics, BASE / "voltage_divider.json", rel_tol=0.05)
