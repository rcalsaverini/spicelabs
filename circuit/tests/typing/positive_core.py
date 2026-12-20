"""Public generic structure, covariance and third-party inference (§§4–8, 15)."""

from dataclasses import dataclass
from typing import Literal, assert_type

from contract_helpers import (
    PoweredSignalSource,
    ThirdPartyPorts,
    VoltageRegulatorPorts,
    extract_ports,
    preserve_powered,
    requires_powered,
    requires_regulator,
    requires_resistance,
    requires_two_terminal_resistance,
)
from dimensional import Resistance, kOhm
from reference_circuits import DividerPorts, voltage_divider

from circuit import (
    Block,
    BlockBuilder,
    BlockInstance,
    Connectable,
    DACPorts,
    Definition,
    Net,
    NonPolarizedPorts,
    Port,
    PortVector,
    Reified,
    Resistor,
    ResistorSpec,
    TwoTerminalPorts,
)


@dataclass(frozen=True)
class ThirdPartyOccurrence:
    ports: ThirdPartyPorts


class ThirdPartyDefinition:
    """A structural definition, independent of the library's class hierarchy."""

    def __init__(self, result: ThirdPartyOccurrence) -> None:
        self.result = result

    def instantiate(self, name: str) -> ThirdPartyOccurrence:
        return self.result


def inference(b: BlockBuilder) -> None:
    spec = ResistorSpec(10 * kOhm)
    r = b.instantiate("R", spec)
    assert_type(r, Resistor)
    assert_type(r.definition, ResistorSpec)
    assert_type(r.name, str)
    assert_type(r.ports, NonPolarizedPorts)
    assert_type(r.ports.a, Port)
    assert_type(r.ports.b, Port)
    assert_type(r.ports.terminals, tuple[Port, Port])
    assert_type(extract_ports(r), NonPolarizedPorts)
    assert_type(requires_resistance(r), Resistance)
    assert_type(requires_two_terminal_resistance(r), Resistance)

    divider = voltage_divider(spec, spec)
    assert_type(divider, Block[DividerPorts])
    instance = b.instantiate("VD", divider)
    assert_type(instance, BlockInstance[DividerPorts])
    assert_type(instance.definition, Block[DividerPorts])
    assert_type(instance.ports, DividerPorts)
    assert_type(instance.ports.out, Port)
    assert_type(extract_ports(instance), DividerPorts)
    assert_type(preserve_powered(instance), Connectable[DividerPorts])
    requires_powered(instance)


def interface_preservation(
    b: BlockBuilder,
    definition: Definition[Connectable[ThirdPartyPorts]],
) -> None:
    occurrence = b.instantiate("X", definition)
    assert_type(occurrence, Connectable[ThirdPartyPorts])
    assert_type(occurrence.ports, ThirdPartyPorts)
    assert_type(occurrence.ports.monitor, Port)
    requires_powered(occurrence)


def third_party_definition(
    b: BlockBuilder,
    definition: ThirdPartyDefinition,
    regulator: Connectable[VoltageRegulatorPorts],
) -> None:
    occurrence = b.instantiate("X", definition)
    assert_type(occurrence, ThirdPartyOccurrence)
    assert_type(occurrence.ports, ThirdPartyPorts)
    requires_powered(occurrence)
    requires_powered(regulator)
    requires_regulator(regulator)


def build_interface(b: BlockBuilder) -> None:
    r = b.instantiate("R", ResistorSpec(10 * kOhm))
    power = b.net("power", r.ports.a)
    assert_type(power, Net)
    b.no_connect(r.ports.b)
    exported = b.expose(power)
    assert_type(exported, Port)
    interface = NonPolarizedPorts(a=exported, b=exported)
    assert_type(b.build(ports=interface), Block[NonPolarizedPorts])


# Function-parameter boundaries test declared covariance, independent of
# flow-sensitive narrowing of local annotations.
def connectable_covariance(value: Connectable[NonPolarizedPorts]) -> Connectable[TwoTerminalPorts]:
    return value


def definition_covariance(value: Definition[Resistor]) -> Definition[Connectable[TwoTerminalPorts]]:
    return value


def definition_axis(value: Resistor) -> Reified[object, NonPolarizedPorts]:
    return value


def interface_axis(value: Resistor) -> Reified[ResistorSpec, TwoTerminalPorts]:
    return value


def block_covariance(value: Block[DividerPorts]) -> Block[PoweredSignalSource]:
    return value


def block_occurrence_covariance(
    value: BlockInstance[DividerPorts],
) -> BlockInstance[PoweredSignalSource]:
    return value


def vector_covariance(
    value: PortVector[Port, Literal[8]],
) -> PortVector[object, int]:
    return value


def dac_covariance(value: DACPorts[Literal[8]]) -> DACPorts[int]:
    return value


def explicit_width(port: Port) -> DACPorts[Literal[8]]:
    bits = PortVector[Port, Literal[8]](width=8, ports=(port,) * 8)
    assert_type(bits.width, Literal[8])
    return DACPorts(bits=bits, out=port, gnd=port)


def generic_vector[N: int](width: N, ports: tuple[Port, ...]) -> PortVector[Port, N]:
    vector = PortVector(width=width, ports=ports)
    assert_type(vector, PortVector[Port, N])
    return vector


# A pair of TypeVar positions permits a common supertype; it cannot assert
# exact equality of runtime widths, which remains a runtime contract.
def same_width_argument[N: int](
    left: PortVector[Port, N], right: PortVector[Port, N],
) -> tuple[PortVector[Port, N], PortVector[Port, N]]:
    return left, right


def permitted_widening(
    four: PortVector[Port, Literal[4]],
    eight: PortVector[Port, Literal[8]],
) -> None:
    same_width_argument(four, eight)


# Python allows arbitrary D/P annotations and cannot enforce their dependent
# relationship. This annotation must be legal; construction is runtime-validated.
def independent_type_axes(value: Reified[ResistorSpec, ThirdPartyPorts]) -> Resistance:
    requires_powered(value)
    return requires_resistance(value)


def build_preserves_generic_interface[P](builder: BlockBuilder, ports: P) -> Block[P]:
    return builder.build(ports=ports)


def unknown_container_is_runtime_checked(b: BlockBuilder) -> None:
    # The build signature preserves arbitrary P; supported container shape and
    # export provenance are checked when a real block is finalized.
    assert_type(b.build(ports=object()), Block[object])
