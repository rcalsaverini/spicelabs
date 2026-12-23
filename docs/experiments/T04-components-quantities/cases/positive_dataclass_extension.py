"""Positive dataclass extension with a required keyword-only subclass field."""

from dataclasses import dataclass, field
from typing import assert_type

from dimensional import Capacitance, V, nF

from prototype import CeramicCapacitor, CeramicCapacitorSpec


@dataclass(frozen=True, slots=True)
class MaterialCeramicCapacitorSpec(CeramicCapacitorSpec):
    material: str = field(kw_only=True)


def extension_forms() -> None:
    spec = MaterialCeramicCapacitorSpec(
        100 * nF, rated_voltage=50 * V, tolerance=0.05, material="C0G"
    )
    assert_type(spec, MaterialCeramicCapacitorSpec)
    assert_type(spec.material, str)
    assert_type(spec.capacitance, Capacitance)
    assert_type(spec.dielectric, str | None)

    positional_base = MaterialCeramicCapacitorSpec(
        100 * nF, 50 * V, 0.05, "C0G", material="X7R"
    )
    assert_type(positional_base, MaterialCeramicCapacitorSpec)
    assert_type(positional_base.material, str)

    occurrence = spec.instantiate("C1")
    assert_type(occurrence, CeramicCapacitor)
