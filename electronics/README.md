# Electronics

This package contains concrete circuit declarations and runnable examples
built with [Circuit](../circuit/README.md) and [Dimensional](../dimensional/README.md).
Put reusable circuit blocks in `circuits/` and use the public library APIs
to inspect or draw them.

## Voltage divider

From the workspace root, run the example to materialize the circuit, check its
connections, and print the named nets:

```sh
uv run --locked python electronics/circuits/voltage_divider.py
```

Use the [Spicelab CLI](../spicelab/README.md) to draw the same circuit:

```sh
uv run --locked spicelab-draw electronics/circuits/voltage_divider.py -o divider.svg
```
