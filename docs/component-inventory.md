# Component inventory

Inventory describes counted stock. Each record refers to an entry in the
[component catalog](component-catalog.md) and has its own lot ID. Equal nominal
values can have different ratings, tolerances, packages, model references or
measurements. Use distinct lot IDs for independently counted groups, even when
all their documented properties match.

Save the following **fictional sample** as `inventory.toml` to try the queries.
The numbers describe example data.

```toml
[lot.precision]
catalog_key = "axial-resistor"
quantity = 3
nominal = { value = 1000, unit = "ohm" }
tolerance_fraction = 0.01
ratings.power = { value = 0.25, unit = "W", conditions = "At ambient 25 °C" }

[lot.general]
catalog_key = "axial-resistor"
quantity = 10
nominal = { value = 1000, unit = "ohm" }
tolerance_fraction = 0.05

[lot.switching_diodes]
catalog_key = "vishay-1n4148-tap"
quantity = 0
model_key = "1N4148"
```

## File format

- Each `[lot.<id>]` table requires a catalog key and a nonnegative integer
  quantity. Zero records a known empty lot. Lot IDs are case-sensitive.
  Catalog references are case-insensitive. An empty file is valid.
- Optional `nominal`, `tolerance_fraction`, and `ratings` supply lot facts
  where the catalog has no corresponding value. The inventory applies the
  same validation as the catalog and rejects duplicate definitions, including
  a rating name already defined by the catalog. A tolerance requires a known
  effective nominal. Use the catalog unit conventions, such as `F` for
  capacitance and `ohm` or `Ω` for resistance.
- The package comes from `physical.package` in the catalog when present.
  Otherwise, optional `package` records the lot's observed package label.
  The label carries no pin mapping.
- A model comes from the lot's catalog entry when present. Otherwise,
  optional `model_key` references a separate catalog entry with a SPICE
  model of the same category and logical terminals. This is the owner's
  choice of simulation model. Check model suitability for the intended
  circuit. The model's provenance remains in its catalog record. Known
  conflicting NPN and PNP types are rejected. The resolved `bjt_type_match`
  is `True` when both types are known and agree, and `None` when the check is
  unavailable or inapplicable. A type match alone establishes neither model
  provenance nor suitability for the circuit.
- Optional `measured.<name>` stores a quantity with `value`, `unit`,
  and optional `conditions`. Use explicit unit symbols, including `"1"`
  for a dimensionless quantity. These observations stay separate from
  nominal values and ratings. Ratings and measurements with device-specific
  names retain their supplied units and signed finite values.
- Omitted optional facts come from the catalog where available. A resolved
  record uses Python `None` for unknown nominal, tolerance, package or model,
  and an empty map for ratings or measurements with no known entries.

## Queries and quantity constraints

```python
from pathlib import Path

from spicelab.adapters.inventory import load_inventory
from spicelab.adapters.parts_catalog import PartsCatalog

stock = load_inventory(Path("inventory.toml"), PartsCatalog(Path("electronics/models")))

# Both resistor lots match. Use minimum_quantity=4 to get only "general".
matches = stock.find(catalog_key="axial-resistor", nominal={"value": 1000, "unit": "ohm"})
assert set(matches) == {"precision", "general"}

# Counts are per lot. Combine demand for each lot before checking a candidate.
assert stock.shortages({"precision": 4, "general": 8}) == {"precision": 1}
assert stock.shortages({"precision": 3}) == {}
```

`find` applies all supplied filters. Nominal matching compares the numeric
value and unit, treating `ohm` and `Ω` as equivalent. Category, package and
model names can also be matched exactly. The default minimum of 1 excludes
empty lots. Use `minimum_quantity=0` to include them. A supplied filter on
an unknown field cannot match. `lookup(lot_id)` returns a detached record
or `None` for an unknown lot.

`shortages` takes positive integer counts keyed by lot ID and returns only
the additional quantities needed. Unknown lot IDs raise `InventoryError`.
This check uses the loaded snapshot. Evaluating candidates or running
simulations leaves quantities and the source file intact. Edit the file and
reload it to reflect changes in stock.
