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
| 2B–2D — Local block construction | Explicit nets and opens, namespace and ownership checks, export bindings, validated immutable interface reconstruction and finalized blocks containing primitives | Complete local assignment, rejection of foreign and forged handles, repeated instantiation of a divider |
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

For the next phases, finalized topology should retain the validated child
declaration rather than call a mutable custom definition again. Interface
reconstruction must verify field-to-endpoint correspondence after invoking
custom constructors. These boundaries address the review's reproduced
counterexamples. The identity policy for repeated use of a single export
handle remains a design choice for local export binding.
