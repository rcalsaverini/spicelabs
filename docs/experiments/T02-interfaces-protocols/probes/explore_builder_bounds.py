"""Exploration: Connectable[object], AnyConnectable and coupled-protocol bounds."""

from typing import assert_type

from prototype import (
    BlockBuilder,
    CoupledDefinition,
    Reified,
    Resistor,
    ResistorSpec,
    ThirdPartyOccurrence,
    ThirdPartySpec,
    instantiate_coupled,
    make_instance,
    make_instance_any,
    requires_polarized_coupled,
    requires_third_party_coupled,
)


def coupled_bound[D, P](definition: CoupledDefinition[D, P]) -> Reified[D, P]:
    return definition.instantiate("X")


def positive_bounds() -> None:
    via_covariant = make_instance("X1", ThirdPartySpec())
    via_any = make_instance_any("X1", ThirdPartySpec())
    via_builder_any = BlockBuilder().instantiate_any("X1", ThirdPartySpec())
    assert_type(via_covariant, ThirdPartyOccurrence)
    assert_type(via_any, ThirdPartyOccurrence)
    assert_type(via_builder_any, ThirdPartyOccurrence)

    coupled_resistor = instantiate_coupled(ResistorSpec(10_000.0))
    assert_type(coupled_resistor, Resistor)
    coupled_third_party = instantiate_coupled(ThirdPartySpec())
    assert_type(coupled_third_party, ThirdPartyOccurrence)
    requires_third_party_coupled(ThirdPartySpec())


def negative_coupled_calls() -> None:
    requires_third_party_coupled(ResistorSpec(10_000.0))
    requires_polarized_coupled(ResistorSpec(10_000.0))
