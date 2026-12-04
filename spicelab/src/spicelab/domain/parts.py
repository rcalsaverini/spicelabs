"""Validation rules for catalog records, independent of the storage format."""

import math
from typing import Any
from urllib.parse import urlsplit

CATEGORIES = {
    "axial_resistor",
    "nonpolar_capacitor",
    "electrolytic_capacitor",
    "diode",
    "led",
    "bjt",
    "dip_device",
    "tactile_switch",
    "trimmer",
}
MODEL_PROVENANCE = {"idealized", "generic", "manufacturer_supplied", "experimentally_fitted"}


_REQUIRED_TERMINAL_ROLES = {
    "electrolytic_capacitor": {"+", "-"},
    "diode": {"A", "K"},
    "led": {"A", "K"},
    "bjt": {"C", "B", "E"},
    "trimmer": {"end_1", "wiper", "end_2"},
}
_TWO_TERMINAL_CATEGORIES = {"axial_resistor", "nonpolar_capacitor"}
_CATEGORY_POLARITY = {
    "axial_resistor": "nonpolar",
    "nonpolar_capacitor": "nonpolar",
    "electrolytic_capacitor": "polarized",
    "diode": "polarized",
    "led": "polarized",
    "bjt": "polarized",
    "tactile_switch": "nonpolar",
    "trimmer": "nonpolar",
}
_PASSIVE_NOMINAL_UNITS = {
    "axial_resistor": {"ohm", "Ω"},
    "nonpolar_capacitor": {"F"},
    "electrolytic_capacitor": {"F"},
    "trimmer": {"ohm", "Ω"},
}


class CatalogError(ValueError):
    """Catalog data is malformed or makes an ambiguous claim."""


def identifier(value: object) -> bool:
    return isinstance(value, str) and bool(value) and value == value.strip()


def _unique_identifiers(value: object) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(identifier(item) for item in value)
        and len({item.casefold() for item in value}) == len(value)
    )


def _positive(value: object) -> bool:
    if type(value) is int:
        return value > 0
    return type(value) is float and math.isfinite(value) and value > 0


def check_bjt_model_type(part: dict[str, Any], model_type: str | None) -> bool | None:
    """Check known physical NPN/PNP type against a SPICE declaration kind."""
    if part["category"] != "bjt":
        return None
    physical_type = part.get("physical", {}).get("transistor_type")
    model_type = model_type.upper() if model_type is not None else None
    if physical_type is None or model_type not in {"NPN", "PNP"}:
        return None
    if physical_type != model_type:
        raise CatalogError(f"physical {physical_type} transistor conflicts with {model_type} model")
    return True


def validate_quantity(quantity: object, field: str) -> None:
    """Validate the common catalog quantity shape without interpreting units."""
    if not isinstance(quantity, dict):
        raise CatalogError(f"{field} must be a table")
    unknown = quantity.keys() - {"value", "unit", "conditions"}
    if unknown:
        raise CatalogError(f"{field} has unknown fields {sorted(unknown)}")
    number = quantity.get("value")
    if not identifier(quantity.get("unit")) or not (
        type(number) is int or (type(number) is float and math.isfinite(number))
    ):
        raise CatalogError(f"{field} requires a finite numeric value and unit")
    if "conditions" in quantity and not identifier(quantity["conditions"]):
        raise CatalogError(f"{field}.conditions must be nonempty text")


def validate_part(key: str, entry: object) -> None:
    """Validate a record. Omitted optional fields represent unknown facts."""

    def require(condition: bool, message: str) -> None:
        if not condition:
            raise CatalogError(f"{key}: {message}")

    def table(data: object, allowed: str, field: str) -> dict[str, Any]:
        require(isinstance(data, dict), f"{field} must be a table")
        unknown = data.keys() - set(allowed.split())
        require(not unknown, f"{field} has unknown fields {sorted(unknown)}")
        return data

    def text_fields(data: dict, fields: str) -> None:
        for field in fields.split():
            if field in data:
                require(identifier(data[field]), f"{field} must be nonempty text")

    part = table(
        entry,
        "category terminals polarity spice physical nominal ratings tolerance_fraction "
        "kind package pin_labels",
        "part",
    )
    text_fields(part, "category polarity kind package")
    category = part.get("category")
    require(category in CATEGORIES, "category is missing or unsupported")
    terminals = part.get("terminals")
    require(_unique_identifiers(terminals), "terminals must be distinct nonempty names")
    roles = _REQUIRED_TERMINAL_ROLES.get(category)
    if roles is not None:
        require(set(terminals) == roles, f"{category} requires terminals {sorted(roles)}")
    elif category in _TWO_TERMINAL_CATEGORIES:
        require(len(terminals) == 2, f"{category} requires exactly two terminals")
    else:
        require(len(terminals) >= 2, f"{category} requires at least two terminals")

    polarity = part.get("polarity")
    require(polarity in {None, "polarized", "nonpolar"}, "invalid polarity")
    expected_polarity = _CATEGORY_POLARITY.get(category)
    if polarity is not None and expected_polarity is not None:
        require(polarity == expected_polarity, f"{category} polarity must be {expected_polarity}")

    # These aliases belong to the existing reader's presentation contract.
    if "pin_labels" in part:
        labels = part["pin_labels"]
        require(
            isinstance(labels, dict)
            and all(identifier(pin) and terminal in terminals for pin, terminal in labels.items()),
            "invalid reader pin_labels",
        )

    if "spice" in part:
        model = table(part["spice"], "name file type provenance source conditions", "spice")
        text_fields(model, "name file type provenance source conditions")
        require(
            {"name", "file", "type", "provenance", "source"} <= model.keys(),
            "spice requires name, file, type, provenance and source",
        )
        require(model["provenance"] in MODEL_PROVENANCE, "invalid spice provenance")
        require(
            "/" not in model["file"]
            and "\\" not in model["file"]
            and model["file"].endswith(".lib"),
            "spice.file must be a local .lib filename",
        )

    if "physical" in part:
        _validate_physical(part["physical"], category, terminals, require, table, text_fields)
        try:
            check_bjt_model_type(part, part.get("spice", {}).get("type"))
        except CatalogError as exc:
            raise CatalogError(f"{key}: {exc}") from exc

    if "tolerance_fraction" in part:
        tolerance = part["tolerance_fraction"]
        require("nominal" in part, "tolerance_fraction requires a nominal value")
        require(
            type(tolerance) in (int, float) and 0 <= tolerance <= 1,
            "tolerance_fraction must be a number between 0 and 1",
        )
    quantities = [("nominal", part["nominal"])] if "nominal" in part else []
    if "ratings" in part:
        ratings = part["ratings"]
        require(isinstance(ratings, dict), "ratings must be a table of named quantities")
        quantities.extend((f"ratings.{name}", value) for name, value in ratings.items())
    nominal_units = _PASSIVE_NOMINAL_UNITS.get(category)
    for field, quantity in quantities:
        try:
            validate_quantity(quantity, field)
        except CatalogError as exc:
            raise CatalogError(f"{key}: {exc}") from exc
        if field == "nominal" and nominal_units is not None:
            require(_positive(quantity["value"]), f"{category} nominal.value must be positive")
            require(
                quantity["unit"] in nominal_units,
                f"{category} nominal.unit must be one of {sorted(nominal_units)}",
            )


def _validate_physical(data, category, terminals, require, table, text_fields) -> None:
    physical = table(
        data,
        "manufacturer mpn package variant source reference pin_count pins pin_order "
        "orientation dimensions_mm lead_spacing_mm transistor_type",
        "physical",
    )
    text_fields(physical, "manufacturer mpn package variant source reference orientation")
    if "source" in physical:
        try:
            source = urlsplit(physical["source"])
            valid_source = source.scheme in {"http", "https"} and bool(source.hostname)
        except ValueError:
            valid_source = False
        require(valid_source, "physical.source must be a datasheet URL")
    if "transistor_type" in physical:
        transistor_type = physical["transistor_type"]
        require(
            category == "bjt"
            and isinstance(transistor_type, str)
            and transistor_type in {"NPN", "PNP"},
            "physical.transistor_type must be NPN or PNP on a bjt record",
        )
        require(
            {"manufacturer", "mpn", "source", "reference"} <= physical.keys(),
            "physical.transistor_type requires manufacturer, mpn and datasheet reference",
        )
    # A family or package by itself cannot substantiate a physical pinout.
    if {"pins", "pin_order"} & physical.keys():
        require(
            {"manufacturer", "mpn", "package", "variant", "source", "reference", "orientation"}
            <= physical.keys(),
            "pin mapping requires manufacturer, mpn, package variant, datasheet and orientation",
        )
    count = physical.get("pin_count")
    if count is not None:
        require(type(count) is int and count > 0, "pin_count must be a positive integer")
    if "pins" in physical:
        pins = physical["pins"]
        require(
            isinstance(pins, dict)
            and bool(pins)
            and _unique_identifiers(list(pins))
            and all(terminal in terminals for terminal in pins.values()),
            "pins must map distinct physical identifiers to declared terminals",
        )
        require(count is None or len(pins) <= count, "pin mapping exceeds pin_count")
    if "pin_order" in physical:
        order = physical["pin_order"]
        require(
            _unique_identifiers(order) and set(order) == set(physical.get("pins", {})),
            "pin_order must list every mapped pin exactly once",
        )
    for field in ("dimensions_mm", "lead_spacing_mm"):
        if field in physical:
            measures = physical[field]
            require(
                isinstance(measures, dict)
                and bool(measures)
                and all(identifier(name) and _positive(value) for name, value in measures.items()),
                f"{field} must contain named, positive finite measurements",
            )
