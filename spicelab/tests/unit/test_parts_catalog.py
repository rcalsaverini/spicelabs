import re
from pathlib import Path

import pytest
from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.domain.parts import CATEGORIES, CatalogError

MODELS = Path(__file__).resolve().parents[3] / "electronics" / "models"
SWITCH = 'category = "tactile_switch"\nterminals = ["A", "B"]\n'
PHYSICAL = """
manufacturer = "Example"
mpn = "SW1"
package = "through-hole"
variant = "four-lead"
source = "https://example.com/datasheet.pdf"
reference = "Figure 1"
orientation = "Top view, mark at upper left"
pin_count = 4
"""


def load(tmp_path, records):
    (tmp_path / "parts.toml").write_text(records, encoding="utf-8")
    return PartsCatalog(tmp_path)


def test_shipped_catalog_covers_all_categories_and_preserves_models():
    catalog = PartsCatalog(MODELS)
    keys = (
        "BC547",
        "BC557",
        "1N4148",
        "LM393",
        "axial-resistor",
        "nonpolar-capacitor",
        "electrolytic-capacitor",
        "led",
        "tactile-switch",
        "trimmer",
    )
    assert {catalog.lookup(key)["category"] for key in keys} == CATEGORIES
    for key in ("BC547", "BC557", "1N4148"):
        entry = catalog.lookup(key.lower())
        assert "physical" not in entry
        model = entry["spice"]
        assert model["provenance"] == "generic"
        assert model["source"]
        lib = (MODELS / model["file"]).read_text()
        assert re.search(rf"^\.model {model['name']} {model['type']}\b", lib, re.M)
    assert "spice" not in catalog.lookup("LM393")


def test_sourced_pin_mapping_is_variant_specific():
    catalog = PartsCatalog(MODELS)
    assert "physical" not in catalog.lookup("LM393")
    part = catalog.lookup("TI-LM393P")
    assert "spice" not in part
    physical = part["physical"]
    assert physical["mpn"] == "LM393P"
    assert physical["variant"] == "P"
    assert [physical["pins"][pin] for pin in physical["pin_order"]] == part["terminals"]
    assert physical["pins"]["5"] == "IN2+"
    physical["pins"]["5"] = "wrong"
    assert catalog.lookup("ti-lm393p")["physical"]["pins"]["5"] == "IN2+"
    bjt = catalog.lookup("onsemi-bc557bta")["physical"]
    assert bjt["variant"] == "135AR leadformed"
    assert bjt["pins"] == {"1": "C", "2": "B", "3": "E"}


def test_valid_multiple_physical_pins_per_terminal(tmp_path):
    catalog = load(
        tmp_path,
        "[part.switch]\n"
        + SWITCH
        + """
        [part.switch.physical]
        """
        + PHYSICAL
        + """
        pins = { "1" = "A", "2" = "A", "3" = "B", "4" = "B" }
        pin_order = ["1", "2", "3", "4"]
        """,
    )
    assert catalog.lookup("switch")["physical"]["pins"]["2"] == "A"


def test_incomplete_metadata_stays_unknown(tmp_path):
    assert PartsCatalog(tmp_path).lookup("switch") is None
    catalog = load(
        tmp_path,
        "[switch]\n" + SWITCH + '[switch.physical]\npackage = "through-hole"\n',
    )
    assert catalog.lookup("switch")["physical"] == {"package": "through-hole"}
    assert "spice" not in catalog.lookup("switch")
    assert catalog.lookup("unknown") is None


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ('polarity = "unknown"', "invalid polarity"),
        ("tolerance_fraction = 0.1", "requires a nominal"),
        ('nominal = {value = inf, unit = "ohm"}', "finite numeric"),
        ('spice = {name = "foo"}', "spice requires"),
        ('[switch.physical]\npins = {"1" = "A"}', "requires manufacturer"),
        ("[switch.physical]\n" + PHYSICAL + 'pins = {"1" = "C"}', "declared terminals"),
        ("[switch.physical]\n" + PHYSICAL + 'pins = {"1" = "A", "1" = "B"}', "Duplicate|overwrite"),
        (
            "[switch.physical]\n" + PHYSICAL + 'pins = {"1" = "A"}\npin_order = ["2"]',
            "pin_order",
        ),
        (
            "[switch.physical]\n" + PHYSICAL + "lead_spacing_mm = {pitch = true}",
            "positive finite",
        ),
    ],
)
def test_invalid_metadata(tmp_path, fields, message):
    with pytest.raises(CatalogError, match=message) as error:
        load(tmp_path, "[switch]\n" + SWITCH + fields)
    assert str(tmp_path / "parts.toml") in str(error.value)


def test_case_insensitive_key_collision(tmp_path):
    with pytest.raises(CatalogError, match="ambiguous catalog key"):
        load(tmp_path, "[switch]\n" + SWITCH + "[SWITCH]\n" + SWITCH)


def test_two_records_cannot_claim_conflicting_maps_for_same_variant(tmp_path):
    def variant(key, terminal):
        return (
            f"[{key}]\n"
            + SWITCH
            + f"[{key}.physical]\n"
            + PHYSICAL
            + f'pins = {{"1" = "{terminal}"}}\n'
        )

    with pytest.raises(CatalogError, match="physical identity also declared by first"):
        load(tmp_path, variant("first", "A") + variant("second", "B"))


def test_nominal_tolerance_and_geometry(tmp_path):
    catalog = load(
        tmp_path,
        """
        [resistor]
        category = "axial_resistor"
        terminals = ["1", "2"]
        nominal = { value = 1200, unit = "ohm" }
        tolerance_fraction = 0.05
        ratings.power = { value = 0.25, unit = "W", conditions = "At 25 °C" }
        physical.lead_spacing_mm = { formed = 7.62 }
        """,
    )
    part = catalog.lookup("resistor")
    assert part["nominal"] == {"value": 1200, "unit": "ohm"}
    assert part["tolerance_fraction"] == 0.05
    assert part["physical"]["lead_spacing_mm"]["formed"] == 7.62


@pytest.mark.parametrize(
    ("category", "terminals", "fields", "message"),
    [
        ("electrolytic_capacitor", '["X"]', 'polarity = "nonpolar"', "terminals"),
        ("electrolytic_capacitor", '["+", "-"]', 'polarity = "nonpolar"', "polarized"),
        ("nonpolar_capacitor", '["1", "2"]', 'polarity = "polarized"', "nonpolar"),
        ("bjt", '["C"]', "", "terminals"),
        ("bjt", '["C", "B", "X"]', "", "terminals"),
        ("diode", '["A", "X"]', "", "terminals"),
        ("led", '["A", "K"]', 'polarity = "nonpolar"', "polarized"),
        ("axial_resistor", '["a", "b", "c"]', "", "terminals"),
        ("tactile_switch", '["A"]', "", "terminals"),
        ("dip_device", '["OUT"]', "", "terminals"),
        ("trimmer", '["end_1", "end_2"]', "", "terminals"),
        (
            "axial_resistor",
            '["a", "b"]',
            'nominal = {value = -100, unit = "ohm"}',
            "positive",
        ),
        (
            "electrolytic_capacitor",
            '["+", "-"]',
            'nominal = {value = 0, unit = "F"}',
            "positive",
        ),
        (
            "nonpolar_capacitor",
            '["a", "b"]',
            'nominal = {value = 1e-6, unit = "V"}',
            "nominal.unit",
        ),
        (
            "trimmer",
            '["end_1", "wiper", "end_2"]',
            'nominal = {value = 1000, unit = "F"}',
            "nominal.unit",
        ),
    ],
)
def test_rejects_category_contradictions(tmp_path, category, terminals, fields, message):
    with pytest.raises(CatalogError, match=message):
        load(tmp_path, f'[device]\ncategory = "{category}"\nterminals = {terminals}\n{fields}\n')


def test_accepts_signed_transistor_rating_and_omitted_optional_facts(tmp_path):
    catalog = load(
        tmp_path,
        """
        [transistor]
        category = "bjt"
        terminals = ["E", "B", "C"]
        ratings.vce = {value = -45, unit = "V"}

        [capacitor]
        category = "electrolytic_capacitor"
        terminals = ["-", "+"]
        nominal = {value = 4.7e-6, unit = "F"}

        [switch]
        category = "tactile_switch"
        terminals = ["common", "normally_open", "normally_closed"]
        """,
    )
    assert catalog.lookup("transistor")["ratings"]["vce"]["value"] == -45
    assert "nominal" not in catalog.lookup("transistor")
    assert "polarity" not in catalog.lookup("capacitor")
    assert "physical" not in catalog.lookup("switch")


@pytest.mark.parametrize(
    ("category", "terminals", "physical", "spice", "message"),
    [
        ("bjt", '["C", "B", "E"]', 'transistor_type = "PNP"', "", "requires manufacturer"),
        ("bjt", '["C", "B", "E"]', 'transistor_type = "unknown"', "", "must be NPN or PNP"),
        ("diode", '["A", "K"]', 'transistor_type = "PNP"', "", "must be NPN or PNP"),
        (
            "bjt",
            '["C", "B", "E"]',
            PHYSICAL + 'transistor_type = "PNP"',
            'spice = {name = "BJT", file = "bjt.lib", type = "npn", '
            'provenance = "generic", source = "test fixture"}',
            "PNP.*NPN",
        ),
    ],
)
def test_rejects_invalid_or_contradictory_physical_transistor_type(
    tmp_path, category, terminals, physical, spice, message
):
    with pytest.raises(CatalogError, match=message):
        load(
            tmp_path,
            f'[device]\ncategory = "{category}"\nterminals = {terminals}\n'
            f"{spice}\n[device.physical]\n{physical}\n",
        )
