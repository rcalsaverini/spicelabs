# SPICE sandbox

[uv](https://docs.astral.sh/uv/) workspace:

- **[`dimensional/`](dimensional/README.md)** — independent typed physical quantities and SI dimensional algebra.
- **[`circuit/`](circuit/README.md)** — typed, backend-independent circuit declaration DSL ([spec](docs/circuit-dsl-spec-v0.1.md)).
- **[`schematic/`](schematic/README.md)** — standalone schematic geometry, layout, validation, and rendering library (`spicelab_schematic`).
- **[`simulation/`](simulation/README.md)** — typed circuit simulation with ngspice.
- **[`instrumentation/`](instrumentation/README.md)** — sampled signal captures and time, XY, and AC plots.
- **[`spicelab/`](spicelab/README.md)** — ports-and-adapters library (`spicelab`). It does not embed your circuits.
- **[`electronics/`](electronics/README.md)** — models, reusable blocks, experiments (runnable scripts), and tests.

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

## Schematics

Run the schematic command on a Python circuit file:

```sh
uv run spicelab-draw electronics/circuits/voltage_divider.py -o divider.svg
uv run spicelab-draw my_circuit.py --object build_circuit --bundle -o sheets
```

The command executes the file as a module. It draws a top-level `circuit`
containing a `Block` or `BlockInstance`, or the only public circuit object
when there is no such `circuit`. Use `--object` to select a named object or
a factory that can be called without arguments. By default, `my_circuit.py`
writes `my_circuit.svg` beside the input. `--bundle` writes the root sheet,
child sheets and link manifest to a new directory.

Draw a materialized circuit as an SVG. Spicelab automatically places connected
acyclic resistor and capacitor chains and branches, and can lay out collapsed
blocks. Use explicit placements for supported primitives outside that subset.

```python
from circuits.voltage_divider import voltage_divider
from dimensional import kOhm
from circuit import ResistorSpec
from spicelab_schematic import draw

divider = voltage_divider(ResistorSpec(10 * kOhm)).instantiate("VD")
draw(divider).save("divider.svg")
```

The drawing library can be used independently of Spicelab. The `spicelab-draw`
entry point belongs to Spicelab, and `spicelab.schematic` re-exports the public
drawing API for existing callers.

The symbol catalog covers resistors, ceramic, film and bipolar electrolytic
capacitors, polarized electrolytic capacitors, diodes, NPN and PNP transistors
and collapsed blocks. Values use the stored nominal magnitude and SI unit.
Automatic routing is bounded. A `LayoutFailure` carries its stage, occurrence
path and search exhaustion flag. `UnsupportedSymbolError` identifies components
outside the catalog. Invalid constraints and invalid geometry have distinct
errors.

Use `LayoutConstraints(placements={...})` to supply positions or orientations
keyed by occurrence tuples. For manual wiring, use `project`, `ExplicitLayout`,
`build_document` and `save_svg`. `route` can fill in wires for a fixed layout.

Use `draw(instance, hierarchy=HierarchyMode.SHEETS)` to draw each composite
occurrence on its own sheet. A multi-sheet result requires
`save(path, sheet=(...))` for one sheet, or `save_bundle(directory)` for every
sheet and the manifest. See the [specification](docs/schematic-spec-v0.1.md) and
[implementation and verification record](docs/schematic-implementation-plan.md).

## Simulation

The [simulation library](simulation/README.md) compiles a materialized circuit
and an explicit test bench into an ngspice deck. From the workspace root,
run the passive reference experiment with ngspice installed:

```sh
uv run --locked python electronics/experiments/passive_simulation.py
```

## Instrumentation

The [instrumentation library](instrumentation/README.md) plots completed
simulation results and in-memory measurements. The RC example exports
time traces, channel XY, and AC response plots:

```sh
uv run --locked --group instrumentation-plots python electronics/experiments/rc_plots.py
```
