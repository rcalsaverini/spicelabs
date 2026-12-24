import os
import shutil
from dataclasses import dataclass
from math import exp, pi
from typing import Literal

import pytest
from circuits.voltage_divider import voltage_divider
from spicelab_simulation import (
    AcSpacing,
    AcSweep,
    AcVoltage,
    Bench,
    DcVoltage,
    OperatingPoint,
    SimulationError,
    SourceCurrent,
    StepVoltage,
    Transient,
    VoltageProbe,
    simulate,
)

from circuit import BlockBuilder, CeramicCapacitorSpec, InductorSpec, Port, PortVector, ResistorSpec
from dimensional import Hz, V, kOhm, mH, ms, uF

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def ngspice():
    executable = os.getenv("SPICELAB_NGSPICE", "ngspice")
    if shutil.which(executable) is None:
        if os.getenv("SPICELAB_REQUIRE_NGSPICE") == "1":
            pytest.fail(f"Required ngspice executable is unavailable: {executable}")
        pytest.skip("Install ngspice to run the integration tests")
    return executable


def test_divider_operating_point_and_artifacts(ngspice, tmp_path):
    dut = voltage_divider(ResistorSpec(10 * kOhm)).instantiate("VD")
    p = dut.ports
    saved = tmp_path / "artifacts"
    result = simulate(
        dut,
        bench=Bench(p.gnd, (DcVoltage("supply", p.vin, p.gnd, 5 * V),)),
        analysis=OperatingPoint(),
        probes=(
            VoltageProbe("out", p.out),
            VoltageProbe("differential", p.vin, p.out),
            VoltageProbe("reference", p.gnd),
            SourceCurrent("input", "supply"),
        ),
        executable=ngspice,
        artifacts_dir=saved,
    )
    assert result.voltage("out").value == pytest.approx(2.5, rel=1e-10)
    assert result.voltage("differential").value == pytest.approx(2.5, rel=1e-10)
    assert result.voltage("reference") == 0 * V
    assert result.current("input").value == pytest.approx(-250e-6, rel=1e-10)
    assert result.evidence.backend_version
    assert result.evidence.artifacts_dir == saved
    assert (saved / "circuit.cir").read_text() == result.evidence.netlist
    for name in ("result.raw", "stdout.log", "stderr.log"):
        assert (saved / name).is_file()
    with pytest.raises(KeyError):
        result.current("out")
    with pytest.raises(SimulationError, match="artifact directory"):
        simulate(
            dut,
            bench=Bench(p.gnd),
            analysis=OperatingPoint(),
            probes=(VoltageProbe("out", p.out),),
            executable=ngspice,
            artifacts_dir=saved,
        )


def test_loaded_hierarchical_cascade(ngspice):
    spec = ResistorSpec(10 * kOhm)
    with BlockBuilder() as builder:
        first = builder.instantiate("A", voltage_divider(spec))
        second = builder.instantiate("B", voltage_divider(spec))
        vin = builder.net("vin", first.ports.vin)
        tap = builder.net("tap", first.ports.out, second.ports.vin)
        out = builder.net("out", second.ports.out)
        gnd = builder.net("gnd", first.ports.gnd, second.ports.gnd)
        block = builder.build(ports=tuple(builder.expose(net) for net in (vin, tap, out, gnd)))
    dut = block.instantiate("cascade")
    vin, tap, out, gnd = dut.ports
    result = simulate(
        dut,
        bench=Bench(gnd, (DcVoltage("supply", vin, gnd, 5 * V),)),
        analysis=OperatingPoint(),
        probes=(VoltageProbe("tap", tap), VoltageProbe("out", out)),
        executable=ngspice,
    )
    # R2 is in parallel with R3+R4. Loading therefore puts 2 V at the first tap.
    assert result.voltage("tap").value == pytest.approx(2, rel=1e-10)
    assert result.voltage("out").value == pytest.approx(1, rel=1e-10)


def _lowpass():
    with BlockBuilder() as builder:
        r = builder.instantiate("R1", ResistorSpec(kOhm))
        c = builder.instantiate("C1", CeramicCapacitorSpec(uF))
        net_in = builder.net("in", r.ports.a)
        net_out = builder.net("out", r.ports.b, c.ports.a)
        gnd = builder.net("gnd", c.ports.b)
        block = builder.build(ports=tuple(builder.expose(net) for net in (net_in, net_out, gnd)))
    return block.instantiate("rc")


@pytest.mark.parametrize("spacing", [AcSpacing.LINEAR, AcSpacing.DECADE])
def test_rc_small_signal_preserves_complex_samples(ngspice, spacing):
    dut = _lowpass()
    vin, out, gnd = dut.ports
    result = simulate(
        dut,
        bench=Bench(gnd, (AcVoltage("supply", vin, gnd, 0 * V, V, 0),)),
        analysis=AcSweep(10 * Hz, 1200 * Hz, 10, spacing),
        probes=(VoltageProbe("out", out), SourceCurrent("input", "supply")),
        executable=ngspice,
    )
    frequencies = [frequency.value for frequency in result.frequencies]
    expected = [1 / (1 + 2j * pi * f * 0.001) for f in frequencies]
    assert result.voltage("out") == pytest.approx(expected, rel=1e-8)
    assert result.current("input") == pytest.approx([(h - 1) / 1000 for h in expected], rel=1e-8)
    expected_stop = 1200 if spacing is AcSpacing.LINEAR else 1000
    assert frequencies[-1] == pytest.approx(expected_stop)


def test_rc_step_at_actual_simulator_times(ngspice):
    dut = _lowpass()
    vin, out, gnd = dut.ports
    delay, rise, tau = 0.0005, 0.0001, 0.001
    result = simulate(
        dut,
        bench=Bench(gnd, (StepVoltage("supply", vin, gnd, 0 * V, V, 0.5 * ms, 0.1 * ms),)),
        analysis=Transient(6 * ms, 0.05 * ms, 0.01 * ms),
        probes=(VoltageProbe("out", out),),
        executable=ngspice,
    )

    def analytical(t):
        elapsed = t - delay
        if elapsed <= 0:
            return 0.0
        if elapsed <= rise:
            return (elapsed - tau * (1 - exp(-elapsed / tau))) / rise
        return 1 - tau / rise * (1 - exp(-rise / tau)) * exp(-(elapsed - rise) / tau)

    sample_times = [t.value for t in result.times]
    assert sample_times[0] == 0
    assert sample_times[-1] == pytest.approx(0.006)
    assert len({round(b - a, 12) for a, b in zip(sample_times, sample_times[1:])}) > 1
    assert result.voltage("out") == pytest.approx(list(map(analytical, sample_times)), abs=2e-4)


def test_rl_small_signal(ngspice):
    with BlockBuilder() as builder:
        inductor = builder.instantiate("L", InductorSpec(10 * mH))
        r = builder.instantiate("R", ResistorSpec(kOhm))
        net_in = builder.net("in", inductor.ports.a)
        net_out = builder.net("out", inductor.ports.b, r.ports.a)
        gnd = builder.net("gnd", r.ports.b)
        block = builder.build(ports=tuple(builder.expose(net) for net in (net_in, net_out, gnd)))
    dut = block.instantiate("rl")
    vin, out, ground = dut.ports
    result = simulate(
        dut,
        bench=Bench(ground, (AcVoltage("supply", vin, ground, 0 * V, V, 0),)),
        analysis=AcSweep(10 * Hz, 100_000 * Hz, 10, AcSpacing.DECADE),
        probes=(VoltageProbe("out", out),),
        executable=ngspice,
    )
    expected = [1000 / (1000 + 2j * pi * f.value * 0.01) for f in result.frequencies]
    assert result.voltage("out") == pytest.approx(expected, rel=1e-8)


def test_conflicting_sources_cannot_return_partial_success(ngspice):
    dut = voltage_divider(ResistorSpec(kOhm)).instantiate("divider")
    p = dut.ports
    with pytest.raises(SimulationError) as error:
        simulate(
            dut,
            bench=Bench(
                p.gnd, (DcVoltage("one", p.vin, p.gnd, V), DcVoltage("two", p.vin, p.gnd, 2 * V))
            ),
            analysis=OperatingPoint(),
            probes=(VoltageProbe("out", p.out),),
            executable=ngspice,
        )
    assert error.value.evidence.stdout or error.value.evidence.stderr


@dataclass(frozen=True)
class TapPorts:
    vin: Port
    taps: PortVector[Port, Literal[3]]
    gnd: Port


def test_three_tap_series_divider(ngspice):
    with BlockBuilder() as builder:
        chain = tuple(
            builder.instantiate(f"R{i}", ResistorSpec(value * kOhm))
            for i, value in enumerate((10, 4.7, 22, 47), 1)
        )
        vin = builder.expose(builder.net("vin", chain[0].ports.a))
        taps = tuple(
            builder.expose(builder.net(f"out{i}", a.ports.b, b.ports.a))
            for i, (a, b) in enumerate(zip(chain, chain[1:]))
        )
        gnd = builder.expose(builder.net("gnd", chain[-1].ports.b))
        divider = builder.build(ports=TapPorts(vin, PortVector(3, taps), gnd)).instantiate("taps")
    vin, taps, gnd = divider.ports.vin, divider.ports.taps, divider.ports.gnd
    result = simulate(
        divider,
        bench=Bench(gnd, (DcVoltage("supply", vin, gnd, 5 * V),)),
        analysis=OperatingPoint(),
        probes=tuple(VoltageProbe(f"tap{i}", port) for i, port in enumerate(taps.ports)),
        executable=ngspice,
    )
    assert [result.voltage(f"tap{i}").value for i in range(3)] == pytest.approx(
        [5 * remaining / 83.7 for remaining in (73.7, 69, 47)], rel=1e-10
    )
