# SPICE sandbox

Four-package [uv](https://docs.astral.sh/uv/) workspace:

- **`dimensional/`** — independent typed physical quantities and SI dimensional algebra.
- **`circuit/`** — typed, backend-independent circuit declaration DSL ([spec](docs/circuit-dsl-spec-v0.1.md)).
- **`spicelab/`** — ports-and-adapters library (`spicelab`). It does not embed your circuits.
- **`electronics/`** — models, reusable blocks, experiments (runnable scripts), and tests.

## Physical quantities

The [dimensional library](dimensional/README.md) owns physical quantities,
unit constants, dimensional arithmetic, and generated inline typing.
Spicelab depends on dimensional through the uv workspace and re-exports its
existing unit API from `spicelab.domain` for compatibility.

```python
from dimensional import Current, Resistance, Voltage, V, kOhm

def ohms_law(r: Resistance, v: Voltage) -> Current:
    return v / r

current = ohms_law(10 * kOhm, 5 * V)
```

Run the workspace tests with `uv run pytest`. Build the independent dimensional
wheel with `uv build --package dimensional`.
