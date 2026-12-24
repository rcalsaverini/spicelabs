# Spicelab

Spicelab provides the `spicelab-draw` command and compatibility imports for
schematics and physical quantities. Drawing is implemented in the
[schematic library](../schematic/README.md). Circuit examples live in
[Electronics](../electronics/README.md).

## Draw a circuit

From the workspace root, run:

```sh
uv run --locked spicelab-draw electronics/circuits/voltage_divider.py -o divider.svg
```

The command loads the Python file as a module. It looks for a top-level
`circuit` containing a `Block` or `BlockInstance`, then falls back to the
only public circuit object in the module. Use `--object` to name a block,
instance, or zero-argument factory.

Without `-o`, the command writes an SVG beside the input file. With
`--bundle`, it writes the root sheet, child sheets, and link manifest to
a new directory. Run `uv run spicelab-draw --help` for the options.

Existing Python callers can continue importing from `spicelab.schematic`.
New drawing code can import directly from `spicelab_schematic`.
