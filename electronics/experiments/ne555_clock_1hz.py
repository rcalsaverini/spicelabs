"""NE555 astable clock at about 1 Hz, transistor-level model.

Bench: 5 V supply, RA = 1 kohm, RB = 68 kohm, C = 10 uF, no load on
the output. Nominal frequency from the ideal-threshold formula is
1.44 / ((RA + 2*RB) * C) = 1.05 Hz, duty cycle (RA + RB) / (RA + 2*RB)
= 50.4%. The first cycle is longer than the rest because the timing
capacitor starts discharged instead of at 1/3 VCC; measurements below
skip it.

The timer is the generic transistor-level subcircuit in
``electronics/models/ne555.lib``; see that file for provenance. Its
thresholds and output levels approximate a typical bipolar part, so
expect a small deviation from the nominal formula, not datasheet
accuracy for a specific device.
"""

from __future__ import annotations

from circuits.ne555_astable import ne555_astable
from skidl.pyspice import Net, V

from spicelab import Transient, measure, plots, save_csv, save_figure, simulate

RUN = "ne555_clock_1hz"


def bench(*, vcc=5.0, r_a=1e3, r_b=68e3, c_timing=10e-6):
    gnd = Net.fetch("0", fixed_name=True)
    vcc_net = Net("VCC")
    out = Net("OUT")
    supply = V()
    supply.ref = "VCCS"
    supply.value = vcc
    supply["p"] += vcc_net
    supply["n"] += gnd
    ne555_astable(
        out,
        vcc_net,
        gnd,
        name="clock",
        r_a=r_a,
        r_b=r_b,
        c_timing=c_timing,
    )


bench.spicelab_models = ["ne555.lib"]


def main() -> None:
    vcc = 5.0
    # About four nominal periods; the first is the long startup cycle.
    result = simulate(bench, Transient(step_s=1e-3, stop_s=4.0), vcc=vcc)
    # Skip the startup cycle before measuring steady oscillation.
    window = (1.5, 4.0)
    frequency = measure.frequency(result, "out", level=vcc / 2, window=window)
    duty = measure.duty_cycle(result, "out", high=0.8 * vcc, low=0.2 * vcc, window=window)
    print(f"NE555 astable: {frequency:.3f} Hz, duty cycle {duty:.1%}")
    fig = plots.time_plot(
        result.data,
        ["out", "clock__timing"],
        title="NE555 astable clock, about 1 Hz",
    )
    save_csv(RUN, result.data, "waveform.csv")
    save_figure(RUN, fig, "clock.png")


if __name__ == "__main__":
    main()
