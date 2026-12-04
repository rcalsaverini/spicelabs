"""Physical connectivity contracts using SKiDL and real ngspice benches."""

import builtins
from runpy import run_path

import pytest
from skidl.pyspice import B, D, Net, Q, R, V
from spicelab.bootstrap import find_electronics_dir

from spicelab import (
    DcSweep,
    InterfaceKind,
    OperatingPoint,
    SimulationRole,
    breadboard,
    circuit_block,
    declare_dut,
    monte_carlo,
    physical_netlist,
    physical_part,
    simulate,
    simulation_part,
    tolerance,
)


def _divider_dut():
    supply, output = Net("SUPPLY"), Net("OUT")
    ground = Net.fetch("0", fixed_name=True)
    with circuit_block("divider") as block:
        for role, start, end in (("R_TOP", supply, output), ("R_LOAD", output, ground)):
            resistor = physical_part(R(value=1000), "axial-resistor")
            resistor.ref = block.ref(role)
            resistor[1] += start
            resistor[2] += end
    declare_dut(
        "loaded_divider",
        interfaces={
            "supply": (supply, InterfaceKind.POWER),
            "return": (ground, InterfaceKind.GROUND),
            "output": (output, InterfaceKind.OUTPUT),
        },
    )
    return supply, output, ground


def _unloaded_bench():
    supply, _, ground = _divider_dut()
    source = simulation_part(V(value=4), SimulationRole.IDEAL_SOURCE)
    source["p"] += supply
    source["n"] += ground


def _loaded_bench():
    supply, output, ground = _divider_dut()
    fixture_output = Net("fixture_point", fixed_name=True)
    fixture_output += output

    source = simulation_part(V(value=6), SimulationRole.STIMULUS)
    source["p"] += supply
    source["n"] += ground
    load = simulation_part(R(value=1000), SimulationRole.EXTERNAL_LOAD)
    load["p"] += fixture_output
    load["n"] += ground
    # Behavioral voltmeter buffers the DUT output onto a fixture-only node.
    instrument = simulation_part(B(), SimulationRole.INSTRUMENT)
    instrument.voltage_expression = "V(fixture_point)"
    instrument["p"] += Net("METER")
    instrument["n"] += ground


@pytest.mark.integration
def test_dut_connectivity_is_independent_of_bench_fixtures():
    bare = physical_netlist(_divider_dut)
    assert physical_netlist(_unloaded_bench) == physical_netlist(_loaded_bench) == bare
    assert {part.ref: part.terminals for part in bare.components} == {
        "R_TOP__divider": {"1": "supply", "2": "out"},
        "R_LOAD__divider": {"1": "out", "2": "0"},
    }
    assert {port.name: (port.kind, port.net) for port in bare.interfaces} == {
        "supply": (InterfaceKind.POWER, "supply"),
        "return": (InterfaceKind.GROUND, "0"),
        "output": (InterfaceKind.OUTPUT, "out"),
    }
    assert simulate(_unloaded_bench, OperatingPoint())["out"].iloc[0] == pytest.approx(2)
    loaded = simulate(_loaded_bench, OperatingPoint())
    assert loaded["fixture_point"].iloc[0] == pytest.approx(2)  # 6 V × 500 Ω / 1500 Ω
    assert loaded["meter"].iloc[0] == pytest.approx(2)


def test_disconnected_and_no_connect_terminals_are_explicit():
    def dut():
        diode = physical_part(D(), "vishay-1n4148-tap", terminal_pins={"A": "1", "K": "2"})
        diode[1] += Net("Anode")
        diode[2] += builtins.NC
        spare = physical_part(R(value=1000), "axial-resistor")
        spare[1] += Net("Unpopulated")
        declare_dut("terminals", interfaces={})

    parts = {part.catalog_key: part.terminals for part in physical_netlist(dut).components}
    assert parts == {
        "vishay-1n4148-tap": {"A": "anode", "K": None},
        "axial-resistor": {"1": "unpopulated", "2": None},
    }


@pytest.mark.integration
def test_behavioral_comparator_still_simulates_but_cannot_be_planned():
    experiment = find_electronics_dir() / "experiments" / "comparator_response.py"
    bench = run_path(str(experiment))["bench"]
    result = simulate(bench, DcSweep("V1", 0, 5, 1))
    assert result["out"].iloc[[0, -1]].tolist() == pytest.approx([0.05, 5])
    with pytest.raises(ValueError, match="behavioral model has no physical implementation"):
        breadboard(bench, "half")


@pytest.mark.parametrize("virtual", [B, V])
def test_ideal_or_behavioral_primitive_cannot_be_declared_physical(virtual):
    def dut():
        physical_part(virtual(), "axial-resistor")
        declare_dut("invalid", interfaces={})

    with pytest.raises(ValueError, match="primitive .* is simulation-only"):
        breadboard(dut, "half")


def test_unclassified_parts_require_author_intent():
    with pytest.raises(ValueError, match="declare a physical or simulation-only role"):
        physical_netlist(lambda: V(value=1))


@pytest.mark.parametrize("names", [("left-ref", "left_ref"), ("Input", "input")])
def test_normalization_collisions_are_rejected_in_physical_extraction(names):
    def dut():
        resistor = physical_part(R(value=1000), "axial-resistor")
        resistor[1] += Net(names[0])
        resistor[2] += Net(names[1])
        declare_dut("collision", interfaces={})

    with pytest.raises(ValueError, match="both map to SPICE node"):
        physical_netlist(dut)


def test_intentionally_joined_segments_share_one_physical_net():
    def dut():
        before, after = Net("left-ref"), Net("left_ref")
        resistor = physical_part(R(value=1000), "axial-resistor")
        resistor[1] += before
        resistor[2] += after
        before += after
        declare_dut("shared", interfaces={"left": (before, InterfaceKind.BIDIRECTIONAL)})

    result = physical_netlist(dut)
    assert result.components[0].terminals == {"1": "left_ref", "2": "left_ref"}
    assert result.interfaces[0].net == "left_ref"


def test_distinct_ground_labels_are_not_conflated():
    def dut():
        resistor = physical_part(R(value=1000), "axial-resistor")
        resistor[1] += Net.fetch("0", fixed_name=True)
        resistor[2] += Net("GND")
        declare_dut("independent_grounds", interfaces={})

    assert physical_netlist(dut).components[0].terminals == {"1": "0", "2": "gnd"}


def test_ambiguous_logical_terminal_mapping_is_rejected():
    def dut():
        physical_part(R(value=1000), "axial-resistor", terminal_pins={"1": "1", "2": "1"})
        declare_dut("ambiguous", interfaces={})

    with pytest.raises(ValueError, match="ambiguous or missing SKiDL pin"):
        physical_netlist(dut)


def test_catalog_key_must_exist_and_match_the_physical_part():
    def dut(key):
        physical_part(R(value=1000), key)
        declare_dut("catalog_validation", interfaces={})

    with pytest.raises(ValueError, match="unknown catalog key"):
        physical_netlist(dut, key="unlisted")
    with pytest.raises(ValueError, match="catalog category .* conflicts"):
        physical_netlist(dut, key="nonpolar-capacitor")


def test_dut_must_be_declared_before_adding_fixtures():
    def misplaced_fixture():
        simulation_part(V(value=4), SimulationRole.IDEAL_SOURCE)
        _divider_dut()

    with pytest.raises(ValueError, match="before adding bench fixtures"):
        physical_netlist(misplaced_fixture)


def test_late_physical_parts_cannot_be_omitted_silently():
    def late_part():
        _divider_dut()
        physical_part(R(value=1000), "axial-resistor")

    with pytest.raises(ValueError, match="include physical parts before declaring the DUT"):
        physical_netlist(late_part)


@pytest.mark.parametrize(
    ("attribute", "changed"),
    [
        ("ref", "Q_RENAMED"),
        ("value", "changed nominal value"),
        ("model", "BC557"),
    ],
)
def test_physical_part_identity_and_attributes_are_stable_after_declaration(attribute, changed):
    def bench():
        with circuit_block("stage") as block:
            transistor = physical_part(Q(model="BC547"), "BC547")
            transistor.ref = block.ref("Q1")
        declare_dut("transistor_stage", interfaces={})
        setattr(transistor, attribute, changed)

    with pytest.raises(ValueError, match=rf"Q1__stage: physical component {attribute} changed"):
        physical_netlist(bench)


@pytest.mark.integration
def test_device_variation_targets_stable_dut_ref_without_changing_physical_nominal():
    nominal = physical_netlist(_unloaded_bench)
    top = next(part for part in nominal.components if part.terminals == {"1": "supply", "2": "out"})
    assert top.ref == "R_TOP__divider"
    assert float(top.value) == 1000.0

    target = tolerance.DeviceParameter(top.ref, "resistance")
    variation = tolerance.Uncertainty(
        variables={"top": tolerance.Fixed(3000, "Analytical integration test")},
        devices={target: "top"},
    )
    trial = monte_carlo(
        _unloaded_bench,
        OperatingPoint(),
        lambda result: result["out"].iloc[0],
        trials=1,
        seed=3,
        uncertainty=variation,
    ).iloc[0]

    assert trial["status"] == "ok", trial["error"]
    assert trial["device_samples"] == {"r_top__divider.resistance": 3000}
    assert trial["measurement"] == pytest.approx(1.0)  # 4 V × 1000 Ω / 4000 Ω
    assert simulate(_unloaded_bench, OperatingPoint())["out"].iloc[0] == pytest.approx(2)
    assert physical_netlist(_unloaded_bench) == nominal
