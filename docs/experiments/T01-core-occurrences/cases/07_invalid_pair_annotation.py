"""An inconsistent D/P pair is expressible as a type annotation.

Ordinary Python typing has no dependent-type relationship between a
definition type and its interface type, so no checker rejects this annotation
without a plugin.  The runtime pairing check is exercised in runtime_probe.py,
and n11_inconsistent_pair_not_exact_alias.py shows that the pair is not
accepted where the exact Resistor alias is required.
"""

from typing import assert_type

from t01_model import BJTPorts, Reified, ResistorSpec


type InconsistentPair = Reified[ResistorSpec, BJTPorts]


def inspect_inconsistent_pair(value: InconsistentPair) -> None:
    assert_type(value, Reified[ResistorSpec, BJTPorts])
    assert_type(value.definition, ResistorSpec)
    assert_type(value.ports, BJTPorts)
