import subprocess

import pytest
from circuits.voltage_divider import voltage_divider
from spicelab_simulation import (
    Bench,
    DcVoltage,
    OperatingPoint,
    SimulationError,
    SimulatorUnavailable,
    VoltageProbe,
    simulate,
)
from spicelab_simulation.adapters import ngspice

from circuit import ResistorSpec
from dimensional import V, kOhm


def test_missing_executable_reports_deck(tmp_path):
    circuit = voltage_divider(ResistorSpec(kOhm)).instantiate("VD")
    p = circuit.ports
    artifacts = tmp_path / "failed"
    with pytest.raises(SimulatorUnavailable) as error:
        simulate(
            circuit,
            bench=Bench(p.gnd),
            analysis=OperatingPoint(),
            probes=(VoltageProbe("out", p.out),),
            executable=tmp_path / "missing",
            artifacts_dir=artifacts,
        )
    assert (artifacts / "circuit.cir").read_text() == error.value.evidence.netlist
    assert error.value.evidence.backend_version is None


def test_timeout_retains_diagnostics_and_command_arguments(tmp_path, monkeypatch):
    circuit = voltage_divider(ResistorSpec(kOhm)).instantiate("VD")
    p = circuit.ports
    monkeypatch.setattr(ngspice.shutil, "which", lambda _: "/usr/bin/fake-ngspice")
    calls = []

    def run(argv, **kwargs):
        calls.append(argv)
        if argv[1:] == ["--version"]:
            return subprocess.CompletedProcess(argv, 0, "ngspice-47", "")
        raise subprocess.TimeoutExpired(
            argv, kwargs["timeout"], output=b"progress", stderr=b"detail"
        )

    monkeypatch.setattr(ngspice.subprocess, "run", run)
    artifacts = tmp_path / "timed-out"
    with pytest.raises(SimulationError, match="timed out") as error:
        simulate(
            circuit,
            bench=Bench(p.gnd, (DcVoltage("supply", p.vin, p.gnd, V),)),
            analysis=OperatingPoint(),
            probes=(VoltageProbe("out", p.out),),
            timeout=0.1,
            artifacts_dir=artifacts,
        )
    assert calls[-1][1:] == ["-b", "-n", "circuit.cir"]
    assert error.value.evidence.backend_version == "ngspice-47"
    assert error.value.evidence.stdout == "progress"
    assert (artifacts / "stderr.log").read_text() == "detail"
