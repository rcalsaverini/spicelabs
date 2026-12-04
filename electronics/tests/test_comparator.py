"""Comparator unit, Monte Carlo, and related tests."""

from __future__ import annotations

import pytest
from circuits.comparator import comparator
from circuits.voltage_divider import voltage_divider
from skidl.pyspice import Net, V

from spicelab import DcSweep, measure, monte_carlo, simulate, tolerance


def comparator_bench(*, v_ref=3.0, vcc=5.0, r_top=10e3, r_bottom=10e3):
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
    comparator(vin, vref, out, vcc_net, gnd, r_load=4.7e3)


def test_switches_at_reference():
    vcc = 5.0
    v_ref = vcc / 2  # equal divider sets the reference
    result = simulate(
        comparator_bench,
        DcSweep("V1", 0, vcc, 0.02),
        v_ref=v_ref,
        vcc=vcc,
    )
    level = measure.crossing(result, "out", level=2.5)
    assert level == pytest.approx(v_ref, abs=0.15)


@pytest.mark.slow
def test_monte_carlo_threshold_window():
    vcc = 5.0

    def measure_threshold(result):
        return measure.crossing(result, "out", level=2.5)

    frame = monte_carlo(
        comparator_bench,
        DcSweep("V1", 0, vcc, 0.05),
        measure_threshold,
        trials=30,
        seed=7,
        uncertainty=tolerance.Uncertainty(
            variables={
                "top": tolerance.Uniform(9500, 10500, "Explicit uniform test assumption"),
                "bottom": tolerance.Uniform(9500, 10500, "Explicit uniform test assumption"),
            },
            bench={"r_top": "top", "r_bottom": "bottom"},
        ),
        vcc=vcc,
    )
    low, high = 2.2, 2.8
    fraction = ((frame["measurement"] >= low) & (frame["measurement"] <= high)).mean()
    assert fraction >= 0.7
    assert frame["status"].eq("ok").all()
    for row in frame.itertuples():
        top, bottom = row.samples["top"], row.samples["bottom"]
        assert row.measurement == pytest.approx(vcc * bottom / (top + bottom), abs=0.05)
