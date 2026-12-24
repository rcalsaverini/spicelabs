import json
from xml.etree import ElementTree

import pytest
from circuits.voltage_divider import voltage_divider
from spicelab.adapters.schematic import bundle
from spicelab.schematic import HierarchyMode, InvalidLayoutConstraintError, LayoutFailure, draw

from circuit import BlockBuilder, Port, ResistorSpec
from dimensional import kOhm


@pytest.fixture
def cascade():
    divider = voltage_divider(ResistorSpec(10 * kOhm))
    with BlockBuilder() as builder:
        a = builder.instantiate("/<A&>", divider)
        b = builder.instantiate("B", divider)
        vin = builder.net("in", a.ports.vin)
        builder.net("mid", a.ports.out, b.ports.vin)
        out = builder.net("out", b.ports.out)
        gnd = builder.net("gnd", a.ports.gnd)
        builder.no_connect(b.ports.gnd)
        block = builder.build(ports=(builder.expose(vin), builder.expose(out), builder.expose(gnd)))
    return block.instantiate("X")


def test_root_and_hierarchical_modes_keep_occurrences_and_opens(cascade, tmp_path):
    root_only = draw(cascade)
    assert len(root_only.documents) == 1
    assert len(root_only.document.geometry.opens) == 1
    result = draw(cascade, hierarchy=HierarchyMode.SHEETS)
    assert [document.geometry.path for document in result.documents] == [
        ("X",),
        ("X", "/<A&>"),
        ("X", "B"),
    ]
    assert result.render(sheet=("X",)) == root_only.svg
    root, a, b = result.documents
    assert len(a.geometry.symbols) == len(b.geometry.symbols) == 2
    assert root.geometry.opens and not b.geometry.opens
    assert any(
        link.child.occurrence == ("X", "B") and link.child.interface == ("gnd",)
        for link in result.links
    )
    with pytest.raises(InvalidLayoutConstraintError, match="Select a sheet"):
        result.save(tmp_path / "no.svg")
    result.save(tmp_path / "child.svg", sheet=("X", "/<A&>"))
    assert "&lt;A&amp;&gt;" in (tmp_path / "child.svg").read_text()


def test_bundle_filenames_links_determinism_and_write_failure(cascade, tmp_path, monkeypatch):
    result = draw(cascade, hierarchy=HierarchyMode.SHEETS)
    first, second = tmp_path / "first", tmp_path / "second"
    result.save_bundle(first)
    result.save_bundle(second)
    manifest = json.loads((first / "manifest.json").read_text())
    assert manifest["root"] == ["X"]
    assert [sheet["file"] for sheet in manifest["sheets"]] == [
        "sheet-0000.svg",
        "sheet-0001.svg",
        "sheet-0002.svg",
    ]
    assert len(manifest["links"]) == 6
    for path in first.iterdir():
        assert path.read_bytes() == (second / path.name).read_bytes()
        if path.suffix == ".svg":
            ElementTree.parse(path)
    with pytest.raises(FileExistsError):
        result.save_bundle(first)

    def fail(*args):
        raise OSError("failed write")

    monkeypatch.setattr(bundle, "save_svg", fail)
    with pytest.raises(OSError, match="failed write"):
        result.save_bundle(tmp_path / "failed")
    assert not (tmp_path / "failed").exists()
    assert not tuple(tmp_path.glob(".schematic-*"))


def test_deep_hierarchy_and_explicit_sheet_budget():
    with BlockBuilder() as builder:
        resistor = builder.instantiate("R", ResistorSpec(10 * kOhm))
        builder.no_connect(resistor.ports.a)
        block = builder.build(ports=builder.expose(builder.net("n", resistor.ports.b)))
    for _ in range(105):
        with BlockBuilder() as builder:
            child = builder.instantiate("child", block)
            port: Port = child.ports
            block = builder.build(ports=builder.expose(builder.net("n", port)))
    instance = block.instantiate("X")
    with pytest.raises(LayoutFailure, match="sheet budget") as error:
        draw(instance, hierarchy=HierarchyMode.SHEETS, max_sheets=100)
    assert error.value.stage == "hierarchy"
    result = draw(instance, hierarchy=HierarchyMode.SHEETS)
    assert len(result.documents) == 106
    assert len(result.links) == 105


def test_alias_links_keep_both_public_paths():
    with BlockBuilder() as builder:
        resistor = builder.instantiate("R", ResistorSpec(10 * kOhm))
        builder.no_connect(resistor.ports.a)
        local = builder.net("n", resistor.ports.b)
        child = builder.build(ports=(builder.expose(local), builder.expose(local)))
    with BlockBuilder() as builder:
        nested = builder.instantiate("CHILD", child)
        first = builder.net("one", nested.ports[0])
        second = builder.net("two", nested.ports[1])
        parent = builder.build(ports=(builder.expose(first), builder.expose(second)))
    result = draw(parent.instantiate("P"), hierarchy=HierarchyMode.SHEETS)
    assert [(link.parent.interface, link.child.interface) for link in result.links] == [
        ((0,), (0,)),
        ((1,), (1,)),
    ]
    assert not result.documents[0].geometry.junctions
    assert len(result.documents[1].geometry.junctions) == 1
