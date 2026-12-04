"""RC charging transient — writes plot/CSV under electronics/out/capacitor_charging/."""

from __future__ import annotations

from skidl.pyspice import C, Net, R, V

from spicelab import (
    InterfaceKind,
    SimulationRole,
    Transient,
    breadboard,
    declare_dut,
    physical_part,
    plots,
    save_csv,
    save_figure,
    save_text,
    simulate,
    simulation_part,
)

RUN = "capacitor_charging"


def rc_dut(*, r_ohm=10e3, c_f=100e-9):
    gnd = Net.fetch("0", fixed_name=True)
    vin = Net("VIN")
    vout = Net("VOUT")
    r1 = physical_part(R(value=r_ohm), "axial-resistor")
    r1.ref = "R1"
    r1[1] += vin
    r1[2] += vout
    c1 = physical_part(C(value=c_f), "nonpolar-capacitor")
    c1.ref = "C1"
    c1[1] += vout
    c1[2] += gnd
    declare_dut(
        RUN,
        interfaces={
            "input": (vin, InterfaceKind.INPUT),
            "output": (vout, InterfaceKind.OUTPUT),
            "return": (gnd, InterfaceKind.GROUND),
        },
    )
    return vin, gnd


def bench(*, r_ohm=10e3, c_f=100e-9):
    vin, gnd = rc_dut(r_ohm=r_ohm, c_f=c_f)
    vsrc = simulation_part(V(value="PULSE(0 5 0 1u 1u 20m 40m)"), SimulationRole.STIMULUS)
    vsrc.ref = "V1"
    vsrc["p"] += vin
    vsrc["n"] += gnd


def main() -> None:
    result = simulate(bench, Transient(step_s=2e-6, stop_s=0.02), r_ohm=10e3, c_f=100e-9)
    fig = plots.time_plot(result.data, ["vout"], title="Capacitor charging")
    save_csv(RUN, result.data, "waveform.csv")
    save_figure(RUN, fig, "charging.png")
    plan = breadboard(rc_dut, "half")
    save_text(RUN, plan.ascii_map, "breadboard.txt")
    if plan.svg:
        save_text(RUN, plan.svg, "breadboard.svg")


if __name__ == "__main__":
    main()
