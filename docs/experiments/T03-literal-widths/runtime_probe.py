"""Runtime conformance probe for T03 literal-width interfaces on Python 3.14.10.

Run from the repository root:

    UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
      PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T03-literal-widths \
      uv run python docs/experiments/T03-literal-widths/runtime_probe.py
"""

from __future__ import annotations

import enum
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import FrozenInstanceError, dataclass, is_dataclass
from typing import Generic, Literal, TypeVar, get_args, get_origin

from dimensional import kOhm

from t03_widths import (
    Block,
    DACPorts,
    Port,
    PortVector,
    accepts_any_dac,
    r2r_ladder,
)

EXPECTED_PYTHON = (3, 14, 10)
SECTIONS = ("environment", "portvector", "dacports", "ladder", "alias")
RESULTS: list[tuple[str, str]] = []


class _MyInt(int):
    pass


class _WidthEnum(enum.IntEnum):
    EIGHT = 8


class _TupleSubclass(tuple):
    pass


def check(section: str, label: str, condition: bool) -> None:
    assert condition, f"{section}: {label}"
    RESULTS.append((section, label))


def expect_error(
    section: str,
    label: str,
    expected: type[BaseException],
    action: Callable[[], object],
    *,
    message_part: str | None = None,
) -> BaseException:
    try:
        action()
    except expected as exc:
        check(section, f"{label}: raised {expected.__name__}", True)
        if message_part is not None:
            check(section, f"{label}: message", message_part in str(exc))
        return exc
    except BaseException as exc:
        raise AssertionError(
            f"{section}: {label}: expected {expected.__name__}, "
            f"got {type(exc).__name__}: {exc}"
        ) from exc
    raise AssertionError(f"{section}: {label}: expected {expected.__name__}, nothing raised")


def ports_from(names: list[str]) -> tuple[Port, ...]:
    return tuple(Port(name) for name in names)


def check_environment() -> None:
    check(
        "environment",
        "Python runtime is 3.14.10",
        sys.version_info[:3] == EXPECTED_PYTHON,
    )


def check_portvector() -> None:
    check(
        "portvector",
        "PortVector is a frozen dataclass",
        is_dataclass(PortVector) and PortVector.__dataclass_params__.frozen is True,
    )

    valid_cases: list[tuple[int, list[str]]] = [
        (1, ["B_0"]),
        (4, ["B_0", "B_1", "B_2", "B_3"]),
        (8, [f"B_{i}" for i in range(8)]),
    ]
    for width, names in valid_cases:
        ports = ports_from(names)
        vector = PortVector(width=width, ports=ports)
        check("portvector", f"width {width}: value", vector.width == width)
        check("portvector", f"width {width}: type is int", type(vector.width) is int)
        check("portvector", f"width {width}: width == len(ports)", vector.width == len(vector.ports))
        check("portvector", f"width {width}: tuple storage", type(vector.ports) is tuple)
        check("portvector", f"width {width}: exact count", len(vector.ports) == width)
        check("portvector", f"width {width}: order preserved", [p.name for p in vector.ports] == names)
        check("portvector", f"width {width}: port values equal", vector.ports == ports)
        check("portvector", f"width {width}: instance type", type(vector) is PortVector)

    reversed_names = ["MSB", "B_2", "B_1", "LSB"]
    order_vector = PortVector(width=4, ports=ports_from(reversed_names))
    check(
        "portvector",
        "order is not sorted or rearranged",
        [p.name for p in order_vector.ports] == reversed_names,
    )

    vector = PortVector(width=4, ports=ports_from(["B0", "B1", "B2", "B3"]))
    expect_error(
        "portvector",
        "frozen width assignment",
        FrozenInstanceError,
        lambda: setattr(vector, "width", 8),
    )
    expect_error(
        "portvector",
        "frozen ports assignment",
        FrozenInstanceError,
        lambda: setattr(vector, "ports", ()),
    )
    check("portvector", "ports tuple has no append", not hasattr(vector.ports, "append"))
    check("portvector", "width unchanged after rejected writes", vector.width == 4)

    invalid_widths: list[tuple[str, object]] = [
        ("bool True", True),
        ("bool False", False),
        ("zero", 0),
        ("negative -1", -1),
        ("negative -8", -8),
        ("float 8.0", 8.0),
        ("string '8'", "8"),
        ("None", None),
        ("int subclass", _MyInt(8)),
        ("int enum", _WidthEnum.EIGHT),
    ]
    for label, bad_width in invalid_widths:
        expect_error(
            "portvector",
            f"invalid width {label}",
            ValueError,
            lambda bad_width=bad_width: PortVector(width=bad_width, ports=ports_from(["B0"])),
            message_part="Width must be a positive integer",
        )
    check(
        "portvector",
        "bool is an int subclass yet rejected by type(width) is int",
        isinstance(True, int) and type(True) is not int,
    )

    mismatch_cases: list[tuple[str, int, list[str], str]] = [
        ("width 8/count 7", 8, [f"B_{i}" for i in range(7)], "Port-vector cardinality mismatch"),
        ("width 8/count 9", 8, [f"B_{i}" for i in range(9)], "Port-vector cardinality mismatch"),
        ("width 1/count 0", 1, [], "Port-vector cardinality mismatch"),
        ("width 1/count 2", 1, ["B0", "B1"], "Port-vector cardinality mismatch"),
        ("width 4/count 3", 4, ["B0", "B1", "B2"], "Port-vector cardinality mismatch"),
        ("literal 0/count 0", 0, [], "Width must be a positive integer"),
        ("literal 0/count 1", 0, ["B0"], "Width must be a positive integer"),
    ]
    for label, width, names, message in mismatch_cases:
        expect_error(
            "portvector",
            f"mismatch {label}",
            ValueError,
            lambda width=width, names=names: PortVector(width=width, ports=ports_from(names)),
            message_part=message,
        )

    ports8 = ports_from([f"B_{i}" for i in range(8)])
    expect_error(
        "portvector",
        "list input rejected",
        TypeError,
        lambda: PortVector(width=8, ports=list(ports8)),
        message_part="immutable tuple",
    )
    expect_error(
        "portvector",
        "tuple subclass rejected",
        TypeError,
        lambda: PortVector(width=2, ports=_TupleSubclass((Port("A"), Port("B")))),
        message_part="immutable tuple",
    )


def check_dacports() -> None:
    bits8 = PortVector(width=8, ports=ports_from([f"BIT_{i}" for i in range(8)]))
    out = Port("LADDER_0")
    gnd = Port("gnd")
    dac8 = DACPorts(bits=bits8, out=out, gnd=gnd)

    check("dacports", "DACPorts is a frozen dataclass", is_dataclass(DACPorts) and DACPorts.__dataclass_params__.frozen is True)
    check("dacports", "bits preserved", dac8.bits == bits8)
    check("dacports", "width from bits", dac8.bits.width == 8 and type(dac8.bits.width) is int)
    check("dacports", "out and gnd preserved", (dac8.out, dac8.gnd) == (out, gnd))
    check("dacports", "ports tuple remains tuple", type(dac8.bits.ports) is tuple)

    block8 = Block(ports=dac8)
    check("dacports", "accepts_any_dac width 8", accepts_any_dac(block8) == 8)
    check("dacports", "accepts_any_dac returns int", type(accepts_any_dac(block8)) is int)
    check("dacports", "Block default occurrences empty", block8.occurrence_names == ())

    bits4 = PortVector(width=4, ports=ports_from([f"BIT_{i}" for i in range(4)]))
    dac4 = DACPorts(bits=bits4, out=Port("LADDER_0"), gnd=Port("gnd"))
    check("dacports", "accepts_any_dac width 4", accepts_any_dac(Block(ports=dac4)) == 4)

    expect_error(
        "dacports",
        "frozen bits assignment",
        FrozenInstanceError,
        lambda: setattr(dac8, "bits", bits4),
    )
    expect_error(
        "dacports",
        "frozen out assignment",
        FrozenInstanceError,
        lambda: setattr(dac8, "out", Port("other")),
    )
    expect_error(
        "dacports",
        "frozen block ports assignment",
        FrozenInstanceError,
        lambda: setattr(block8, "ports", dac4),
    )


def expected_occurrence_names(n_bits: int) -> tuple[str, ...]:
    horizontal = [f"R_{i}" for i in range(n_bits - 1)]
    vertical = [f"2R_{i}" for i in range(n_bits)]
    return tuple(horizontal + vertical + ["TERM"])


def check_ladder() -> None:
    for n_bits in (1, 4, 8):
        block = r2r_ladder(n_bits, 10 * kOhm)
        dac = block.ports
        bits = dac.bits

        check("ladder", f"n={n_bits}: block type", type(block) is Block)
        check("ladder", f"n={n_bits}: DACPorts type", type(dac) is DACPorts)
        check("ladder", f"n={n_bits}: PortVector type", type(bits) is PortVector)
        check(
            "ladder",
            f"n={n_bits}: width and type",
            bits.width == n_bits and type(bits.width) is int,
        )
        check(
            "ladder",
            f"n={n_bits}: tuple and count",
            type(bits.ports) is tuple and len(bits.ports) == n_bits,
        )
        check(
            "ladder",
            f"n={n_bits}: bit order MSB-first",
            [port.name for port in bits.ports] == [f"BIT_{i}" for i in range(n_bits)],
        )
        check(
            "ladder",
            f"n={n_bits}: out and gnd names",
            (dac.out.name, dac.gnd.name) == ("LADDER_0", "gnd"),
        )

        names = block.occurrence_names
        horizontal = tuple(name for name in names if name.startswith("R_"))
        vertical = tuple(name for name in names if name.startswith("2R_"))
        check(
            "ladder",
            f"n={n_bits}: names are tuple[str, ...]",
            type(names) is tuple and all(type(name) is str for name in names),
        )
        check("ladder", f"n={n_bits}: total 2n occurrences", len(names) == 2 * n_bits)
        check(
            "ladder",
            f"n={n_bits}: n-1 horizontal R occurrences",
            horizontal == tuple(f"R_{i}" for i in range(n_bits - 1)),
        )
        check(
            "ladder",
            f"n={n_bits}: n vertical 2R occurrences",
            vertical == tuple(f"2R_{i}" for i in range(n_bits)),
        )
        check("ladder", f"n={n_bits}: one TERM occurrence", names.count("TERM") == 1)
        check(
            "ladder",
            f"n={n_bits}: unique deterministic order",
            len(set(names)) == len(names) and names == expected_occurrence_names(n_bits),
        )
        check("ladder", f"n={n_bits}: accepts_any_dac", accepts_any_dac(block) == n_bits)

        second = r2r_ladder(n_bits, 10 * kOhm)
        check(
            "ladder",
            f"n={n_bits}: deterministic rebuild",
            second.occurrence_names == names and second.ports == dac,
        )

    invalid_widths: list[tuple[str, object]] = [
        ("zero", 0),
        ("negative", -1),
        ("bool True", True),
        ("bool False", False),
        ("float 8.0", 8.0),
        ("string '8'", "8"),
        ("int subclass", _MyInt(8)),
        ("int enum", _WidthEnum.EIGHT),
    ]
    for label, bad_width in invalid_widths:
        expect_error(
            "ladder",
            f"invalid n {label}",
            ValueError,
            lambda bad_width=bad_width: r2r_ladder(bad_width, 10 * kOhm),
            message_part="At least one bit is required",
        )


def check_alias_runtime() -> None:
    alias = PortVector[Port, Literal[8]]
    check("alias", "origin is PortVector", get_origin(alias) is PortVector)
    check("alias", "args are (Port, Literal[8])", get_args(alias) == (Port, Literal[8]))

    ports8 = ports_from([f"BIT_{i}" for i in range(8)])
    aliased = alias(width=8, ports=ports8)
    check("alias", "alias construction type", type(aliased) is PortVector)
    check("alias", "alias construction width/count", aliased.width == 8 and len(aliased.ports) == 8)
    check("alias", "frozen instance has no __orig_class__", getattr(aliased, "__orig_class__", None) is None)
    check("alias", "instance vars omit __orig_class__", "__orig_class__" not in vars(aliased))
    expect_error(
        "alias",
        "assigning __orig_class__ rejected",
        FrozenInstanceError,
        lambda: setattr(aliased, "__orig_class__", alias),
    )

    dac_alias = DACPorts[Literal[8]]
    aliased_dac = dac_alias(bits=aliased, out=Port("out"), gnd=Port("gnd"))
    check("alias", "DACPorts alias construction type", type(aliased_dac) is DACPorts)
    check(
        "alias",
        "frozen DACPorts instance has no __orig_class__",
        getattr(aliased_dac, "__orig_class__", None) is None,
    )

    # Runtime validation cannot inspect a generic alias's static type argument.
    ports7 = ports_from([f"BIT_{i}" for i in range(7)])
    alias_seven = PortVector[Port, Literal[8]](width=7, ports=ports7)
    check(
        "alias",
        "static alias argument is erased at runtime",
        alias_seven.width == 7 and len(alias_seven.ports) == 7,
    )
    expect_error(
        "alias",
        "alias does not bypass count validation",
        ValueError,
        lambda: PortVector[Port, Literal[8]](width=8, ports=ports7),
        message_part="Port-vector cardinality mismatch",
    )
    expect_error(
        "alias",
        "alias does not bypass width type validation",
        ValueError,
        lambda: PortVector[Port, Literal[8]](width=True, ports=ports8),
        message_part="Width must be a positive integer",
    )

    # Contrast: unfrozen generic instances do receive __orig_class__ after
    # construction (both explicit Generic and PEP 695 syntax on 3.14.10).
    T = TypeVar("T")

    class UnfrozenBox(Generic[T]):
        def __init__(self, value: T) -> None:
            self.value = value

    unfrozen_alias = UnfrozenBox[int]
    unfrozen = unfrozen_alias(1)
    check(
        "alias",
        "unfrozen Generic instance has __orig_class__",
        getattr(unfrozen, "__orig_class__", None) == unfrozen_alias,
    )

    class Pep695Box[T]:
        def __init__(self, value: T) -> None:
            self.value = value

    pep695_alias = Pep695Box[int]
    pep695 = pep695_alias(1)
    check(
        "alias",
        "unfrozen PEP 695 instance has __orig_class__",
        getattr(pep695, "__orig_class__", None) == pep695_alias,
    )


def main() -> None:
    check_environment()
    check_portvector()
    check_dacports()
    check_ladder()
    check_alias_runtime()

    counts = Counter(section for section, _label in RESULTS)
    print(f"T03 runtime probe on Python {sys.version.split()[0]}")
    for section in SECTIONS:
        print(f"  {section}: {counts[section]} checks passed")
    print(f"Total: {len(RESULTS)} checks passed")
    print("Alias behavior: frozen PortVector/DACPorts instances lack __orig_class__;")
    print("  unfrozen Generic/PEP 695 instances receive it after construction; runtime validation")
    print("  checks fields (width, ports) only and cannot inspect Literal[N] alias arguments.")
    print("Ladder formulas verified independently: n=1 -> 2, n=4 -> 8, n=8 -> 16 (2n) occurrences,")
    print("  n-1 horizontal R, n vertical 2R, 1 TERM, and BIT_0..BIT_{n-1} in order.")
    print("Rejected widths: bool, zero, negative, non-int, int subclasses; list/tuple subclass ports.")


if __name__ == "__main__":
    main()
