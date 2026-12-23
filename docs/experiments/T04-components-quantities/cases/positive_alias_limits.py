"""Spec §15.2/§8.3 limits expressed as positive static typing facts.

Arbitrary inconsistent ``Reified[D, P]`` type expressions are expressible.
This file records what static consumers accept; runtime construction and
pairing rejection are exercised separately in ``runtime_probe.py``.
"""

from typing import assert_type

from dimensional import kOhm, nF

from prototype import (
    BJTPorts,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    FunctionalTimer555,
    NE555,
    NE555Functional,
    NE555Spec,
    PolarizedPorts,
    Port,
    Reified,
    ResistorSpec,
    instantiate_definition,
    requires_two_terminals,
)

type InconsistentPair = Reified[ResistorSpec, BJTPorts]
type ResistorWithPolarizedPorts = Reified[ResistorSpec, PolarizedPorts]


def inspect_inconsistent_pair(value: InconsistentPair) -> None:
    assert_type(value, InconsistentPair)
    assert_type(value.definition, ResistorSpec)
    assert_type(value.ports, BJTPorts)


def construct_inconsistent_pair_expression() -> InconsistentPair:
    # Statically expressible per §8.3; runtime construction must reject it.
    return Reified(
        "Q1",
        ResistorSpec(10 * kOhm),
        BJTPorts(Port(), Port(), Port()),
    )


def structural_consumer_trusts_inconsistent_pair(
    value: ResistorWithPolarizedPorts,
) -> None:
    assert_type(requires_two_terminals(value), tuple[Port, Port])


def generic_definition_inference() -> None:
    ceramic = instantiate_definition("C1", CeramicCapacitorSpec(100 * nF))
    ic_timer = instantiate_definition("U1", NE555Spec())
    functional_timer = instantiate_definition("U2", NE555Functional())
    assert_type(ceramic, CeramicCapacitor)
    assert_type(ic_timer, NE555)
    assert_type(functional_timer, FunctionalTimer555)
    assert_type(instantiate_definition("C2", CeramicCapacitorSpec(1 * nF)), CeramicCapacitor)
