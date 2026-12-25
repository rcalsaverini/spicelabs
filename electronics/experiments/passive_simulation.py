"""Run a divider operating point and an RC filter sweep with ngspice."""

import os

from circuits.rc_lowpass import rc_lowpass
from circuits.voltage_divider import voltage_divider
from spicelab_simulation import (
    AcSpacing,
    AcSweep,
    AcVoltage,
    Bench,
    DcVoltage,
    OperatingPoint,
    SourceCurrent,
    VoltageProbe,
    simulate,
)

from circuit import CeramicCapacitorSpec, ResistorSpec
from dimensional import Hz, V, kHz, kOhm, uF


def main() -> None:
    executable = os.environ.get("SPICELAB_NGSPICE", "ngspice")
    divider = voltage_divider(ResistorSpec(10 * kOhm)).instantiate("VD")
    ports = divider.ports
    result = simulate(
        divider,
        bench=Bench(ports.gnd, (DcVoltage("supply", ports.vin, ports.gnd, 5 * V),)),
        analysis=OperatingPoint(),
        probes=(VoltageProbe("out", ports.out), SourceCurrent("input", "supply")),
        executable=executable,
    )
    print(f"Divider output {result.voltage('out')}, source current {result.current('input')}")

    lowpass = rc_lowpass(ResistorSpec(kOhm), CeramicCapacitorSpec(uF)).instantiate("RC")
    vin, out, gnd = lowpass.ports
    sweep = simulate(
        lowpass,
        bench=Bench(gnd, (AcVoltage("input", vin, gnd, 0 * V, V, 0),)),
        analysis=AcSweep(10 * Hz, 10 * kHz, 10, AcSpacing.DECADE),
        probes=(VoltageProbe("out", out),),
        executable=executable,
    )
    for frequency, voltage in zip(sweep.frequencies, sweep.voltage("out"), strict=True):
        print(f"{frequency}: {voltage.real:+.6g}{voltage.imag:+.6g}j V")


if __name__ == "__main__":
    main()
