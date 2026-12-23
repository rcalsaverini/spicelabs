"""Executable reference declarations from DSL specification §§7, 10–11, 14.

These are circuit authoring fixtures. All construction, quantities, identity,
binding and validation mechanisms are supplied by the production public
circuit API; this module contains no implementation of the DSL itself.
The reference circuits establish topology, not electrical performance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, overload

from dimensional import Resistance, kOhm

from circuit import (
    Block,
    BlockBuilder,
    BufferDef,
    BufferPorts,
    ComparatorDef,
    ComparatorPorts,
    ControlledSinkDef,
    ControlledSinkPorts,
    ControlledSinkSpec,
    DACPorts,
    DiodeSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    IncandescentLampSpec,
    InductorSpec,
    Net,
    NonPolarizedCapacitorDef,
    NPNTransistorSpec,
    OpAmpDef,
    OpAmpPorts,
    OutputBufferSpec,
    PolarizedCapacitorDef,
    Port,
    PortVector,
    ResistorSpec,
    Timer555Def,
    Timer555Ports,
    TimerLatchDef,
    TimerLatchPorts,
    TimerLatchSpec,
)


@dataclass(frozen=True, slots=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class FilterPorts:
    vin: Port
    out: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class BridgePorts:
    excitation_positive: Port
    excitation_negative: Port
    sense_positive: Port
    sense_negative: Port


@dataclass(frozen=True, slots=True)
class RectifierPorts:
    ac1: Port
    ac2: Port
    dc_positive: Port
    dc_negative: Port


@dataclass(frozen=True, slots=True)
class AmplifierPorts:
    vin: Port
    out: Port
    vcc: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class DualSupplyOscillatorPorts:
    vplus: Port
    vminus: Port
    ref: Port
    out: Port


@dataclass(frozen=True, slots=True)
class ChargePumpPorts:
    vin: Port
    clock: Port
    out: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class AstablePorts:
    vcc: Port
    gnd: Port
    out: Port


@dataclass(frozen=True, slots=True)
class PassThroughPorts:
    vin: Port
    vout: Port
    gnd: Port


@dataclass(frozen=True, slots=True)
class VoltageRegulatorPorts:
    vin: Port
    out: Port
    gnd: Port


def voltage_divider(top: ResistorSpec, bottom: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", top)
        r2 = b.instantiate("R2", bottom)

        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)

        return b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def rc_lowpass(
    resistor: ResistorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> Block[FilterPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", resistor)
        c1 = b.instantiate("C1", capacitor)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, c1.ports.a)
        gnd = b.net("gnd", c1.ports.b)
        return b.build(
            ports=FilterPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def rlc_lowpass(
    resistor: ResistorSpec,
    inductor: InductorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> Block[FilterPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", resistor)
        l1 = b.instantiate("L1", inductor)
        c1 = b.instantiate("C1", capacitor)
        vin = b.net("vin", r1.ports.a)
        b.net("rl_junction", r1.ports.b, l1.ports.a)
        out = b.net("out", l1.ports.b, c1.ports.a)
        gnd = b.net("gnd", c1.ports.b)
        return b.build(
            ports=FilterPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def wheatstone_bridge(
    r1: ResistorSpec,
    r2: ResistorSpec,
    r3: ResistorSpec,
    r4: ResistorSpec,
) -> Block[BridgePorts]:
    with BlockBuilder() as b:
        left = b.instantiate("LEFT", voltage_divider(r1, r2))
        right = b.instantiate("RIGHT", voltage_divider(r3, r4))
        ep = b.net("exc_positive", left.ports.vin, right.ports.vin)
        en = b.net("exc_negative", left.ports.gnd, right.ports.gnd)
        sp = b.net("sense_positive", left.ports.out)
        sn = b.net("sense_negative", right.ports.out)
        return b.build(
            ports=BridgePorts(
                excitation_positive=b.expose(ep),
                excitation_negative=b.expose(en),
                sense_positive=b.expose(sp),
                sense_negative=b.expose(sn),
            )
        )


def half_wave_rectifier(
    diode: DiodeSpec,
    reservoir: PolarizedCapacitorDef,
    load: ResistorSpec,
) -> Block[RectifierPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        c1 = b.instantiate("C1", reservoir)
        rl = b.instantiate("RL", load)
        ac1 = b.net("ac1", d1.ports.anode)
        p = b.net("positive", d1.ports.cathode, c1.ports.positive, rl.ports.a)
        n = b.net("negative", c1.ports.negative, rl.ports.b)
        return b.build(
            ports=RectifierPorts(
                ac1=b.expose(ac1),
                ac2=b.expose(n),
                dc_positive=b.expose(p),
                dc_negative=b.expose(n),
            )
        )


def full_wave_rectifier(
    diode: DiodeSpec,
    reservoir: PolarizedCapacitorDef,
    load: ResistorSpec,
) -> Block[RectifierPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        d2 = b.instantiate("D2", diode)
        d3 = b.instantiate("D3", diode)
        d4 = b.instantiate("D4", diode)
        c1 = b.instantiate("C1", reservoir)
        rl = b.instantiate("RL", load)

        ac1 = b.net("ac1", d1.ports.anode, d3.ports.cathode)
        ac2 = b.net("ac2", d2.ports.anode, d4.ports.cathode)
        p = b.net(
            "positive",
            d1.ports.cathode,
            d2.ports.cathode,
            c1.ports.positive,
            rl.ports.a,
        )
        n = b.net(
            "negative",
            d3.ports.anode,
            d4.ports.anode,
            c1.ports.negative,
            rl.ports.b,
        )
        return b.build(
            ports=RectifierPorts(
                ac1=b.expose(ac1),
                ac2=b.expose(ac2),
                dc_positive=b.expose(p),
                dc_negative=b.expose(n),
            )
        )


def common_emitter(
    transistor: NPNTransistorSpec,
    bias_top: ResistorSpec,
    bias_bottom: ResistorSpec,
    collector: ResistorSpec,
    emitter: ResistorSpec,
    input_cap: NonPolarizedCapacitorDef,
    output_cap: NonPolarizedCapacitorDef,
) -> Block[AmplifierPorts]:
    with BlockBuilder() as b:
        bias = b.instantiate("BIAS", voltage_divider(bias_top, bias_bottom))
        q1 = b.instantiate("Q1", transistor)
        rc = b.instantiate("RC", collector)
        re = b.instantiate("RE", emitter)
        cin = b.instantiate("CIN", input_cap)
        cout = b.instantiate("COUT", output_cap)

        vcc = b.net("vcc", bias.ports.vin, rc.ports.a)
        gnd = b.net("gnd", bias.ports.gnd, re.ports.b)
        b.net("base", bias.ports.out, q1.ports.base, cin.ports.b)
        b.net("collector", rc.ports.b, q1.ports.collector, cout.ports.a)
        b.net("emitter", q1.ports.emitter, re.ports.a)
        vin = b.net("vin", cin.ports.a)
        out = b.net("out", cout.ports.b)

        return b.build(
            ports=AmplifierPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
            )
        )


def wien_bridge_oscillator(
    opamp: OpAmpDef,
    frequency_resistor: ResistorSpec,
    frequency_capacitor: NonPolarizedCapacitorDef,
    feedback_resistor: ResistorSpec,
    lamp: IncandescentLampSpec,
) -> Block[DualSupplyOscillatorPorts]:
    with BlockBuilder() as b:
        u1 = b.instantiate("U1", opamp)
        rs = b.instantiate("RS", frequency_resistor)
        cs = b.instantiate("CS", frequency_capacitor)
        rp = b.instantiate("RP", frequency_resistor)
        cp = b.instantiate("CP", frequency_capacitor)
        rf = b.instantiate("RF", feedback_resistor)
        rg = b.instantiate("LAMP", lamp)

        out = b.net("out", u1.ports.out, rs.ports.a, rf.ports.a)
        b.net("series_rc", rs.ports.b, cs.ports.a)
        b.net(
            "positive_feedback",
            cs.ports.b,
            rp.ports.a,
            cp.ports.a,
            u1.ports.non_inverting,
        )
        b.net("negative_feedback", rf.ports.b, rg.ports.a, u1.ports.inverting)
        ref = b.net("ref", rp.ports.b, cp.ports.b, rg.ports.b)
        vplus = b.net("vplus", u1.ports.vplus)
        vminus = b.net("vminus", u1.ports.vminus)

        return b.build(
            ports=DualSupplyOscillatorPorts(
                vplus=b.expose(vplus),
                vminus=b.expose(vminus),
                ref=b.expose(ref),
                out=b.expose(out),
            )
        )


def r2r_ladder_generic[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    if type(n_bits) is not int or n_bits < 1:
        raise ValueError("At least one bit is required")
    r = ResistorSpec(resistance)
    r2 = ResistorSpec(2 * resistance)

    with BlockBuilder() as b:
        horizontal = [b.instantiate(f"R_{i}", r) for i in range(n_bits - 1)]
        vertical = [b.instantiate(f"2R_{i}", r2) for i in range(n_bits)]
        termination = b.instantiate("TERM", r2)

        ladder_nets: list[Net] = []
        for i in range(n_bits):
            endpoints = [vertical[i].ports.a]

            if i > 0:
                endpoints.append(horizontal[i - 1].ports.b)
            if i < n_bits - 1:
                endpoints.append(horizontal[i].ports.a)
            if i == n_bits - 1:
                endpoints.append(termination.ports.a)

            ladder_nets.append(b.net(f"LADDER_{i}", *endpoints))

        bit_nets = [b.net(f"BIT_{i}", branch.ports.b) for i, branch in enumerate(vertical)]
        gnd = b.net("gnd", termination.ports.b)

        bits = PortVector(
            width=n_bits,
            ports=tuple(b.expose(net) for net in bit_nets),
        )
        ports: DACPorts[N] = DACPorts(
            bits=bits,
            out=b.expose(ladder_nets[0]),
            gnd=b.expose(gnd),
        )
        return b.build(ports=ports)


# The finite literal overloads are supported by the pinned checkers.
# Other widths retain the generic fallback and runtime cardinality validation.
@overload
def r2r_ladder(n_bits: Literal[1], resistance: Resistance) -> Block[DACPorts[Literal[1]]]: ...


@overload
def r2r_ladder(n_bits: Literal[4], resistance: Resistance) -> Block[DACPorts[Literal[4]]]: ...


@overload
def r2r_ladder(n_bits: Literal[8], resistance: Resistance) -> Block[DACPorts[Literal[8]]]: ...


@overload
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]: ...


def r2r_ladder(n_bits: int, resistance: Resistance) -> Block[DACPorts[int]]:
    return r2r_ladder_generic(n_bits, resistance)


def voltage_doubler(
    diode: DiodeSpec,
    flying_cap: NonPolarizedCapacitorDef,
    reservoir: PolarizedCapacitorDef,
) -> Block[ChargePumpPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        d2 = b.instantiate("D2", diode)
        cf = b.instantiate("CFLY", flying_cap)
        co = b.instantiate("COUT", reservoir)

        vin = b.net("vin", d1.ports.anode)
        b.net("pump", d1.ports.cathode, d2.ports.anode, cf.ports.a)
        clock = b.net("clock", cf.ports.b)
        out = b.net("out", d2.ports.cathode, co.ports.positive)
        gnd = b.net("gnd", co.ports.negative)

        return b.build(
            ports=ChargePumpPorts(
                vin=b.expose(vin),
                clock=b.expose(clock),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


def ne555_functional() -> Block[Timer555Ports]:
    return ne555_functional_from(
        IdealComparatorSpec(),
        IdealComparatorSpec(),
        TimerLatchSpec(),
        OutputBufferSpec(),
        ControlledSinkSpec(),
    )


def timer555_astable(
    timer: Timer555Def,
    ra: ResistorSpec,
    rb: ResistorSpec,
    timing_cap: PolarizedCapacitorDef,
    control_cap: NonPolarizedCapacitorDef,
) -> Block[AstablePorts]:
    with BlockBuilder() as b:
        u1 = b.instantiate("U1", timer)
        r1 = b.instantiate("RA", ra)
        r2 = b.instantiate("RB", rb)
        ct = b.instantiate("CT", timing_cap)
        cc = b.instantiate("CC", control_cap)

        vcc = b.net("vcc", u1.ports.vcc, u1.ports.reset, r1.ports.a)
        b.net("discharge", u1.ports.discharge, r1.ports.b, r2.ports.a)
        b.net(
            "timing",
            r2.ports.b,
            ct.ports.positive,
            u1.ports.trigger,
            u1.ports.threshold,
        )
        b.net("control", u1.ports.control, cc.ports.a)
        gnd = b.net("gnd", u1.ports.gnd, ct.ports.negative, cc.ports.b)
        out = b.net("out", u1.ports.out)
        return b.build(
            ports=AstablePorts(
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
                out=b.expose(out),
            )
        )


def pass_through_decoupler(cap: NonPolarizedCapacitorDef) -> Block[PassThroughPorts]:
    with BlockBuilder() as b:
        c = b.instantiate("C1", cap)
        power = b.net("power", c.ports.a)
        ground = b.net("ground", c.ports.b)
        return b.build(
            ports=PassThroughPorts(
                vin=b.expose(power),
                vout=b.expose(power),
                gnd=b.expose(ground),
            )
        )


def divider_for_values(top: Resistance, bottom: Resistance) -> Block[DividerPorts]:
    return voltage_divider(ResistorSpec(top), ResistorSpec(bottom))


def cascaded_dividers(
    first: Block[DividerPorts],
    second: Block[DividerPorts],
) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        a = b.instantiate("A", first)
        c = b.instantiate("B", second)
        vin = b.net("vin", a.ports.vin)
        b.net("middle", a.ports.out, c.ports.vin)
        out = b.net("out", c.ports.out)
        gnd = b.net("gnd", a.ports.gnd, c.ports.gnd)
        return b.build(
            ports=DividerPorts(
                vin=b.expose(vin),
                out=b.expose(out),
                gnd=b.expose(gnd),
            )
        )


# ---------------------------------------------------------------------------
# T05 extension: factories parameterized by abstract primitive definitions
# ---------------------------------------------------------------------------


def ne555_functional_from(
    upper_def: ComparatorDef,
    lower_def: ComparatorDef,
    latch_def: TimerLatchDef,
    buffer_def: BufferDef,
    discharge_def: ControlledSinkDef,
) -> Block[Timer555Ports]:
    """§14.11 topology with comparator/latch/buffer/sink definitions injected.

    Recommended experiment for the §14.11 contract that replacement comparator,
    latch, buffer or sink definitions be usable through compatible interfaces.
    """

    reference_r = ResistorSpec(5 * kOhm)

    with BlockBuilder() as b:
        r1 = b.instantiate("R1", reference_r)
        r2 = b.instantiate("R2", reference_r)
        r3 = b.instantiate("R3", reference_r)

        upper = b.instantiate("UPPER", upper_def)
        lower = b.instantiate("LOWER", lower_def)
        latch = b.instantiate("LATCH", latch_def)
        buffer = b.instantiate("BUFFER", buffer_def)
        discharge = b.instantiate("DISCHARGE", discharge_def)

        vcc = b.net(
            "vcc",
            r1.ports.a,
            upper.ports.vcc,
            lower.ports.vcc,
            latch.ports.vcc,
            buffer.ports.vcc,
        )
        gnd = b.net(
            "gnd",
            r3.ports.b,
            upper.ports.gnd,
            lower.ports.gnd,
            latch.ports.gnd,
            buffer.ports.gnd,
            discharge.ports.gnd,
        )

        control = b.net(
            "reference_upper",
            r1.ports.b,
            r2.ports.a,
            upper.ports.inverting,
        )
        b.net(
            "reference_lower",
            r2.ports.b,
            r3.ports.a,
            lower.ports.non_inverting,
        )

        threshold = b.net("threshold", upper.ports.non_inverting)
        trigger = b.net("trigger", lower.ports.inverting)

        b.net("threshold_reset", upper.ports.out, latch.ports.threshold_reset)
        b.net("trigger_set", lower.ports.out, latch.ports.trigger_set)
        reset = b.net("reset", latch.ports.reset_n)

        b.net("output_state", latch.ports.q, buffer.ports.inp)
        b.net("discharge_state", latch.ports.qbar, discharge.ports.control)
        out = b.net("out", buffer.ports.out)
        disch = b.net("discharge", discharge.ports.drain)

        return b.build(
            ports=Timer555Ports(
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
                trigger=b.expose(trigger),
                threshold=b.expose(threshold),
                reset=b.expose(reset),
                control=b.expose(control),
                discharge=b.expose(disch),
                out=b.expose(out),
            )
        )


def comparator_block() -> Block[ComparatorPorts]:
    with BlockBuilder() as b:
        inner = b.instantiate("CMP", IdealComparatorSpec())
        non_inverting = b.net("non_inverting", inner.ports.non_inverting)
        inverting = b.net("inverting", inner.ports.inverting)
        out = b.net("out", inner.ports.out)
        vcc = b.net("vcc", inner.ports.vcc)
        gnd = b.net("gnd", inner.ports.gnd)
        return b.build(
            ports=ComparatorPorts(
                non_inverting=b.expose(non_inverting),
                inverting=b.expose(inverting),
                out=b.expose(out),
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
            )
        )


def opamp_block() -> Block[OpAmpPorts]:
    with BlockBuilder() as b:
        inner = b.instantiate("OA", IdealOpAmpSpec())
        non_inverting = b.net("non_inverting", inner.ports.non_inverting)
        inverting = b.net("inverting", inner.ports.inverting)
        out = b.net("out", inner.ports.out)
        vplus = b.net("vplus", inner.ports.vplus)
        vminus = b.net("vminus", inner.ports.vminus)
        return b.build(
            ports=OpAmpPorts(
                non_inverting=b.expose(non_inverting),
                inverting=b.expose(inverting),
                out=b.expose(out),
                vplus=b.expose(vplus),
                vminus=b.expose(vminus),
            )
        )


def timer_latch_block() -> Block[TimerLatchPorts]:
    with BlockBuilder() as b:
        inner = b.instantiate("LATCH", TimerLatchSpec())
        trigger_set = b.net("trigger_set", inner.ports.trigger_set)
        threshold_reset = b.net("threshold_reset", inner.ports.threshold_reset)
        reset_n = b.net("reset_n", inner.ports.reset_n)
        q = b.net("q", inner.ports.q)
        qbar = b.net("qbar", inner.ports.qbar)
        vcc = b.net("vcc", inner.ports.vcc)
        gnd = b.net("gnd", inner.ports.gnd)
        return b.build(
            ports=TimerLatchPorts(
                trigger_set=b.expose(trigger_set),
                threshold_reset=b.expose(threshold_reset),
                reset_n=b.expose(reset_n),
                q=b.expose(q),
                qbar=b.expose(qbar),
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
            )
        )


def output_buffer_block() -> Block[BufferPorts]:
    with BlockBuilder() as b:
        inner = b.instantiate("BUF", OutputBufferSpec())
        inp = b.net("inp", inner.ports.inp)
        out = b.net("out", inner.ports.out)
        vcc = b.net("vcc", inner.ports.vcc)
        gnd = b.net("gnd", inner.ports.gnd)
        return b.build(
            ports=BufferPorts(
                inp=b.expose(inp),
                out=b.expose(out),
                vcc=b.expose(vcc),
                gnd=b.expose(gnd),
            )
        )


def controlled_sink_block() -> Block[ControlledSinkPorts]:
    with BlockBuilder() as b:
        inner = b.instantiate("SINK", ControlledSinkSpec())
        control = b.net("control", inner.ports.control)
        drain = b.net("drain", inner.ports.drain)
        gnd = b.net("gnd", inner.ports.gnd)
        return b.build(
            ports=ControlledSinkPorts(
                control=b.expose(control),
                drain=b.expose(drain),
                gnd=b.expose(gnd),
            )
        )
