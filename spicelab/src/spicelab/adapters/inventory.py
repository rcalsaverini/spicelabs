"""Read an inventory snapshot from a human-editable TOML file."""

import tomllib
from pathlib import Path

from spicelab.adapters.parts_catalog import PartsCatalog
from spicelab.domain.inventory import Inventory, InventoryError


def load_inventory(path: Path, catalog: PartsCatalog) -> Inventory:
    """Load `[lot.<id>]` records using an already validated catalog."""
    try:
        with path.open("rb") as stream:
            raw = tomllib.load(stream)
        if raw.keys() - {"lot"} or not isinstance(raw.get("lot", {}), dict):
            raise InventoryError("expected [lot.<id>] tables")
        return Inventory(raw.get("lot", {}), catalog.lookup)
    except (tomllib.TOMLDecodeError, InventoryError) as exc:
        raise InventoryError(f"{path}: {exc}") from exc
