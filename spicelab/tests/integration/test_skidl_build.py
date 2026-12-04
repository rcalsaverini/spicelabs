"""Shared circuit construction and identity contract."""

import builtins

import pytest
from skidl.pyspice import SPICE, Circuit, Net, R
from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.adapters.skidl_build import build_circuit
from spicelab.adapters.skidl_circuit import SkidlNetlistReader

from spicelab import circuit_block


def _bench(*, order=("left", "right")):
    ground = Net.fetch("0", fixed_name=True)
    for name in order:
        with circuit_block(name), circuit_block("stage") as block:
            private = block.net("internal")
            resistor = R(value=1000)
            resistor.ref = block.ref("R1")
            resistor[1] += private
            resistor[2] += ground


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

    reader = SkidlNetlistReader(PartsCatalog(tmp_path))
    physical = reader.read(_bench, models_dir=tmp_path, bench_params={})
    assert {part.ref: tuple(part.pins.values()) for part in physical.components} == {
        "R1__left__stage": ("left__stage__internal", "GND"),
        "R1__right__stage": ("right__stage__internal", "GND"),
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
