# Spicelab Schematic

`spicelab-schematic` draws materialized [circuit](../circuit/README.md)
instances as SVG. The Python package is `spicelab_schematic`. It owns
schematic projection, symbol geometry, placement, routing, and connectivity
validation. The [Spicelab package](../spicelab/README.md) provides the command
line entry point.

## Draw from Python

```python
from circuit import BlockBuilder, ResistorSpec
from dimensional import kOhm
from spicelab_schematic import draw

with BlockBuilder() as builder:
    resistor = builder.instantiate("R1", ResistorSpec(10 * kOhm))
    vin = builder.expose(builder.net("vin", resistor.ports.a))
    out = builder.expose(builder.net("out", resistor.ports.b))
    block = builder.build(ports=(vin, out))

draw(block.instantiate("Load")).save("load.svg")
```

Automatic placement supports connected acyclic passive circuits and collapsed
blocks. Use `LayoutConstraints` to set placements explicitly. For hierarchical
output, pass `hierarchy=HierarchyMode.SHEETS` and call `save_bundle(directory)`
on the result.

From the workspace root, run `uv run --locked pytest schematic/tests` for the
drawing conformance suite. See the [schematic specification](../docs/schematic-spec-v0.1.md)
for supported symbols, layout constraints, and validation rules.
