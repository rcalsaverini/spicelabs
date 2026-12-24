import json
from xml.etree import ElementTree

from spicelab.draw_cli import main

_DIVIDER = """\
from circuit import ResistorSpec
from circuits.voltage_divider import voltage_divider
from dimensional import kOhm

divider = voltage_divider(ResistorSpec(10 * kOhm))
"""


def test_default_destination_and_circuit_selection(tmp_path, capsys):
    source = tmp_path / "example.py"
    source.write_text(_DIVIDER + "circuit = divider.instantiate('VD')\n")
    assert main([str(source)]) == 0
    output = tmp_path / "example.svg"
    root = ElementTree.parse(output).getroot()
    assert root.findtext("{http://www.w3.org/2000/svg}title") == "VD"
    assert capsys.readouterr().out.strip() == str(output)


def test_named_factory_loads_sibling_and_exports_hierarchy(tmp_path):
    (tmp_path / "parts.py").write_text(_DIVIDER)
    source = tmp_path / "nested.py"
    source.write_text(
        """\
from circuit import BlockBuilder

def make():
    from parts import divider
    with BlockBuilder() as builder:
        child = builder.instantiate("CHILD", divider)
        builder.no_connect(child.ports.out)
        builder.no_connect(child.ports.gnd)
        return builder.build(ports=builder.expose(builder.net("vin", child.ports.vin)))
"""
    )
    output = tmp_path / "diagrams"
    assert main([str(source), "--object", "make", "--bundle", "-o", str(output)]) == 0
    manifest = json.loads((output / "manifest.json").read_text())
    assert [sheet["path"] for sheet in manifest["sheets"]] == [["make"], ["make", "CHILD"]]
    for sheet in manifest["sheets"]:
        ElementTree.parse(output / sheet["file"])


def test_ambiguous_file_leaves_output_unwritten(tmp_path, capsys):
    source = tmp_path / "ambiguous.py"
    source.write_text(_DIVIDER + "second = divider.instantiate('VD')\n")
    assert main([str(source)]) == 1
    assert "--object" in capsys.readouterr().err
    assert not source.with_suffix(".svg").exists()
    assert main([str(source), "--object", "second"]) == 0


def test_legacy_import_exposes_the_standalone_api():
    import spicelab.schematic as legacy
    import spicelab_schematic as standalone

    assert legacy.__all__ == standalone.__all__
    for name in standalone.__all__:
        assert getattr(legacy, name) is getattr(standalone, name)
