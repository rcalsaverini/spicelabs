"""Owned component lots and read-only availability checks."""

from collections.abc import Callable, Mapping
from copy import deepcopy
from typing import Any

from spicelab.domain.parts import (
    CatalogError,
    check_bjt_model_type,
    identifier,
    validate_part,
    validate_quantity,
)


class InventoryError(ValueError):
    """An invalid stock record or availability request."""


def _count(value: object, *, minimum: int, field: str) -> None:
    if type(value) is not int or value < minimum:
        raise InventoryError(f"{field} must be an integer >= {minimum}")


def _nominal_key(quantity: dict[str, Any]) -> tuple[int | float, str]:
    unit = "ohm" if quantity["unit"] == "Ω" else quantity["unit"]
    return quantity["value"], unit


class Inventory:
    """A snapshot of independently counted lots resolved against a component catalog."""

    def __init__(
        self,
        lots: Mapping[str, Any],
        catalog_lookup: Callable[[str], dict[str, Any] | None],
    ) -> None:
        self._lots: dict[str, dict[str, Any]] = {}
        for key, lot in lots.items():
            if not identifier(key):
                raise InventoryError(f"invalid lot ID {key!r}")
            try:
                self._lots[key] = _resolve_lot(key, lot, catalog_lookup)
            except (CatalogError, InventoryError) as exc:
                raise InventoryError(f"lot {key!r}: {exc}") from exc

    def lookup(self, lot_id: str) -> dict[str, Any] | None:
        """Return a detached record for an exact, case-sensitive lot ID."""
        return deepcopy(self._lots.get(lot_id))

    def find(
        self,
        *,
        category: str | None = None,
        catalog_key: str | None = None,
        nominal: dict[str, Any] | None = None,
        package: str | None = None,
        model: str | None = None,
        minimum_quantity: int = 1,
    ) -> dict[str, dict[str, Any]]:
        """Find individual lots satisfying every supplied filter."""
        _count(minimum_quantity, minimum=0, field="minimum_quantity")
        nominal_key = None
        if nominal is not None:
            try:
                validate_quantity(nominal, "nominal filter")
            except CatalogError as exc:
                raise InventoryError(str(exc)) from exc
            nominal_key = _nominal_key(nominal)
        matches = {}
        for key, lot in self._lots.items():
            if lot["quantity"] < minimum_quantity:
                continue
            if catalog_key is not None and lot["catalog_key"] != catalog_key.casefold():
                continue
            if any(
                expected is not None and lot[field] != expected
                for field, expected in (
                    ("category", category),
                    ("package", package),
                    ("model", model),
                )
            ):
                continue
            if nominal_key is not None and (
                lot["nominal"] is None or _nominal_key(lot["nominal"]) != nominal_key
            ):
                continue
            matches[key] = deepcopy(lot)
        return matches

    def shortages(self, requested: Mapping[str, int]) -> dict[str, int]:
        """Return positive deficits for a combined demand by lot ID."""
        deficits = {}
        for key, count in requested.items():
            _count(count, minimum=1, field=f"requested quantity for {key!r}")
            if key not in self._lots:
                raise InventoryError(f"unknown lot {key!r}")
            deficit = count - self._lots[key]["quantity"]
            if deficit > 0:
                deficits[key] = deficit
        return deficits


def _resolve_lot(
    key: str, lot: object, catalog_lookup: Callable[[str], dict[str, Any] | None]
) -> dict[str, Any]:
    fields = {
        "catalog_key",
        "quantity",
        "nominal",
        "tolerance_fraction",
        "ratings",
        "package",
        "model_key",
        "measured",
    }
    if not isinstance(lot, dict):
        raise InventoryError("expected a table")
    unknown = lot.keys() - fields
    if unknown:
        raise InventoryError(f"unknown fields {sorted(unknown)}")
    _count(lot.get("quantity"), minimum=0, field="quantity")
    catalog_key = lot.get("catalog_key")
    if not identifier(catalog_key):
        raise InventoryError("catalog_key must be nonempty text")
    part = catalog_lookup(catalog_key)
    if part is None:
        raise InventoryError(f"unknown catalog key {catalog_key!r}")
    part = deepcopy(part)

    for field in ("nominal", "tolerance_fraction"):
        if field in lot:
            if field in part:
                raise InventoryError(f"{field} is already defined in the catalog")
            part[field] = lot[field]

    if "ratings" in lot:
        ratings = lot["ratings"]
        if not isinstance(ratings, dict):
            raise InventoryError("ratings must be a table")
        catalog_ratings = part.get("ratings", {})
        conflicts = ratings.keys() & catalog_ratings.keys()
        if conflicts:
            raise InventoryError(f"ratings already defined in the catalog: {sorted(conflicts)}")
        part["ratings"] = catalog_ratings | ratings

    package = part.get("physical", {}).get("package")
    if "package" in lot:
        if package is not None:
            raise InventoryError("package is already defined in the catalog")
        package = lot["package"]
        if not identifier(package):
            raise InventoryError("package must be nonempty text")

    model = part.get("spice")
    model_key = lot.get("model_key")
    if "model_key" in lot:
        if model is not None:
            raise InventoryError("SPICE model is already defined in the catalog")
        if not identifier(model_key):
            raise InventoryError("model_key must be nonempty text")
        model_part = catalog_lookup(model_key)
        if model_part is None or "spice" not in model_part:
            raise InventoryError(f"no SPICE model at catalog key {model_key!r}")
        if (
            model_part["category"] != part["category"]
            or set(model_part["terminals"]) != set(part["terminals"])
            or (
                "polarity" in model_part
                and "polarity" in part
                and model_part["polarity"] != part["polarity"]
            )
        ):
            raise InventoryError(f"model_key {model_key!r} has incompatible electrical metadata")
        model = model_part["spice"]
    elif model is not None:
        model_key = catalog_key

    measured = lot.get("measured", {})
    if not isinstance(measured, dict):
        raise InventoryError("measured must be a table of named quantities")
    for name, quantity in measured.items():
        if not identifier(name):
            raise InventoryError("measured characteristic names must be nonempty text")
        validate_quantity(quantity, f"measured.{name}")

    validate_part(key, part)
    bjt_type_match = check_bjt_model_type(part, model["type"] if model is not None else None)
    return deepcopy(
        {
            "catalog_key": catalog_key.casefold(),
            "quantity": lot["quantity"],
            "category": part["category"],
            "nominal": part.get("nominal"),
            "tolerance_fraction": part.get("tolerance_fraction"),
            "ratings": part.get("ratings", {}),
            "package": package,
            "model_key": model_key.casefold() if model_key is not None else None,
            "model": model["name"] if model is not None else None,
            "measured": measured,
            "bjt_type_match": bjt_type_match,
        }
    )
