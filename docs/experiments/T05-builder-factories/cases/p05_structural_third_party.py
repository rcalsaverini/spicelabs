from dataclasses import dataclass
from typing import assert_type

from dimensional import kOhm

from t05_dsl import (
    BlockBuilder,
    BlockInstance,
    Connectable,
    Definition,
    DividerPorts,
    Port,
    PoweredSignalSource,
    ResistorSpec,
    VoltageRegulatorPorts,
    extract_ports,
    requires_powered,
    requires_regulator,
    voltage_divider,
)


@dataclass(frozen=True)
class SupplyPorts:
    vin: Port
    out: Port
    gnd: Port


class SupplySource:
    def __init__(self, ports: SupplyPorts) -> None:
        self._ports = ports

    @property
    def ports(self) -> SupplyPorts:
        return self._ports


class SupplySourceSpec:
    def instantiate(self, name: str) -> SupplySource:
        return SupplySource(SupplyPorts(Port("vin"), Port("out"), Port("gnd")))


class ExternalRegulator:
    def __init__(self, ports: VoltageRegulatorPorts) -> None:
        self._ports = ports

    @property
    def ports(self) -> VoltageRegulatorPorts:
        return self._ports


def requires_powered_source(value: Connectable[PoweredSignalSource]) -> None:
    assert_type(value.ports.vin, Port)
    assert_type(value.ports.out, Port)
    assert_type(value.ports.gnd, Port)


def structural_source(b: BlockBuilder) -> None:
    source = SupplySource(SupplyPorts(Port("vin"), Port("out"), Port("gnd")))
    requires_powered(source)
    requires_powered_source(source)
    assert_type(extract_ports(source), SupplyPorts)

    regulator = ExternalRegulator(
        VoltageRegulatorPorts(Port("vin"), Port("out"), Port("gnd"))
    )
    requires_powered(regulator)
    requires_powered_source(regulator)
    requires_regulator(regulator)
    assert_type(extract_ports(regulator), VoltageRegulatorPorts)

    divider = voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))
    divider_occurrence = b.instantiate("VD", divider)
    assert_type(divider_occurrence, BlockInstance[DividerPorts])
    requires_powered(divider_occurrence)
    requires_powered_source(divider_occurrence)


def power_source_consumer(
    source: Definition[Connectable[PoweredSignalSource]], b: BlockBuilder
) -> PoweredSignalSource:
    occurrence = b.instantiate("SRC", source)
    assert_type(occurrence, Connectable[PoweredSignalSource])
    assert_type(occurrence.ports, PoweredSignalSource)
    assert_type(occurrence.ports.vin, Port)
    return occurrence.ports


def external_definition(b: BlockBuilder) -> None:
    definition = SupplySourceSpec()
    occurrence = b.instantiate("SRC", definition)
    assert_type(occurrence, SupplySource)
    assert_type(occurrence.ports, SupplyPorts)

    erased = power_source_consumer(definition, b)
    assert_type(erased, PoweredSignalSource)

    divider = voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm))
    block_erased = power_source_consumer(divider, b)
    assert_type(block_erased, PoweredSignalSource)
