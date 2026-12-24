"""Read the single ASCII plot emitted by our ngspice batch deck."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class RawPlot:
    name: str
    is_complex: bool
    count: int
    units: dict[str, str]
    vectors: dict[str, tuple[complex, ...]]


def read_plot(text: str) -> RawPlot:
    """Parse a complete ASCII plot, retaining the real and imaginary components."""
    header, marker, contents = text.partition("\nVariables:")
    variables, data_marker, data = contents.partition("\nValues:")
    if not marker or not data_marker:
        raise ValueError("Missing ASCII rawfile sections")

    fields = {}
    for line in header.splitlines():
        key, _, field = line.partition(":")
        if key in fields:
            raise ValueError(f"Duplicate rawfile field {key!r}")
        fields[key] = field.strip()
    try:
        name = fields["Plotname"]
        flags = set(fields["Flags"].split())
        count = int(fields["No. Points"])
        width = int(fields["No. Variables"])
    except (KeyError, ValueError) as error:
        raise ValueError("Invalid rawfile header") from error
    if count < 1 or width < 1 or len(flags & {"real", "complex"}) != 1:
        raise ValueError("Invalid rawfile counts or flags")
    is_complex = "complex" in flags

    units: dict[str, str] = {}
    for index, line in enumerate(variables.strip().splitlines()):
        parts = line.split()
        if len(parts) < 3 or parts[0] != str(index):
            raise ValueError("Invalid rawfile variable declaration")
        key = parts[1].lower()
        if key in units:
            raise ValueError(f"Duplicate rawfile vector {key!r}")
        units[key] = parts[2].lower()
    if len(units) != width:
        raise ValueError("Rawfile variable count does not match header")

    tokens = data.split()
    if len(tokens) != count * (width + 1):
        raise ValueError("Incomplete rawfile or unexpected extra plot")
    columns: list[list[complex]] = [[] for _ in units]
    for row in range(count):
        offset = row * (width + 1)
        if tokens[offset] != str(row):
            raise ValueError(f"Incorrect rawfile row index at {row}")
        for column, token in zip(columns, tokens[offset + 1 : offset + width + 1], strict=True):
            parts = token.split(",")
            if len(parts) != (2 if is_complex else 1):
                raise ValueError("Unexpected real or complex rawfile value")
            value = complex(*map(float, parts))
            if not isfinite(value.real) or not isfinite(value.imag):
                raise ValueError("Nonfinite rawfile sample")
            column.append(value)
    return RawPlot(
        name, is_complex, count, units, dict(zip(units, map(tuple, columns), strict=True))
    )
