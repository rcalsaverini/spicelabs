# Circuit

Typed, backend-independent circuit declaration DSL.

The v0.1 design specification is in
[`docs/circuit-dsl-spec-v0.1.md`](../docs/circuit-dsl-spec-v0.1.md).

## Implementation phases

The [conformance suite](tests/README.md) defines the acceptance criteria for
each phase. Build the domain from the primitive definitions up through the
hierarchical declaration model, keeping the full suite as the integration gate.
The detailed [implementation plan](../docs/circuit-dsl-implementation-plan.md)
describes the required intermediate contracts, construction ownership,
finalization strategy and test gates. The
[experiment archive](../docs/experiments/README.md) retains the underlying
evidence.

| Phase | Domain work | Acceptance criteria |
|---|---|---|
| 1 — Primitive definitions (implemented) | Immutable component specifications, dimensional validation, nominal interfaces, port vectors, typed occurrence allocation | Component value invariants, detached occurrence identity and interface consistency, primitive mypy/Pyright contracts |
| 2A — Scoped occurrence registration (implemented) | One-shot builder context, trusted primitive allocation, immediate-child registry | Fresh identities, exact interface correspondence, atomic failure, scope typing and independent builders |
| 2B — Local wiring (implemented) | Immutable named nets, disjoint terminal assignments, explicit opens, scope-checked export bindings | Local net membership, atomic rejection, independent net identities, distinct exports and wiring typing contracts |
| 2C–2D — Local block construction (implemented) | Immutable finalized blocks, checked interface reconstruction and detached materialization | Complete terminal assignment, reusable divider, fresh scoped identities and local topology inspection |
| 3 — Hierarchical composition (implemented) | Scoped descendant addresses, fresh materialization of child blocks from finalized declarations, equivalence-preserving aliases, read-only inspection, finite containment | Cross-scope isolation, independent rebuilds, deep finite nesting, deliberate electrical feedback, cyclic expansion rejection, all runtime review regressions |
| 4 — DSL conformance (verified) | Execute the complete reference-circuit and static fixture suites against the unified implementation | All runtime and required checker contracts, including independent connectivity expectations |
| 5 — Consumer integration | Implement interpretations in response to concrete electronics experiments | Consumer-specific validation and independent electrical evidence |

### Detached primitive API

```python
from circuit import ResistorSpec
from dimensional import kOhm

spec = ResistorSpec(10 * kOhm, tolerance=0.05)
first = spec.instantiate("R1")
second = spec.instantiate("R1")

assert first.definition == second.definition
assert first.ports.a.address == second.ports.a.address
assert first.identity != second.identity
assert first.ports.a.identity != second.ports.a.identity
```

The occurrences are detached. The construction authority for a port or
occurrence is internal and is never stored in the resulting immutable entity.

The component families follow the experimental classification, with
`CapacitorSpec`, `ElectrolyticCapacitorSpec` and `BJTSpec` serving as metadata
bases and concrete variants providing typed instantiation hooks. Port vectors
validate actual cardinality and immutable tuple storage. The type parameter
retains literal widths when statically established.

### Scoped primitive registration

```python
from typing import assert_type
from circuit import BlockBuilder, Resistor, ResistorSpec
from dimensional import kOhm

with BlockBuilder() as builder:
    first = builder.instantiate("R1", ResistorSpec(10 * kOhm))
    second = builder.instantiate("R2", first.definition)
    assert_type(first, Resistor)
    assert first.ports.a.identity != second.ports.a.identity
```

Each builder is a one-shot context. Registration validates the actual
primitive allocation and its typed interface before publishing the occurrence
and exact immediate-child endpoints to the scope. Structural definitions can
delegate to a trusted primitive factory. A previously allocated occurrence
cannot be registered through a subsequent invocation. Closing the context
releases the registration state while the returned occurrences remain
inspectable. The implementation and verification are documented in the
[milestone 2A plan](../docs/circuit-dsl-milestone-2a-plan.md#7-implementation-results).

### Local wiring

```python
from circuit import BlockBuilder, ResistorSpec
from dimensional import kOhm

with BlockBuilder() as builder:
    r1 = builder.instantiate("R1", ResistorSpec(10 * kOhm))
    r2 = builder.instantiate("R2", r1.definition)

    vin = builder.net("vin", r1.ports.a)
    out = builder.net("out", r1.ports.b, r2.ports.a)
    gnd = builder.net("gnd", r2.ports.b)

    vin_export = builder.expose(vin)
    out_export = builder.expose(out)
    gnd_export = builder.expose(gnd)

    assert out.endpoints == (r1.ports.b, r2.ports.a)
```

A `Net` retains its ordered tuple of terminal handles and an independent
identity. A terminal can be assigned to one net or explicitly opened using
`builder.no_connect(endpoint)`. An export is a fresh declaration-side
`Port` bound to an existing local net. The builder rejects export handles
as local wiring targets. Exiting the scope releases its assignment and
binding records. The returned net and occurrence handles remain inspectable.
Block finalization preserves these relationships in a reusable definition.

### Finalized local blocks

```python
from dataclasses import dataclass
from circuit import Block, BlockBuilder, BlockInstance, Port, ResistorSpec
from dimensional import kOhm
from typing import assert_type

@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port

def voltage_divider(spec: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder() as builder:
        r1 = builder.instantiate("R1", spec)
        r2 = builder.instantiate("R2", spec)
        vin = builder.net("vin", r1.ports.a)
        out = builder.net("out", r1.ports.b, r2.ports.a)
        gnd = builder.net("gnd", r2.ports.b)
        return builder.build(ports=DividerPorts(
            builder.expose(vin), builder.expose(out), builder.expose(gnd)
        ))

divider = voltage_divider(ResistorSpec(10 * kOhm))
first = divider.instantiate("VD")
second = divider.instantiate("VD")
assert_type(first, BlockInstance[DividerPorts])
assert first.ports.out.address == ("VD", "out")
assert first.ports.out.identity != second.ports.out.identity
```

Finalization requires every child terminal to have an explicit assignment.
A successful build consumes the builder; a rejected build permits repair
within its still-active context. The block stores immutable primitive
specification values, local net and open addresses, and interface shape and
binding data. It allocates one fresh endpoint per public interface path,
including repeated references to the same export. The materialized occurrence
exposes read-only `children`, `nets`, `opens`, `local_ports` and
`port_bindings`.

### Hierarchical composition

A block definition participates in the same typed construction API as a
primitive specification:

```python
with BlockBuilder() as builder:
    left = builder.instantiate("LEFT", divider)
    right = builder.instantiate("RIGHT", divider)
    middle = builder.net("middle", left.ports.out, right.ports.vin)

    # The remaining public terminals are explicitly open in this example.
    builder.no_connect(left.ports.vin)
    builder.no_connect(left.ports.gnd)
    builder.no_connect(right.ports.out)
    builder.no_connect(right.ports.gnd)
    cascade = builder.build(ports=builder.expose(middle))

instance = cascade.instantiate("CASCADE")
assert instance.children[0].children[0].path == ("CASCADE", "LEFT", "R1")
```

Only immediate child endpoints can be wired in the containing builder.
Private descendant handles remain inspectable. Finalized blocks are
materialized iteratively, with fresh hierarchical identities and a check for
cycles on the active containment path. Electrical feedback and shared child
definitions are supported. Opaque definition hooks have a separate budget
of 64 simultaneously active invocations to reject unbounded dynamic
expansion; this budget does not limit the depth of an already finalized
finite declaration.

The complete `circuit/tests` conformance suite is now the regression gate.
