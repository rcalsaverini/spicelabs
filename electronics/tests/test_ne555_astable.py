"""NE555 astable clock electrical checks (transistor-level model).

Reference: ideal-threshold astable formulas
    f = 1.44 / ((RA + 2*RB) * C),  duty = (RA + RB) / (RA + 2*RB)
with RA = 1 kohm, RB = 68 kohm, C = 10 uF giving f = 1.05 Hz and
duty = 50.4%. The model in ``electronics/models/ne555.lib`` is generic
(not manufacturer data), so tolerances below allow for its threshold
offsets, discharge saturation and comparator delay. They check that
the circuit oscillates at the designed rate, not that a physical
NE555 meets its datasheet.
"""

from __future__ import annotations

import pytest
from circuits.ne555_astable import ne555_astable
from skidl.pyspice import Net, V

from spicelab import Transient, measure, simulate

VCC = 5.0
R_A = 1e3
R_B = 68e3
C_TIMING = 10e-6
NOMINAL_FREQUENCY_HZ = 1.44 / ((R_A + 2 * R_B) * C_TIMING)
NOMINAL_DUTY = (R_A + R_B) / (R_A + 2 * R_B)
# Skip the long first cycle (capacitor starts discharged, not at VCC/3).
STEADY_WINDOW = (1.5, 4.0)


def clock_bench(*, vcc=VCC):
    gnd = Net.fetch("0", fixed_name=True)
    vcc_net = Net("VCC")
    out = Net("OUT")
    supply = V()
    supply.ref = "VCCS"
    supply.value = vcc
    supply["p"] += vcc_net
    supply["n"] += gnd
    ne555_astable(out, vcc_net, gnd, name="clock", r_a=R_A, r_b=R_B, c_timing=C_TIMING)


clock_bench.spicelab_models = ["ne555.lib"]


@pytest.fixture(scope="module")
def clock_result():
    return simulate(clock_bench, Transient(step_s=1e-3, stop_s=4.0))


@pytest.mark.integration
def test_oscillates_near_nominal_frequency(clock_result):
    frequency = measure.frequency(clock_result, "out", level=VCC / 2, window=STEADY_WINDOW)
    assert frequency == pytest.approx(NOMINAL_FREQUENCY_HZ, rel=0.05)


@pytest.mark.integration
def test_duty_cycle_near_half(clock_result):
    duty = measure.duty_cycle(
        clock_result, "out", high=0.8 * VCC, low=0.2 * VCC, window=STEADY_WINDOW
    )
    # The ideal formula gives 50.4% (charge through RA+RB, discharge
    # through RB alone). The transistor-level model lands slightly
    # below 50%: discharge saturation and comparator offsets shorten
    # the high phase relative to the ideal thresholds.
    assert duty == pytest.approx(NOMINAL_DUTY, abs=0.03)


@pytest.mark.integration
def test_timing_capacitor_swings_between_thresholds(clock_result):
    frame = clock_result.data
    steady = frame[(frame["time"] >= STEADY_WINDOW[0]) & (frame["time"] <= STEADY_WINDOW[1])]
    timing = steady["clock__timing"]
    # Ideal thresholds are VCC/3 and 2*VCC/3; allow model offsets.
    assert timing.min() == pytest.approx(VCC / 3, abs=0.35)
    assert timing.max() == pytest.approx(2 * VCC / 3, abs=0.35)


@pytest.mark.integration
def test_output_swings_near_rails(clock_result):
    frame = clock_result.data
    steady = frame[(frame["time"] >= STEADY_WINDOW[0]) & (frame["time"] <= STEADY_WINDOW[1])]
    # Bipolar 555 output does not reach VCC; unloaded it sits roughly
    # 1 V below the rail in this model. Low side saturates near ground.
    assert steady["out"].max() > VCC - 1.6
    assert steady["out"].min() < 0.4
