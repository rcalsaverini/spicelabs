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
| 2C–2D — Local block construction | Validated immutable interface reconstruction and finalized blocks containing primitives | Complete local assignment, reusable divider and repeated instantiation |
| 3 — Hierarchical composition | Scoped descendant addresses, fresh materialization of child blocks from finalized declarations, equivalence-preserving aliases, read-only inspection, finite containment | Cross-scope isolation, independent rebuilds, deep finite nesting, deliberate electrical feedback, cyclic expansion rejection, all runtime review regressions |
| 4 — DSL conformance | Execute the complete reference-circuit and static fixture suites against the unified implementation | All runtime and required checker contracts, including independent connectivity expectations |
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
Block finalization in 2C will preserve these relationships in a reusable
definition.

For the next phases, finalized topology should retain the validated child
declaration rather than call a mutable custom definition again. Interface
reconstruction must verify field-to-endpoint correspondence after invoking
custom constructors. These boundaries address the review's reproduced
counterexamples. The identity policy for repeated use of a single export
handle remains a design choice for interface reconstruction.
