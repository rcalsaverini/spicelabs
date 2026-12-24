"""Lower circuit connectivity and an explicit bench into a deterministic SPICE deck."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import exp, floor, log, log10
from types import MappingProxyType

from circuit import (
    Address,
    BipolarElectrolyticCapacitorSpec,
    Block,
    BlockInstance,
    CeramicCapacitorSpec,
    FilmCapacitorSpec,
    InductorSpec,
    Port,
    Reified,
    ResistorSpec,
)

from .model import (
    AcSpacing,
    AcSweep,
    AcVoltage,
    Analysis,
    Bench,
    DcVoltage,
    InvalidSimulationRequest,
    OperatingPoint,
    Probe,
    Source,
    SourceCurrent,
    StepVoltage,
    Transient,
    UnsupportedComponent,
    VoltageProbe,
)

type OccurrencePath = tuple[str, ...]
type TerminalAddress = tuple[OccurrencePath, Address]


@dataclass(frozen=True, slots=True)
class VoltageNodes:
    positive: str
    negative: str


@dataclass(frozen=True, slots=True)
class BranchCurrent:
    element: str


@dataclass(frozen=True, slots=True)
class CompiledNetlist:
    text: str
    analysis: Analysis
    nodes: Mapping[TerminalAddress, str]
    elements: Mapping[OccurrencePath, str]
    sources: Mapping[str, str]
    probes: Mapping[str, VoltageNodes | BranchCurrent]


class _Connectivity:
    def __init__(self) -> None:
        self.parents: dict[Port, Port] = {}

    def find(self, port: Port) -> Port:
        while self.parents[port] is not port:
            self.parents[port] = self.parents[self.parents[port]]
            port = self.parents[port]
        return port

    def join(self, left: Port, right: Port) -> None:
        self.parents[self.find(right)] = self.find(left)


def _lower(
    root: BlockInstance[object], reference: Port
) -> tuple[dict[Port, str], dict[TerminalAddress, str], list[Reified[object, object]]]:
    connectivity = _Connectivity()
    ports: dict[TerminalAddress, Port] = {}
    primitives: list[Reified[object, object]] = []
    pending: list[Reified[object, object]] = [root]
    while pending:
        occurrence = pending.pop()
        for path, port in occurrence.local_ports:
            ports[(occurrence.path, path)] = port
            connectivity.parents.setdefault(port, port)
        if isinstance(occurrence.definition, Block):
            for child in occurrence.children:
                for _, port in child.local_ports:
                    connectivity.parents.setdefault(port, port)
            local_nets = {net.name: net.endpoints[0] for net in occurrence.nets}
            for net in occurrence.nets:
                for port in net.endpoints[1:]:
                    connectivity.join(net.endpoints[0], port)
            for path, net_name in occurrence.port_bindings:
                connectivity.join(ports[(occurrence.path, path)], local_nets[net_name])
            pending.extend(reversed(occurrence.children))
        else:
            primitives.append(occurrence)
    names = {connectivity.find(reference): "0"}
    by_port = {}
    for port in ports.values():
        representative = connectivity.find(port)
        if representative not in names:
            names[representative] = f"n{len(names)}"
        by_port[port] = names[representative]
    return by_port, {key: by_port[port] for key, port in ports.items()}, primitives


def _primitive(occurrence: Reified[object, object]) -> tuple[str, float]:
    definition = occurrence.definition
    if isinstance(definition, ResistorSpec):
        return "r", definition.resistance.value
    if isinstance(definition, InductorSpec):
        return "l", definition.inductance.value
    if isinstance(
        definition, (CeramicCapacitorSpec, FilmCapacitorSpec, BipolarElectrolyticCapacitorSpec)
    ):
        return "c", definition.capacitance.value
    raise UnsupportedComponent(occurrence.path, definition)


def _source_spec(source: Source, analysis: Analysis) -> str:
    if isinstance(source, DcVoltage):
        return f"dc {source.voltage.value:.17g}"
    if isinstance(source, AcVoltage) and isinstance(analysis, AcSweep):
        return (
            f"dc {source.dc.value:.17g} ac {source.magnitude.value:.17g} "
            f"{source.phase_degrees:.17g}"
        )
    if isinstance(source, StepVoltage) and isinstance(analysis, Transient):
        delay, rise = source.delay.value, source.rise.value
        low, high = source.low.value, source.high.value
        before_step = f"0 {low:.17g} {delay:.17g} {low:.17g}" if delay else f"0 {low:.17g}"
        return f"pwl({before_step} {delay + rise:.17g} {high:.17g})"
    raise InvalidSimulationRequest(
        f"Source {source.name!r} is incompatible with {type(analysis).__name__}"
    )


def _unique_name(name: str, existing: Mapping[str, object], kind: str) -> None:
    if not isinstance(name, str) or not name.strip() or name in existing:
        raise InvalidSimulationRequest(f"Empty or duplicate {kind} label {name!r}")


def decade_steps(sweep: AcSweep) -> int:
    intervals = sweep.points * (log10(sweep.stop.value) - log10(sweep.start.value))
    return floor(intervals + 1e-9)


def _analysis_command(analysis: Analysis) -> str:
    if isinstance(analysis, OperatingPoint):
        return "op"
    if isinstance(analysis, Transient):
        return (
            f"tran {analysis.step.value:.17g} {analysis.stop.value:.17g} "
            f"0 {analysis.max_step.value:.17g}"
        )
    start, stop = analysis.start.value, analysis.stop.value
    if analysis.spacing is AcSpacing.DECADE:
        intervals = decade_steps(analysis)
        if not intervals:
            return f"ac lin 1 {start:.17g} {start:.17g}"
        # Some ngspice versions redistribute decade points to reach the supplied stop.
        # Request a stop on the specified grid so both conventions agree.
        stop = exp(log(start) + intervals / analysis.points * log(10))
    return f"ac {analysis.spacing.value} {analysis.points} {start:.17g} {stop:.17g}"


def compile_netlist(
    circuit: BlockInstance[object], *, bench: Bench, analysis: Analysis, probes: tuple[Probe, ...]
) -> CompiledNetlist:
    """Compile a materialized circuit without invoking ngspice."""
    if not isinstance(circuit, Reified) or not isinstance(circuit.definition, Block):
        raise InvalidSimulationRequest("Expected a materialized circuit block")
    if not isinstance(analysis, (OperatingPoint, AcSweep, Transient)):
        raise InvalidSimulationRequest(f"Unsupported analysis {analysis!r}")
    root_ports = {port for _, port in circuit.local_ports}
    if bench.reference not in root_ports:
        raise InvalidSimulationRequest("The reference must be a public port of this root instance")
    nodes_by_port, nodes, primitives = _lower(circuit, bench.reference)
    lines = ["Spicelab simulation"]
    elements: dict[OccurrencePath, str] = {}
    for index, occurrence in enumerate(primitives, start=1):
        prefix, value = _primitive(occurrence)
        terminals = dict(occurrence.local_ports)
        positive, negative = (nodes_by_port[terminals[(side,)]] for side in ("a", "b"))
        name = f"{prefix}{index}"
        lines.append(f"{name} {positive} {negative} {value:.17g}")
        elements[occurrence.path] = name

    sources: dict[str, str] = {}
    for index, source in enumerate(bench.sources, start=1):
        if not isinstance(source, (DcVoltage, AcVoltage, StepVoltage)):
            raise InvalidSimulationRequest(f"Unsupported bench source {source!r}")
        _unique_name(source.name, sources, "source")
        if source.positive not in root_ports or source.negative not in root_ports:
            raise InvalidSimulationRequest(
                f"Source {source.name!r} must attach to root public ports"
            )
        positive, negative = nodes_by_port[source.positive], nodes_by_port[source.negative]
        if positive == negative:
            raise InvalidSimulationRequest(
                f"Source {source.name!r} attaches to the same node twice"
            )
        name = f"v{index}"
        lines.append(f"{name} {positive} {negative} {_source_spec(source, analysis)}")
        sources[source.name] = name

    compiled_probes: dict[str, VoltageNodes | BranchCurrent] = {}
    if not probes:
        raise InvalidSimulationRequest("At least one probe is required")
    for probe in probes:
        if not isinstance(probe, (VoltageProbe, SourceCurrent)):
            raise InvalidSimulationRequest(f"Unsupported probe {probe!r}")
        _unique_name(probe.name, compiled_probes, "probe")
        if isinstance(probe, SourceCurrent):
            if probe.source not in sources:
                raise InvalidSimulationRequest(
                    f"Unknown source {probe.source!r} for probe {probe.name!r}"
                )
            compiled_probes[probe.name] = BranchCurrent(sources[probe.source])
        else:
            negative_port = bench.reference if probe.negative is None else probe.negative
            if probe.positive not in nodes_by_port or negative_port not in nodes_by_port:
                raise InvalidSimulationRequest(f"Probe {probe.name!r} references a foreign port")
            compiled_probes[probe.name] = VoltageNodes(
                nodes_by_port[probe.positive], nodes_by_port[negative_port]
            )
    lines.extend(
        (
            ".control",
            "set filetype=ascii",
            _analysis_command(analysis),
            "write result.raw all",
            "quit",
            ".endc",
            ".end",
            "",
        )
    )
    return CompiledNetlist(
        "\n".join(lines),
        analysis,
        MappingProxyType(nodes),
        MappingProxyType(elements),
        MappingProxyType(sources),
        MappingProxyType(compiled_probes),
    )
