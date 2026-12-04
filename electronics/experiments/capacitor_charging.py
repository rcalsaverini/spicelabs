"""RC charging transient — writes plot/CSV under electronics/out/capacitor_charging/."""

from __future__ import annotations

from skidl.pyspice import C, Net, R, V

from spicelab import Transient, plots, save_csv, save_figure, simulate

RUN = "capacitor_charging"


def bench(*, r_ohm=10e3, c_f=100e-9):
    gnd = Net.fetch("0", fixed_name=True)
    vin = Net("VIN")
    vout = Net("VOUT")
    vsrc = V()
    vsrc.ref = "V1"
    vsrc.value = "PULSE(0 5 0 1u 1u 20m 40m)"
    vsrc["p"] += vin
    vsrc["n"] += gnd
    r1 = R(value=r_ohm)
    r1.ref = "R1"
    r1[1] += vin
    r1[2] += vout
    c1 = C(value=c_f)
    c1.ref = "C1"
    c1[1] += vout
    c1[2] += gnd


def main() -> None:
    result = simulate(bench, Transient(step_s=2e-6, stop_s=0.02), r_ohm=10e3, c_f=100e-9)
    fig = plots.time_plot(result.data, ["vout"], title="Capacitor charging")
    save_csv(RUN, result.data, "waveform.csv")
    save_figure(RUN, fig, "charging.png")


if __name__ == "__main__":
    main()
