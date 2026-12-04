"""Analytical and ngspice coverage for independently instantiated circuit blocks."""

import numpy as np
import pytest
from circuits.comparator import comparator
from circuits.logic_nand import rtl_nand
from circuits.voltage_divider import voltage_divider
from skidl.pyspice import Net, V

from spicelab import DcSweep, OperatingPoint, circuit_block, simulate

pytestmark = pytest.mark.integration


def _source(name, voltage, ground):
    net = Net(name)
    source = V(value=voltage)
    source.ref = f"V{name}"
    source["p"] += net
    source["n"] += ground
    return net


def test_nested_dividers_share_only_their_explicit_terminals():
    def bench():
        ground = Net.fetch("0", fixed_name=True)
        supply = _source("SUPPLY", 6, ground)
        for name, r_top in [("left", 1e3), ("right", 3e3)]:
            with circuit_block(name):
                voltage_divider(
                    supply, Net(name), ground, name="divider", r_top=r_top, r_bottom=1e3
                )

    result = simulate(
        bench,
        OperatingPoint(),
        save_signals=("@rdiv_top__left__divider[i]", "@rdiv_top__right__divider[i]"),
    )
    assert result["left"].iloc[0] == pytest.approx(3.0)
    assert result["right"].iloc[0] == pytest.approx(1.5)
    assert result["@rdiv_top__left__divider[i]"].iloc[0] == pytest.approx(3e-3)
    assert result["@rdiv_top__right__divider[i]"].iloc[0] == pytest.approx(1.5e-3)


def test_comparators_keep_independent_thresholds_and_output_parameters():
    def bench():
        ground = Net.fetch("0", fixed_name=True)
        supply = _source("SUPPLY", 5, ground)
        vin = _source("IN", 0, ground)
        for name, threshold, high in [("left", 1.5, 3.3), ("right", 3.5, 5.0)]:
            ref = _source(f"{name}-ref", threshold, ground)
            comparator(vin, ref, Net(name), supply, ground, name=name, vout_high=high)

    result = simulate(bench, DcSweep("VIN", 0, 5, 1))
    np.testing.assert_allclose(result["left"], [0.05, 0.05, 3.3, 3.3, 3.3, 3.3])
    np.testing.assert_allclose(result["right"], [0.05, 0.05, 0.05, 0.05, 5.0, 5.0])


def test_nand_instances_keep_separate_internal_nets_across_builds():
    def bench(*, left_high, right_high):
        ground = Net.fetch("0", fixed_name=True)
        supply = _source("SUPPLY", 5, ground)
        for name, second_high in [("left", left_high), ("right", right_high)]:
            second = _source(f"{name}_in", 5 if second_high else 0, ground)
            rtl_nand(supply, second, Net(name), supply, ground, name=name)

    models = ["bc547.lib", "1n4148.lib"]
    for left_high in (True, False, True):
        result = simulate(
            bench,
            OperatingPoint(),
            model_includes=models,
            left_high=left_high,
            right_high=not left_high,
        )
        # DTL model limits: an on transistor pulls low; an off one leaves
        # the output near the rail. Internal nets must track their own inputs.
        low, high = ("left", "right") if left_high else ("right", "left")
        assert 0 <= result[low].iloc[0] < 0.5
        assert 4.5 < result[high].iloc[0] <= 5.0
        assert result[f"{low}__bus"].iloc[0] > result[f"{high}__bus"].iloc[0]
        assert result[f"{low}__base"].iloc[0] > result[f"{high}__base"].iloc[0]
