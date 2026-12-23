"""T05 composite-wrapper definitions for abstract-definition experiments.

These are deliberately shallow wrappers around the corresponding abstract
primitive definitions. They exist only to prove that ``Block[P]`` and primitive
specifications are interchangeable where a factory requires
``Definition[Connectable[P]]``. They are not electrical models.
"""

from __future__ import annotations

from t05_dsl import (
    Block,
    BlockBuilder,
    BufferPorts,
    ComparatorPorts,
    ControlledSinkPorts,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    OpAmpPorts,
    OutputBufferSpec,
    TimerLatchPorts,
    TimerLatchSpec,
    ControlledSinkSpec,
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
