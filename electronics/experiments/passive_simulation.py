"""Run a divider operating point and an RC filter sweep with ngspice."""

import os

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

from circuit import BlockBuilder, CeramicCapacitorSpec, ResistorSpec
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

    with BlockBuilder() as builder:
        resistor = builder.instantiate("R1", ResistorSpec(kOhm))
        capacitor = builder.instantiate("C1", CeramicCapacitorSpec(uF))
        vin = builder.expose(builder.net("vin", resistor.ports.a))
        out = builder.expose(builder.net("out", resistor.ports.b, capacitor.ports.a))
        gnd = builder.expose(builder.net("gnd", capacitor.ports.b))
        lowpass = builder.build(ports=(vin, out, gnd)).instantiate("RC")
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
