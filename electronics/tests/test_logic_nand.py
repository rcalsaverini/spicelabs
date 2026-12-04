"""RTL NAND transient sanity checks."""

from __future__ import annotations

import pytest
from circuits.logic_nand import rtl_nand
from skidl.pyspice import Net, V

from spicelab import Transient, simulate


def nand_bench(*, period_s=1e-3, phase_fraction=0.0, vcc=5.0):
    gnd = Net.fetch("0", fixed_name=True)
    vcc_net = Net("VCC")
    in_a = Net("INA")
    in_b = Net("INB")
    out = Net("OUT")
    supply = V()
    supply.ref = "VCCS"
    supply.value = vcc
    supply["p"] += vcc_net
    supply["n"] += gnd
    half = period_s / 2
    phase_s = phase_fraction * period_s
    va = V()
    va.ref = "VA"
    va.value = f"PULSE(0 {vcc} 0 1u 1u {half} {period_s})"
    va["p"] += in_a
    va["n"] += gnd
    vb = V()
    vb.ref = "VB"
    vb.value = f"PULSE(0 {vcc} {phase_s} 1u 1u {half} {period_s})"
    vb["p"] += in_b
    vb["n"] += gnd
    rtl_nand(in_a, in_b, out, vcc_net, gnd)


nand_bench.spicelab_models = ["bc547.lib", "1n4148.lib"]


@pytest.mark.integration
def test_nand_pulls_low_when_both_inputs_high():
    period_s = 1e-3
    result = simulate(
        nand_bench,
        Transient(step_s=period_s / 200, stop_s=2 * period_s),
        period_s=period_s,
        phase_fraction=0.0,
    )
    frame = result.data
    both_high = (frame["ina"] > 4.0) & (frame["inb"] > 4.0)
    assert both_high.any()
    assert frame.loc[both_high, "out"].max() < 1.0


@pytest.mark.integration
def test_nand_stays_high_when_complementary_inputs():
    period_s = 1e-3
    result = simulate(
        nand_bench,
        Transient(step_s=period_s / 200, stop_s=3 * period_s),
        period_s=period_s,
        phase_fraction=0.5,
    )
    frame = result.data
    both_high = (frame["ina"] > 4.0) & (frame["inb"] > 4.0)
    assert both_high.sum() < 0.06 * len(frame)
    steady = ~both_high
    assert frame.loc[steady, "out"].median() > 3.5
