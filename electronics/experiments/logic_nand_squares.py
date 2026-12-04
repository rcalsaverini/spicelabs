"""RTL NAND driven by square waves with adjustable phase — see NAND truth table in time."""

from __future__ import annotations

from circuits.logic_nand import rtl_nand
from skidl.pyspice import Net, V

from spicelab import Transient, plots, save_csv, save_figure, simulate

RUN = "logic_nand_squares"

PHASE_SCENARIOS = (
    (0.0, "in_phase"),
    (90.0, "quadrature"),
    (180.0, "complementary"),
)


def bench(*, vcc=5.0, period_s=1e-3, phase_fraction=0.25, r_pullup=4.7e3, r_base=10e3):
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
    pulse_a = V()
    pulse_a.ref = "VA"
    pulse_a.value = f"PULSE(0 {vcc} 0 1u 1u {half} {period_s})"
    pulse_a["p"] += in_a
    pulse_a["n"] += gnd
    pulse_b = V()
    pulse_b.ref = "VB"
    pulse_b.value = f"PULSE(0 {vcc} {phase_s} 1u 1u {half} {period_s})"
    pulse_b["p"] += in_b
    pulse_b["n"] += gnd

    rtl_nand(
        in_a,
        in_b,
        out,
        vcc_net,
        gnd,
        r_pullup=r_pullup,
        r_base=r_base,
    )


bench.spicelab_models = ["bc547.lib", "1n4148.lib"]


def main() -> None:
    period_s = 1e-3
    stop_s = 4 * period_s
    step_s = period_s / 400

    for phase_deg, tag in PHASE_SCENARIOS:
        phase_fraction = phase_deg / 360.0
        result = simulate(
            bench,
            Transient(step_s=step_s, stop_s=stop_s),
            period_s=period_s,
            phase_fraction=phase_fraction,
        )
        fig = plots.time_plot(
            result.data,
            ["ina", "inb", "out"],
            title=f"RTL NAND — inputs {phase_deg:.0f}° apart",
        )
        save_csv(RUN, result.data, f"{tag}.csv")
        save_figure(RUN, fig, f"{tag}.png")


if __name__ == "__main__":
    main()
