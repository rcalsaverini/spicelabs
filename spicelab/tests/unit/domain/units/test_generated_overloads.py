"""Cross-check generated static relations against the runtime dimensional algebra."""

import subprocess
import sys
from pathlib import Path
from types import get_original_bases
from typing import get_args, get_origin, get_overloads, get_type_hints

from spicelab.domain import Quantity, quantities
from spicelab.domain import quantity as quantity_module
from spicelab.domain.dimension import Dimension


def _dimension(annotation: object) -> Dimension:
    (literal,) = get_args(annotation)
    (exponents,) = get_args(literal)
    return Dimension(*(int(exponent) for exponent in exponents.split(",")))


def _quantity(annotation: object, value: float) -> Quantity:
    result = quantity_module._make_quantity(value, _dimension(annotation))
    assert isinstance(result, Quantity)
    return result


def test_concrete_dimension_annotations_match_runtime() -> None:
    for cls in Quantity.__subclasses__():
        if cls.__module__ == quantities.__name__:
            (base,) = get_original_bases(cls)
            assert _dimension(base) == cls.dimension


def test_generated_dimensional_overloads_match_runtime() -> None:
    namespace = vars(quantity_module) | vars(quantities)
    checked = 0
    for name in ("__mul__", "__truediv__", "__rtruediv__", "__pow__", "sqrt"):
        for overload in get_overloads(getattr(Quantity, name)):
            hints = get_type_hints(overload, globalns=namespace)
            receiver = hints.get("self")
            if get_origin(receiver) is not Quantity:
                continue  # Scalar overloads and general fallbacks have separate contracts.
            left = _quantity(receiver, 4)
            if name in ("__mul__", "__truediv__"):
                right = _quantity(hints["other"], 2)
                result = getattr(left, name)(right)
            elif name == "__rtruediv__":
                result = 2 / left
            elif name == "__pow__":
                (exponent,) = get_args(hints["exponent"])
                result = left**exponent
            else:
                result = left.sqrt()

            expected = hints["return"]
            if get_origin(expected) is Quantity:
                assert isinstance(result, Quantity)
                assert result.dimension == _dimension(expected)
            else:
                assert type(result) is expected
            checked += 1
    assert checked > 0


def test_generated_source_is_current() -> None:
    root = Path(__file__).resolve().parents[5]
    subprocess.run(
        [sys.executable, str(root / "tools/generate_unit_overloads.py"), "--check"],
        cwd=root,
        check=True,
    )
