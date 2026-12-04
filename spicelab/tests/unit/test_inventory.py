from pathlib import Path

import pytest
from spicelab.adapters.inventory import load_inventory
from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.domain.inventory import Inventory, InventoryError

MODELS = Path(__file__).resolve().parents[3] / "electronics" / "models"


def test_same_nominal_lots_stay_distinct(tmp_path):
    path = tmp_path / "inventory.toml"
    path.write_text(
        """
        [lot.precision]
        catalog_key = "axial-resistor"
        quantity = 3
        nominal = {value = 1000, unit = "ohm"}
        tolerance_fraction = 0.01
        package = "axial"
        ratings.power = {value = 0.25, unit = "W"}
        measured.resistance = {value = 1004, unit = "ohm"}

        [lot.general]
        catalog_key = "AXIAL-RESISTOR"
        quantity = 10
        nominal = {value = 1000, unit = "Ω"}
        tolerance_fraction = 0.05
        ratings.power = {value = 0.5, unit = "W"}
        """,
        encoding="utf-8",
    )
    inventory = load_inventory(path, PartsCatalog(MODELS))
    results = inventory.find(catalog_key="Axial-Resistor", nominal={"value": 1000, "unit": "Ω"})
    assert set(results) == {"precision", "general"}
    precision = results["precision"]
    assert precision["nominal"]["value"] == 1000
    assert precision["measured"]["resistance"]["value"] == 1004
    assert precision["tolerance_fraction"] == 0.01
    assert results["general"]["ratings"]["power"]["value"] == 0.5
    assert set(inventory.find(package="axial", category="axial_resistor")) == {"precision"}
    assert set(inventory.find(minimum_quantity=4)) == {"general"}
    assert not inventory.find(nominal={"value": 1000, "unit": "F"})

    original_bytes = path.read_bytes()
    precision["nominal"]["value"] = 2000
    assert inventory.lookup("precision")["nominal"]["value"] == 1000
    assert inventory.shortages({"precision": 3, "general": 9}) == {}
    assert inventory.shortages({"precision": 4, "general": 12}) == {"precision": 1, "general": 2}
    assert inventory.shortages({"precision": 4}) == {"precision": 1}
    assert inventory.lookup("precision")["quantity"] == 3
    assert path.read_bytes() == original_bytes


def test_resolves_catalog_data_and_preserves_unknowns():
    inventory = Inventory(
        {
            "diode": {"catalog_key": "vishay-1n4148-tap", "model_key": "1N4148", "quantity": 1},
            "bjt": {"catalog_key": "BC547", "quantity": 0},
            "ceramic": {"catalog_key": "nonpolar-capacitor", "quantity": 2},
        },
        PartsCatalog(MODELS).lookup,
    )
    diode = inventory.lookup("diode")
    assert diode["package"] == "DO-35"
    assert diode["ratings"]["reverse_voltage_max"]["value"] == 75
    assert diode["model_key"] == "1n4148"
    assert set(inventory.find(model="1N4148")) == {"diode"}
    assert diode["nominal"] is diode["tolerance_fraction"] is None
    assert inventory.lookup("bjt")["model"] == "BC547"
    assert inventory.lookup("bjt")["package"] is None
    assert "bjt" not in inventory.find()
    assert "bjt" in inventory.find(minimum_quantity=0)
    assert inventory.shortages({"bjt": 2}) == {"bjt": 2}
    assert inventory.lookup("ceramic")["model"] is None
    assert inventory.lookup("unknown") is None


def test_inherits_nominal_and_tolerance_without_mutating_catalog(tmp_path):
    (tmp_path / "parts.toml").write_text(
        """
        [r1]
        category = "axial_resistor"
        terminals = ["1", "2"]
        nominal = {value = 1000, unit = "ohm"}
        tolerance_fraction = 0.05
        """
    )
    catalog = PartsCatalog(tmp_path)
    inventory = Inventory(
        {
            "bin": {
                "catalog_key": "r1",
                "quantity": 1,
                "ratings": {"power": {"value": 1, "unit": "W"}},
            }
        },
        catalog.lookup,
    )
    lot = inventory.lookup("bin")
    assert lot["nominal"] == catalog.lookup("r1")["nominal"]
    assert lot["tolerance_fraction"] == 0.05
    assert "ratings" not in catalog.lookup("r1")


@pytest.mark.parametrize(
    ("record", "message"),
    [
        ({"quantity": 1}, "catalog_key"),
        ({"catalog_key": "axial-resistor"}, "quantity"),
        ({"catalog_key": "axial-resistor", "quantity": -1}, "quantity"),
        ({"catalog_key": "axial-resistor", "quantity": True}, "quantity"),
        ({"catalog_key": "axial-resistor", "quantity": 1.0}, "quantity"),
        ({"catalog_key": "missing", "quantity": 1}, "unknown catalog key"),
        ({"model_key": "axial-resistor"}, "no SPICE model"),
        ({"model_key": "BC547"}, "incompatible"),
        ({"model_key": "missing"}, "no SPICE model"),
        ({"nominal": {"value": 1000}}, "finite numeric value and unit"),
        ({"nominal": {"value": 1000, "unit": "F"}}, "nominal.unit"),
        ({"nominal": {"value": -1, "unit": "ohm"}}, "positive"),
        ({"tolerance_fraction": 0.05}, "requires a nominal"),
        ({"ratings": {"power": {"unit": "", "value": 1}}}, "finite numeric value and unit"),
        ({"measured": {"gain": {"unit": "1", "value": float("nan")}}}, "finite numeric"),
        ({"package": ""}, "nonempty text"),
        ({"pins": {"1": "A"}}, "unknown fields"),
    ],
)
def test_invalid_lots(record, message):
    lot = {"catalog_key": "axial-resistor", "quantity": 1, **record}
    if message in {"catalog_key", "quantity"}:
        lot = record
    with pytest.raises(InventoryError, match=f"lot 'bin'.*{message}"):
        Inventory({"bin": lot}, PartsCatalog(MODELS).lookup)


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"package": "other"}, "package is already defined"),
        (
            {"ratings": {"reverse_voltage_max": {"value": 1, "unit": "V"}}},
            "ratings already defined",
        ),
    ],
)
def test_cannot_replace_catalog_facts(fields, message):
    lot = {"catalog_key": "vishay-1n4148-tap", "quantity": 1, **fields}
    with pytest.raises(InventoryError, match=message):
        Inventory({"bin": lot}, PartsCatalog(MODELS).lookup)


def test_rejects_invalid_file_and_availability_requests(tmp_path):
    path = tmp_path / "inventory.toml"
    path.write_text("[lot.x]\nquantity = 1\n[lot.x]\nquantity = 2\n")
    catalog = PartsCatalog(MODELS)
    with pytest.raises(InventoryError, match="inventory.toml"):
        load_inventory(path, catalog)
    stock = Inventory({"x": {"catalog_key": "BC557", "quantity": 1}}, catalog.lookup)
    with pytest.raises(InventoryError, match="unknown lot"):
        stock.shortages({"typo": 1})
    with pytest.raises(InventoryError, match="requested quantity"):
        stock.shortages({"x": 0})
    with pytest.raises(InventoryError, match="minimum_quantity"):
        stock.find(minimum_quantity=True)
    with pytest.raises(InventoryError, match="nominal filter"):
        stock.find(nominal={"value": 1})


def test_rejects_npn_model_for_sourced_pnp_part():
    catalog = PartsCatalog(MODELS)
    lot = {"catalog_key": "onsemi-bc557bta", "quantity": 1, "model_key": "BC547"}
    with pytest.raises(InventoryError, match="PNP.*NPN"):
        Inventory({"transistor": lot}, catalog.lookup)


def test_bjt_type_match_only_when_physical_and_model_types_are_known():
    catalog = PartsCatalog(MODELS)
    stock = Inventory(
        {
            "pnp": {"catalog_key": "onsemi-bc557bta", "quantity": 1, "model_key": "BC557"},
            "generic": {"catalog_key": "BC547", "quantity": 1},
            "physical_only": {"catalog_key": "onsemi-bc557bta", "quantity": 1},
        },
        catalog.lookup,
    )
    assert stock.lookup("pnp")["model_key"] == "bc557"
    assert stock.lookup("pnp")["bjt_type_match"] is True
    assert stock.lookup("generic")["bjt_type_match"] is None
    assert stock.lookup("physical_only")["bjt_type_match"] is None
