from typing import assert_type

from prototype import (
    BlockBuilder,
    Connectable,
    DividerPorts,
    ErasedThirdPartyDefinition,
    MutableThirdPartyPorts,
    NonPolarizedPorts,
    PoweredOccurrence,
    PoweredSpec,
    Port,
    PropertyOnlyPorts,
    Reified,
    Resistor,
    ResistorSpec,
    SignalSourcePorts,
    SpecializedThirdPartyOccurrence,
    SpecializedThirdPartyPorts,
    SpecializedThirdPartySpec,
    ThirdPartyOccurrence,
    ThirdPartyPorts,
    ThirdPartySpec,
    VoltageRegulatorPorts,
    accept_explicit_connectable,
    accept_specialized_connectable,
    extract_ports,
    make_instance,
    make_instance_any,
    require_and_return,
    requires_mutable_powered,
    requires_powered,
    requires_powered_erased,
)


def positive_powered() -> None:
    powered = make_instance("P1", PoweredSpec())
    assert_type(powered, PoweredOccurrence)
    requires_powered(powered)
    requires_powered_erased(powered)
    assert_type(extract_ports(powered), SignalSourcePorts)
    assert_type(powered.ports.vin, Port)


def positive_third_party() -> None:
    third_party = make_instance("X1", ThirdPartySpec())
    assert_type(third_party, ThirdPartyOccurrence)
    assert_type(extract_ports(third_party), ThirdPartyPorts)
    assert_type(require_and_return(third_party), Connectable[ThirdPartyPorts])
    requires_powered(third_party)
    requires_powered_erased(third_party)


def positive_structural_interfaces(
    divider: Connectable[DividerPorts],
    regulator: Connectable[VoltageRegulatorPorts],
    signal: Connectable[SignalSourcePorts],
    third_party: Connectable[ThirdPartyPorts],
) -> None:
    requires_powered(divider)
    requires_powered(regulator)
    requires_powered(signal)
    requires_powered(third_party)
    requires_powered_erased(divider)
    requires_powered_erased(regulator)
    requires_powered_erased(third_party)
    assert_type(extract_ports(divider), DividerPorts)
    assert_type(require_and_return(divider), Connectable[DividerPorts])
    assert_type(require_and_return(third_party), Connectable[ThirdPartyPorts])


def positive_specialized_third_party() -> None:
    special = make_instance("S1", SpecializedThirdPartySpec())
    assert_type(special, SpecializedThirdPartyOccurrence)
    assert_type(extract_ports(special), SpecializedThirdPartyPorts)
    requires_powered(special)
    requires_powered_erased(special)
    assert_type(
        require_and_return(special), Connectable[SpecializedThirdPartyPorts]
    )
    accept_explicit_connectable(special)
    accept_specialized_connectable(special)


def positive_builder_bound() -> None:
    builder = BlockBuilder()
    third_party = builder.instantiate("X1", ThirdPartySpec())
    assert_type(third_party, ThirdPartyOccurrence)
    requires_powered(third_party)
    assert_type(extract_ports(third_party), ThirdPartyPorts)


def positive_erased_definition() -> None:
    built = make_instance("X2", ErasedThirdPartyDefinition())
    assert_type(built, Connectable[ThirdPartyPorts])
    assert_type(extract_ports(built), ThirdPartyPorts)
    requires_powered(built)
    requires_powered_erased(built)

    untyped = BlockBuilder().instantiate("X3", ErasedThirdPartyDefinition())
    assert_type(untyped, Connectable[ThirdPartyPorts])
    requires_powered(untyped)


def positive_any_bound() -> None:
    third_party = make_instance_any("X1", ThirdPartySpec())
    assert_type(third_party, ThirdPartyOccurrence)
    requires_powered(third_party)

    resistor = BlockBuilder().instantiate_any("R1", ResistorSpec(10_000.0))
    assert_type(resistor, Resistor)
    assert_type(extract_ports(resistor), NonPolarizedPorts)


def positive_mutable_implementation(
    value: Reified[ThirdPartySpec, MutableThirdPartyPorts],
) -> None:
    requires_powered(value)
    requires_powered_erased(value)
    requires_mutable_powered(value.ports)
    assert_type(extract_ports(value), MutableThirdPartyPorts)


def positive_property_implementation(
    value: Reified[ThirdPartySpec, PropertyOnlyPorts],
) -> None:
    requires_powered(value)
    requires_powered_erased(value)
    assert_type(extract_ports(value), PropertyOnlyPorts)
