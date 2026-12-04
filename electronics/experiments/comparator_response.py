"""Comparator DC response plus breadboard layout."""

from __future__ import annotations

from circuits.comparator import comparator
from circuits.voltage_divider import voltage_divider
from skidl.pyspice import Net, V

from spicelab import DcSweep, breadboard, plots, save_figure, save_text, simulate

RUN = "comparator_response"


def bench(*, v_ref=3.0, vcc=5.0):
    gnd = Net.fetch("0", fixed_name=True)
    vin = Net("VIN")
    vref = Net("VREF")
    out = Net("OUT")
    vcc_net = Net("VCC")
    vsup = V()
    vsup.ref = "VCCS"
    vsup.value = vcc
    vsup["p"] += vcc_net
    vsup["n"] += gnd
    vin_src = V()
    vin_src.ref = "V1"
    vin_src.value = 0
    vin_src["p"] += vin
    vin_src["n"] += gnd
    voltage_divider(vcc_net, vref, gnd, r_top=10e3, r_bottom=10e3)
    comparator(vin, vref, out, vcc_net, gnd, r_load=4.7e3)


def main() -> None:
    vcc = 5.0
    v_ref = vcc / 2
    result = simulate(
        bench,
        DcSweep("V1", 0, vcc, 0.02),
        v_ref=v_ref,
        vcc=vcc,
    )
    fig = plots.time_plot(result.data, ["out"], title="Comparator")
    save_figure(RUN, fig, "dc_response.png")
    plan = breadboard(bench, "half", v_ref=v_ref, vcc=vcc)
    save_text(RUN, plan.ascii_map, "breadboard.txt")
    if plan.svg:
        save_text(RUN, plan.svg, "breadboard.svg")


if __name__ == "__main__":
    main()
