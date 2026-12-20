"""Generate inline quantity overloads from the runtime dimension algebra."""

from __future__ import annotations

import argparse
import re
from fractions import Fraction
from itertools import product
from pathlib import Path

from spicelab.domain import dimension as dim
from spicelab.domain import quantities
from spicelab.domain.dimension import Dimension
from spicelab.domain.quantity import Quantity

ROOT = Path(__file__).resolve().parents[1] / "spicelab/src/spicelab/domain"

# Intermediate results needed by voltage dividers, power, energy and LC resonance.
INTERMEDIATES = {
    dim.CURRENT**2,
    dim.VOLTAGE**2,
    dim.TIME**2,
    dim.VOLTAGE * dim.RESISTANCE,
}


def replace_block(source: str, name: str, generated: str, indent: str = "") -> str:
    start = f"{indent}# BEGIN GENERATED {name}\n"
    end = f"{indent}# END GENERATED {name}\n"
    before, remainder = source.split(start, 1)
    _, after = remainder.split(end, 1)
    return before + start + generated + end + after


def tag(dimension: Dimension) -> str:
    return 'Literal["' + ",".join(str(exp) for exp in dimension.exponents) + '"]'


def generate() -> dict[Path, str]:
    classes = {
        quantity_type.dimension: quantity_type
        for quantity_type in sorted(Quantity.__subclasses__(), key=lambda cls: cls.__name__)
        if quantity_type.__module__ == quantities.__name__
    }
    supported = sorted(set(classes) | INTERMEDIATES, key=lambda d: d.exponents)

    referenced_classes: set[str] = set()

    def result(dimension: Dimension) -> str | None:
        if dimension.is_dimensionless:
            return "float"
        quantity_type = classes.get(dimension)
        if quantity_type:
            referenced_classes.add(quantity_type.__name__)
            return quantity_type.__name__
        if dimension in INTERMEDIATES:
            return f"Quantity[{tag(dimension)}]"
        return None

    def overload(method: str, signature: str, returns: str) -> str:
        declaration = f"    def {method}({signature}) -> {returns}: ...\n"
        if len(declaration.rstrip()) > 100:
            parameters = signature.replace(", other:", ",\n        other:")
            parameters = parameters.replace(", exponent:", ",\n        exponent:")
            declaration = (
                f"    def {method}(\n        {parameters},\n    ) -> {returns}: ...\n"
            )
        return "    @overload\n" + declaration + "\n"

    source_path = ROOT / "quantities.py"
    source = source_path.read_text()
    for dimension, quantity_type in classes.items():
        name = quantity_type.__name__
        source, count = re.subn(
            rf'(class {name}\(\s*)Quantity(?:\[Literal\["[^"]*"\]\])?',
            lambda match: match.group(1) + f"Quantity[{tag(dimension)}]",
            source,
            count=1,
        )
        if count != 1:
            raise ValueError(f"Cannot locate the base class of {name}")

    generated: dict[str, str] = {}
    for method in ("__mul__", "__truediv__"):
        lines = [overload(method, "self, other: float", "Self")]
        for left, right in product(supported, repeat=2):
            dimension = left * right if method == "__mul__" else left / right
            returns = result(dimension)
            if returns is not None:
                signature = f"self: Quantity[{tag(left)}], other: Quantity[{tag(right)}]"
                lines.append(overload(method, signature, returns))
        lines.append(overload(method, "self, other: Quantity", "Quantity | float"))
        generated[method] = "".join(lines)
    for method in ("__rtruediv__", "__pow__", "sqrt"):
        lines = []
        if method == "__pow__":
            lines.extend([
                overload(method, "self, exponent: Literal[0]", "float"),
                overload(method, "self, exponent: Literal[1]", "Self"),
            ])
        for dimension in supported:
            self_type = f"self: Quantity[{tag(dimension)}]"
            if method == "__rtruediv__":
                returns = result(dimension**-1)
                if returns:
                    lines.append(overload(method, f"{self_type}, other: float", returns))
            elif method == "__pow__":
                for exponent in (-2, -1, 2, 3):
                    returns = result(dimension**exponent)
                    if returns:
                        signature = f"{self_type}, exponent: Literal[{exponent}]"
                        lines.append(overload(method, signature, returns))
            else:
                try:
                    returns = result(dimension ** Fraction(1, 2))
                except ValueError:
                    continue
                if returns:
                    lines.append(overload(method, self_type, returns))
        signature = {"__rtruediv__": "other: float", "__pow__": "exponent: int", "sqrt": ""}[method]
        returns = "Quantity | float" if method == "__pow__" else "Quantity"
        lines.append(overload(method, f"self, {signature}" if signature else "self", returns))
        generated[method] = "".join(lines)

    quantity = ROOT / "quantity.py"
    base_source = quantity.read_text()
    imports = "if TYPE_CHECKING:\n    from .quantities import (\n"
    imports += "".join(f"        {name},\n" for name in sorted(referenced_classes))
    imports += "    )\n"
    base_source = replace_block(base_source, "imports", imports)
    for method, signatures in generated.items():
        base_source = replace_block(base_source, method, signatures, "    ")
    return {source_path: source, quantity: base_source}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if generated source is stale.")
    args = parser.parse_args()
    stale = False
    for path, source in generate().items():
        if path.read_text() == source:
            continue
        if args.check:
            print(f"Generated source is stale: {path.name}")
            stale = True
        else:
            path.write_text(source)
    if stale:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
