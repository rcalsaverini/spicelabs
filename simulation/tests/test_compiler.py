import re

import pytest
from circuits.voltage_divider import voltage_divider
from spicelab_simulation import (
    AcSweep,
    AcVoltage,
    Bench,
    DcVoltage,
    InvalidSimulationRequest,
    OperatingPoint,
    SourceCurrent,
    Transient,
    UnsupportedComponent,
    VoltageProbe,
    compile_netlist,
)

from circuit import BlockBuilder, DiodeSpec, ResistorSpec
from dimensional import Hz, V, kOhm, ms


def test_hierarchy_aliases_scopes_opens_and_determinism():
    with BlockBuilder() as builder:
        resistor = builder.instantiate("R1", ResistorSpec(1 * kOhm))
        shared = builder.net("same", resistor.ports.a)
        builder.no_connect(resistor.ports.b)
        branch = builder.build(ports=(builder.expose(shared), builder.expose(shared)))
    with BlockBuilder() as builder:
        left = builder.instantiate("X", branch)
        right = builder.instantiate("Y", branch)
        reference = builder.net("left", left.ports[0])
        other = builder.net("also_left", left.ports[1])
        isolated = builder.net("right", right.ports[0])
        builder.no_connect(right.ports[1])
        root = builder.build(
            ports=(builder.expose(reference), builder.expose(other), builder.expose(isolated))
        )

    def compile_once():
        dut = root.instantiate("example")
        return compile_netlist(
            dut,
            bench=Bench(dut.ports[0]),
            analysis=OperatingPoint(),
            probes=(VoltageProbe("right", dut.ports[2]),),
        )

    deck = compile_once()
    assert deck == compile_once()
    assert deck.nodes[(("example",), (0,))] == deck.nodes[(("example",), (1,))] == "0"
    assert deck.nodes[(("example", "X", "R1"), ("a",))] == "0"
    right_node = deck.nodes[(("example",), (2,))]
    assert right_node != "0"
    assert deck.nodes[(("example", "Y"), (1,))] == right_node
    assert deck.nodes[(("example", "Y", "R1"), ("a",))] == right_node
    assert len(set(deck.nodes.values())) == 4
    assert set(deck.elements) == {("example", "X", "R1"), ("example", "Y", "R1")}
    with pytest.raises(TypeError):
        deck.nodes[(("example",), (0,))] = "other"


def test_generated_identifiers_and_reference_selection():
    definition = voltage_divider(ResistorSpec(10 * kOhm))
    dut = definition.instantiate("control\nquit")
    p = dut.ports
    deck = compile_netlist(
        dut,
        bench=Bench(p.out, (DcVoltage("supply\nquit", p.vin, p.gnd, 5 * V),)),
        analysis=OperatingPoint(),
        probes=(VoltageProbe("v", p.gnd, p.vin), SourceCurrent("i", "supply\nquit")),
    )
    assert deck.nodes[(dut.path, ("out",))] == "0"
    assert deck.nodes[(dut.path, ("gnd",))] != "0"
    assert "supply" not in deck.text
    assert deck.text.count("\nquit\n") == 1
    assert re.search(r"^v1 n\d+ n\d+ dc 5$", deck.text, re.M)


@pytest.mark.parametrize(
    "fault", ["reference", "source", "probe", "short", "duplicate", "incompatible"]
)
def test_invalid_bench_fails_during_compile(fault):
    divider = voltage_divider(ResistorSpec(1 * kOhm))
    dut = divider.instantiate("divider")
    foreign = divider.instantiate("divider")
    p = dut.ports
    supply = DcVoltage("supply", p.vin, p.gnd, V)
    bench = Bench(p.gnd, (supply,))
    probes = (VoltageProbe("out", p.out),)
    match fault:
        case "reference":
            bench = Bench(foreign.ports.gnd)
        case "source":
            bench = Bench(p.gnd, (DcVoltage("supply", foreign.ports.vin, p.gnd, V),))
        case "probe":
            probes = (VoltageProbe("out", foreign.ports.out),)
        case "short":
            bench = Bench(p.gnd, (DcVoltage("supply", p.gnd, p.gnd, V),))
        case "duplicate":
            bench = Bench(p.gnd, (supply, supply))
        case "incompatible":
            bench = Bench(p.gnd, (AcVoltage("supply", p.vin, p.gnd, 0 * V, V, 0),))
    with pytest.raises(InvalidSimulationRequest):
        compile_netlist(dut, bench=bench, analysis=OperatingPoint(), probes=probes)


def test_unsupported_component_reports_occurrence():
    with BlockBuilder() as builder:
        diode = builder.instantiate("D1", DiodeSpec())
        a = builder.expose(builder.net("a", diode.ports.anode))
        b = builder.expose(builder.net("b", diode.ports.cathode))
        dut = builder.build(ports=(a, b)).instantiate("dut")
    with pytest.raises(UnsupportedComponent) as error:
        compile_netlist(
            dut,
            bench=Bench(dut.ports[1]),
            analysis=OperatingPoint(),
            probes=(VoltageProbe("a", dut.ports[0]),),
        )
    assert error.value.path == ("dut", "D1")


def test_analysis_validation():
    with pytest.raises(InvalidSimulationRequest):
        AcSweep(Hz, 0 * Hz, 10)
    with pytest.raises(InvalidSimulationRequest):
        AcSweep(ms, Hz, 10)
    with pytest.raises(InvalidSimulationRequest):
        Transient(ms, 2 * ms, ms)
