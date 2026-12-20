# Dimensional

Dimensional exposes immutable scalar quantities in coherent SI units. For example:

```python
from dimensional import Current, Resistance, Voltage, V, kOhm

def ohms_law(r: Resistance, v: Voltage) -> Current:
    return v / r

current = ohms_law(10 * kOhm, 5 * V)
print(current)  # 500 µA
```

Quantity arithmetic computes dimensions at runtime. Inline generated overloads let
mypy and Pyright infer the concrete result for supported expressions, including
intermediate dimensions in voltage dividers, power calculations, and LC resonance.

The covariant dimension parameter encodes the seven SI exponents in the order
mass, length, time, current, temperature, amount, luminous intensity. The
generator derives these tags and relations from the existing quantity classes
and dimensional algebra. Bare `Quantity` remains available for an unknown
dimension. For combinations outside the finite generated set, or for arbitrary
integer exponents, the result type is generally `Quantity | float`. Runtime
validation and dimensional algebra still apply.

Magnitudes are finite floating-point values. Equality is exact; use
`is_close` for approximate comparisons, optionally with a dimension-compatible
absolute tolerance.

### Maintaining the dimensional overloads

From the dimensional package directory, regenerate the inline annotations after
changing a named quantity or the set of supported intermediate dimensions. Run
the typing and runtime checks:

```bash
uv run python tools/generate_unit_overloads.py
uv run python tools/generate_unit_overloads.py --check
uv run mypy --strict src/dimensional tools/generate_unit_overloads.py tests/typing
uv run pyright src/dimensional tools/generate_unit_overloads.py tests/typing
uv run pytest
uv run ruff check .
```

The generated declarations are checked in so consumers can obtain static
inference directly from the installed package. The typing fixtures exercise
valid formulas and require both checkers to reject incompatible operations.
