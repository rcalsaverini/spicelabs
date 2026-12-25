"""Save time, XY, and AC plots from an RC filter experiment."""

import argparse
import os
from pathlib import Path

from circuits.rc_lowpass import rc_lowpass
from spicelab_instrumentation import TimeCapture, plot_ac, plot_time, plot_xy
from spicelab_instrumentation.simulation import capture_from_ac, capture_from_transient
from spicelab_simulation import (
    AcSpacing,
    AcSweep,
    AcVoltage,
    Bench,
    StepVoltage,
    Transient,
    VoltageProbe,
    simulate,
)

from circuit import CeramicCapacitorSpec, ResistorSpec
from dimensional import Hz, V, Voltage, kHz, kOhm, ms, uF


def plot_rc(output: Path, executable: str) -> None:
    dut = rc_lowpass(ResistorSpec(kOhm), CeramicCapacitorSpec(uF)).instantiate("RC")
    vin, out, gnd = dut.ports
    probes = (VoltageProbe("Input", vin), VoltageProbe("Output", out))
    transient = Transient(stop=6 * ms, step=0.02 * ms, max_step=0.02 * ms)

    def step(low: Voltage, high: Voltage) -> TimeCapture:
        result = simulate(
            dut,
            bench=Bench(gnd, (StepVoltage("source", vin, gnd, low, high, 0.5 * ms, 1 * ms),)),
            analysis=transient,
            probes=probes,
            executable=executable,
        )
        return capture_from_transient(result)

    charging = step(0 * V, V)
    discharging = step(V, 0 * V)
    time = plot_time(charging, title="RC low-pass charging")
    xy = plot_xy(charging, x="Input", y="Output", title="RC low-pass charging and discharging")
    axis = xy.axes[0]
    axis.lines[0].set_label("Charging")
    input_wave, output_wave = discharging.channels
    axis.plot(input_wave.samples, output_wave.samples, label="Discharging")
    axis.legend()

    sweep = simulate(
        dut,
        bench=Bench(gnd, (AcVoltage("source", vin, gnd, 0 * V, V, 0),)),
        analysis=AcSweep(10 * Hz, 10 * kHz, 20, AcSpacing.DECADE),
        probes=(VoltageProbe("Output", out),),
        executable=executable,
    )
    ac = plot_ac(capture_from_ac(sweep), title="RC low-pass AC response at 1 V input")
    output.mkdir(parents=True, exist_ok=True)
    for name, figure in (("time", time), ("xy", xy), ("ac", ac)):
        destination = output / f"rc-{name}.svg"
        figure.savefig(destination)
        print(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=Path("rc-plots"))
    parser.add_argument("--ngspice", default=os.getenv("SPICELAB_NGSPICE", "ngspice"))
    args = parser.parse_args()
    plot_rc(args.output, args.ngspice)


if __name__ == "__main__":
    main()
