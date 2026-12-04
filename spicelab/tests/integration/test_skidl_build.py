"""Shared circuit construction and identity contract."""

import builtins

import pytest
from skidl.pyspice import SPICE, Circuit, Net, R, V
from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.adapters.skidl_build import build_circuit
from spicelab.adapters.skidl_circuit import SkidlNetlistReader

from spicelab import circuit_block, declare_dut, physical_part


def _bench(*, order=("left", "right")):
    ground = Net.fetch("0", fixed_name=True)
    for name in order:
        with circuit_block(name), circuit_block("stage") as block:
            private = block.net("internal")
            resistor = physical_part(R(value=1000), "axial-resistor")
            resistor.ref = block.ref("R1")
            resistor[1] += private
            resistor[2] += ground
    declare_dut("nested", interfaces={})


def _signature(circuit):
    return {part.ref: tuple(pin.net.name for pin in part.pins) for part in circuit.parts}


def test_nested_named_scope_survives_order_and_build_changes(tmp_path):
    before = builtins.default_circuit
    first = build_circuit(_bench, {})
    first_netlist = str(first.generate_netlist(tool=SPICE, do_backup=False))
    second = build_circuit(_bench, {"order": ("right", "left")})
    third = build_circuit(_bench, {})
    assert first is not second and first.parts[0] is not second.parts[0]
    assert first.parts[0].pins[0].net is not third.parts[0].pins[0].net
    assert (
        _signature(first)
        == _signature(second)
        == {
            "R1__left__stage": ("left__stage__internal", "0"),
            "R1__right__stage": ("right__stage__internal", "0"),
        }
    )
    assert str(third.generate_netlist(tool=SPICE, do_backup=False)) == first_netlist
    assert builtins.default_circuit is before

    (tmp_path / "parts.toml").write_text(
        '[axial-resistor]\ncategory = "axial_resistor"\nterminals = ["1", "2"]\n',
        encoding="utf-8",
    )
    reader = SkidlNetlistReader(PartsCatalog(tmp_path))
    physical = reader.read(_bench, models_dir=tmp_path, bench_params={})
    assert {part.ref: tuple(part.terminals.values()) for part in physical.components} == {
        "R1__left__stage": ("left__stage__internal", "0"),
        "R1__right__stage": ("right__stage__internal", "0"),
    }
    assert builtins.default_circuit is before


def test_duplicate_sibling_identity_fails_without_poisoning_the_next_build():
    before = builtins.default_circuit
    with pytest.raises(ValueError, match="Duplicate block name"):
        build_circuit(_bench, {"order": ("left", "LEFT")})
    assert builtins.default_circuit is before
    assert set(_signature(build_circuit(_bench, {"order": ("left",)}))) == {"R1__left__stage"}


def test_unnamed_siblings_receive_deterministic_distinct_paths():
    def bench():
        for _ in range(2):
            with circuit_block(default="stage") as block:
                resistor = R(value=1000)
                resistor.ref = block.ref("R1")

    first = build_circuit(bench, {})
    second = build_circuit(bench, {})
    assert [part.ref for part in first.parts] == ["R1__stage1", "R1__stage2"]
    assert [part.ref for part in second.parts] == [part.ref for part in first.parts]


def test_build_restores_caller_name_counters_even_after_failure():
    with Circuit(no_files=True) as caller:
        first = R(value=1000)
        first_net = Net()
        build_circuit(_bench, {})
        with pytest.raises(ValueError, match="Duplicate block name"):
            build_circuit(_bench, {"order": ("left", "LEFT")})
        second = R(value=2000)
        second_net = Net()

    assert caller.parts == [first, second]
    assert (first.ref, second.ref) == ("R1", "R2")
    assert first_net.name != second_net.name


def _driven_nets(first_name, second_name, *, join=False):
    ground = Net.fetch("0", fixed_name=True)
    first, second = Net(first_name), Net(second_name)
    source = V(value=1)
    source["p"] += first
    source["n"] += ground
    load = R(value=1000)
    load[1] += second
    load[2] += ground
    if join:
        first += second
    else:
        second_source = V(value=2)
        second_source["p"] += second
        second_source["n"] += ground


@pytest.mark.parametrize("names", [("left-ref", "left_ref"), ("Signal", "signal")])
def test_distinct_nets_cannot_share_a_spice_node(names):
    with pytest.raises(ValueError, match="SPICE node") as error:
        build_circuit(lambda: _driven_nets(*names), {})
    assert all(repr(name) in str(error.value) for name in names)


def test_intentionally_connected_segments_may_share_a_spice_node():
    circuit = build_circuit(lambda: _driven_nets("left-ref", "left_ref", join=True), {})
    assert circuit.parts[0]["p"].net.is_attached(circuit.parts[1][1].net)


@pytest.mark.parametrize(
    ("kind", "first", "second"),
    [
        ("ref", "R1", "R1"),
        ("ref", "R1", "r1"),
        ("net", "internal", "internal"),
        ("net", "internal", "Internal"),
    ],
)
def test_duplicate_local_roles_are_rejected(kind, first, second):
    def bench():
        with circuit_block("stage") as block:
            if kind == "ref":
                R(value=1000).ref = block.ref(first)
                R(value=2000).ref = block.ref(second)
            else:
                block.net(first)
                block.net(second)

    with pytest.raises(ValueError, match=f"Duplicate local {kind}"):
        build_circuit(bench, {})
