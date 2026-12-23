"""A required subclass field cannot follow the base's optional fields."""

from dataclasses import dataclass

from prototype import CapacitorSpec


@dataclass(frozen=True, slots=True)
class RequiredMaterialCapacitorSpec(CapacitorSpec):
    material: str  # expect-error
