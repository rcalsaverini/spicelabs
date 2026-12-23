# Milestone 2A — Scoped occurrence registration

This is the implementation-level plan for [milestone 2A](circuit-dsl-implementation-plan.md#4-phase-2a--scoped-occurrence-registration).
It follows the [v0.1 specification](circuit-dsl-spec-v0.1.md), particularly
§§3–4, 8, 12 and 15, and the [repository constitution](../CONSTITUTION.md).
The [experimental evidence](experiments/REPORT.md) establishes the typing
strategy. The [conformance-suite audit](experiments/CIRCUIT_TEST_SUITE_AUDIT.md)
identifies runtime cases requiring stronger validation than the prototypes.

## 1. Baseline and deliverable

The starting point is `main` at `d8911ee`, following PRs #31 and #32.
An independent run of the current circuit suite produced 219 passes and
243 expected failures (462 collected). The primitive domain model and its
required checker gates already pass.

At the end of 2A, the following fragment is executable and statically typed.

```python
from typing import assert_type

from circuit import BlockBuilder, Resistor, ResistorSpec
from dimensional import kOhm

spec = ResistorSpec(10 * kOhm)

with BlockBuilder() as b:
    r1 = b.instantiate("R1", spec)
    r2 = b.instantiate("R2", spec)
    assert_type(r1, Resistor)
    assert r1.definition == r2.definition
    assert r1.identity != r2.identity
    assert r1.ports.a.address == ("R1", "a")
    assert r1.ports.a.identity != r2.ports.a.identity
```

The context exits by abandoning the registration state. Its occurrences
remain inspectable. A subsequent builder cannot adopt them as its own
fresh occurrences.

The scope of 2A is occurrence creation, registration, endpoint ownership
and builder lifetime. The following operations belong to later milestones.

| Milestone | Capability |
|---|---|
| 2B | Local nets, no-connect declarations and export bindings |
| 2C | Immutable block finalization and detached block reification |
| 2D | Voltage-divider vertical slice |
| 3 | Nested block registration, hierarchy and electrical equivalence |

## 2. Public contract

Retain the existing structural definition and connectable protocols and
export a real `BlockBuilder` from the public package.

```python
class BlockBuilder:
    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
```

The generic bound and return type preserve the result declared by the
definition, including concrete primitive aliases and intentionally widened
structural protocol types. Keep `Definition.instantiate(name)` unchanged.
Definitions that delegate to a supported trusted constructor participate
through the same public signature.

Runtime support in 2A is for occurrences allocated by the existing trusted
primitive factories. A structural definition may return such an occurrence
without inheriting from a library-specific class. An independently implemented
occurrence class can satisfy the static protocol. Its runtime allocation needs
a supported trusted construction path. Until a concrete custom occurrence use
case establishes that extension contract, reject unsupported runtime results
explicitly.

The result's concrete definition and interface must be preserved even when
the caller's definition is a delegating wrapper. For example, a wrapper around
a resistor specification can produce a resistor occurrence. Keep the actual
trusted resistor specification as the occurrence's definition.

Use `TypeError` for unsupported input or result kinds, `ValueError` for invalid
names, provenance and declaration contents, and `RuntimeError` for incorrect
builder lifetime. Include relevant names and rule context in the diagnostics.
If a user-supplied callable itself raises an exception, restore the construction
state and propagate its actual exception. An unsupported public input such as
an object with no callable definition hook must receive an explicit validation
error.

## 3. Domain invariants

| Invariant | Enforcement in 2A |
|---|---|
| Name namespace | One registered occurrence per valid local name within each active builder |
| Fresh allocation | The returned occurrence was actually allocated during the current invocation |
| Identity | Every registered occurrence and terminal has a distinct semantic identity |
| Ownership | A registered endpoint is the exact allocated handle in this builder's immediate child registry |
| Definition/interface correspondence | The result retains the trusted allocation's definition and exact nominal interface |
| Inspection correspondence | Every actual typed port field agrees with its local path, endpoint identity and contextual address |
| Scope isolation | Independent and nested builders cannot register each other's allocations |
| Atomicity | A failed operation changes neither the registered children nor the registered endpoint set |
| Lifetime | Registration is permitted only inside an active builder context, and closing a scope abandons its local state |

The contextual address of a primitive occurrence remains `(name,)`, with the
terminal's local path appended. Addresses may repeat in different scopes.
Equality and ownership checks use identity and actual handle correspondence.
Direct `spec.instantiate(name)` outside an allocation frame remains detached
and creates fresh inspectable values.

## 4. Proposed implementation design

### 4.1 Builder lifetime and registration state

Add the builder implementation in `circuit/src/circuit/_builder.py`.
Use a small explicit lifetime state with three transitions in this milestone.

| Current state | Operation | Result |
|---|---|---|
| Created | Enter | Active |
| Active | Successful instantiate | Active, one additional registered occurrence |
| Active | Rejected instantiate or hook exception | Active, registration state unchanged |
| Active | Exit normally or with an exception | Closed, registration state released |
| Created or closed | Instantiate | Explicit lifecycle error |
| Active or closed | Enter again | Explicit lifecycle error |

Consume no name on failed registration. Protect the current builder from a
reentrant registration call while its definition hook is executing. This
prevents an inner invocation through the same builder from publishing state
when its enclosing operation later fails. Nested *independent* builders are
valid. They have their own lifetime, namespace and endpoint membership.
Concurrent construction through independent builders is supported and tested.

Local records can be ordinary private dictionaries owned by the builder.
Maintain the successful occurrence by name and the exact immediate child
endpoint by identity. Retain enough original allocation information to check
the identity and address associated with each registered endpoint. These
records become the membership authority for 2B's local wiring. Add an
occurrence identity lookup only if it is needed to enforce uniqueness
without revalidating unrelated state. Keep the namespace and endpoint records
consistent as one registration operation.

There is no public mutable registry. A narrow internal registration check
may be used by focused tests where the future `net` operation is unavailable.
Leave the future successful-finalization transition for 2C. Implement no
placeholder `Block`, `build`, `net`, `expose` or `no_connect` symbols.

### 4.2 Invocation-scoped provenance

Extend the trusted primitive allocation mechanism in
[`_core.py`](../circuit/src/circuit/_core.py).

Use a private `ContextVar` carrying an invocation-specific construction
frame. It is a mechanism for preserving the existing name-only definition
hook across delegation. All lasting registration and connectivity state
belongs to the builder.

1. The builder creates a fresh frame for the requested name during a call
   to `instantiate`.
2. The existing primitive allocator constructs an authorized `Port` and
   `Reified` value exactly as it does today. After successful allocation,
   record the actual returned occurrence in the currently active frame,
   along with its definition, interface type and leaf correspondence.
3. Invoke the supplied definition hook using the existing typed protocol.
   Retain the original result of type `I`.
4. Close the frame and restore the preceding context with the
   `ContextVar` token in a `finally` block, including when the hook fails.
5. Validate that the exact returned object is an allocation recorded by
   this invocation. Allocations performed by a separate nested invocation
   belong to its own frame. If a hook allocates multiple occurrences and
   returns one, only that returned occurrence is eligible for registration.
6. Register the result only after all validation passes. Return the original
   typed result rather than a reconstructed or widened value.

Do not store a reusable construction authorization token in the public
occurrence. The current required `InitVar` guard and identity-preserving copy
behavior remain in effect. The invocation frame is temporary evidence of
fresh allocation. It must never become a global net or port registry.

Record immutable allocation facts before the user hook regains control.
Keeping only a reference to the result would allow an untyped hook to
change the occurrence's fields after allocation. The recorded facts should
include the occurrence identity and address, the original definition
reference and nominal interface, and each expected local endpoint path,
handle, identity and address. Validate the current result against those
facts. This protects ordinary construction paths and detects the targeted
malformed-result regressions. Python's private module and frozen-object
mechanisms remain library trust boundaries.

### 4.3 Independent interface validation

The primitive interfaces currently consist of frozen dataclasses with direct
`Port` fields. Introduce the minimal validator needed for this supported
shape, using dataclass field order and inspecting each actual field value.
The builder must not derive its independent inspection solely from
`occurrence.local_ports`.

- Check the exact allocated nominal interface type and actual returned
  interface against the trusted allocation facts.
- Traverse its declared fields in order and obtain the actual port values.
  Every field must be a genuine allocated `Port`.
- Compare the complete ordered list of paths and handles to the occurrence's
  reported `local_ports` and the original trusted allocation. Reject
  missing or additional paths, duplicate identities or paths, incorrect
  addresses and unrelated handles.
- Verify the candidate's name, occurrence identity and contextual path.
- Check the candidate's endpoint identities against the builder's existing
  endpoint records before publishing.

Keep the validation reusable when phase 2C extends interface traversal to
nested supported dataclasses, ordered tuples and vectors. The advanced
container reconstruction algorithm and export binding validation belong to
2C. Avoid implementing them speculatively in this increment.

### 4.4 Atomic registration algorithm

The expected operation boundary can be expressed as pseudocode.

```text
instantiate(name, definition):
    require active builder and no registration already in progress
    validate name, callable definition hook and unoccupied namespace
    capture trusted allocations made by definition.instantiate(name)
    verify returned result belongs to exactly this invocation
    verify occurrence and actual typed port fields against allocation facts
    verify name and endpoint identities can be registered
    publish the child and endpoint records
    return the original typed result
```

All potentially failing user-code calls and validations occur before
publication. Use the registered allocation's typed `Reified[object, object]`
record for runtime inspection where necessary, while retaining the original
generic return value `I`. This uses the established covariance rather than
introducing `Any`, unchecked casts or narrowing away the caller's exact type.
No callback runs during publication. Clear the in-progress guard and
invocation frame on every exit path.

## 5. TDD implementation sequence

### Step 0 — Establish capability gates

Register `requires_scope`, `requires_local_block`,
`requires_hierarchy` and `requires_full_dsl_typing` in both the workspace
and circuit pytest configurations. Classify existing tests by what their
assertions require, including helper calls. Preserve all existing assertions.

| Existing tests | Required capability |
|---|---|
| Detached primitive and vector tests, metadata and quantity validation | Primitive (unmarked) |
| Primitive typing and checker harness smoke tests | Primitive (unmarked) |
| Component tests that call `builder.no_connect` and `builder.build` | Local block |
| Interface tests containing export/finalization/reification operations | Local block, or hierarchy where composition is required |
| Graph tests checking repeated block materialization, aliasing and descendants | Local block or hierarchy according to the complete assertion |
| Standalone registration and lifetime tests added here | Scope |
| Reference topology fixtures | Local block or hierarchy by fixture |
| Full positive and negative DSL checker gates | Full DSL typing |

Retain package and dependency boundary checks in the mandatory gate.
Use function-level marks where a module covers multiple capabilities.
A whole-module mark is appropriate only when every test requires that
capability. Run collection with strict markers to catch spelling or
configuration errors. Reconcile the two test configurations so running from
either the repository root or the package directory selects the intended
contracts.

At the starting baseline, the implemented-contract selection should pass
without the unimplemented full DSL fixtures. Classify by required capability,
not by today's red or green test status. Any unexpected failure or omission
in this gate must be investigated.

### Step 1 — Add focused red lifetime and registration tests

Create `circuit/tests/unit/test_dsl_builder_scope.py` with the
`requires_scope` marker. Use real public definitions and occurrence handles.
The existing graph tests often finish by building a block; leave those
assertions intact at their later milestone and create independent tests that
reach the registration boundary directly.

### Step 2 — Implement lifetime, namespace and basic registration

Add the private builder module and export its actual public class. Implement
created/active/closed semantics and per-builder records. Establish the
invocation cleanup mechanism before admitting results into the registry.
Verify red tests for pre-entry, re-entry, close, invalid names and duplicate
names become green. Follow with ordinary primitive registration and correct
identity/address outcomes.

### Step 3 — Implement trusted allocation and provenance regressions

Add the private invocation frame and capture in the existing primitive
allocator. Introduce the independent result validation. Write positive
delegation tests before exercising invalid third-party hooks so a blanket
rejection of custom definitions cannot satisfy the entire group.

Extend the test set with these cases.

| Category | Focused runtime cases |
|---|---|
| Freshness | Repeated specification with different names, equal specifications, same name across separate builders |
| Lifetime | Construct before entry, after exit, re-enter active or closed builder, exception during scope exit |
| Namespace | Empty/non-string/dotted names rejected, duplicate name leaves prior occurrence intact, failed name reusable |
| Structural definitions | A valid frozen or ordinary wrapper delegates to a trusted primitive, returns the exact allocated occurrence and preserves its definition |
| Invalid hooks | Missing or noncallable instantiate, scalar result, independent structural object without supported allocation |
| Cached provenance | Existing detached occurrence returned by a hook, previously registered occurrence returned in a second builder with the same name, same-builder cache returned with a different name |
| Failed allocation | Hook allocates a valid occurrence and then raises, escaped occurrence rejected by a later invocation, subsequent correct definition can use the failed name |
| Interface integrity | Wrong definition/interface pair, changed typed field, foreign field, missing or duplicated inspection path, incorrect endpoint address |
| Forged result | Existing replace/copy guards, direct trusted-result mutation through an untyped hook, replacement of both a reported field and inspection record |
| Nested invocation | Inner independent builder succeeds, outer construction frame restored, inner result cannot be returned as an outer allocation, nested exception cleanup |
| Scope concurrency | Two independent builders with equal names interleave allocations, retain disjoint identities and reject cross-registration |
| Reentrancy | Same builder invoked from its active hook, rejected without admitting an unexpected child or corrupting the outer registration |

The detached and cached provenance tests must actually return existing valid
occurrences. The malformed-field tests must include a case that reaches
builder registration rather than relying solely on the current
`dataclasses.replace` guard. Check registry membership and failed-operation
atomicity through retrying the same name and, where necessary, a small
internal registration assertion. The later wiring suite will independently
verify the membership contract through `net`.

For concurrent tests use deterministic synchronization such as a barrier,
finite waits and exception propagation, without sleep-based ordering.
Exercise two independent builders using the existing public API. Concurrent
mutation of one builder is outside this contract.

### Step 4 — Establish independent static acceptance

Add `circuit/tests/typing/positive_scope.py` and
`circuit/tests/typing/negative_scope.py`. Exercise them through a dedicated
`test_scope_typing_contracts` gate using the existing
[`test_dsl_typecheck.py`](../circuit/tests/unit/test_dsl_typecheck.py) structured
diagnostic harness. Include the actual production sources and existing
consumer helpers, without importing reference circuit declarations that
require an implemented `Block` or `Net`.

Positive cases include exact inferred `Resistor`, capacitor, transistor and
active component aliases; preservation of `definition` and `ports`; a generic
helper returning `I`; `Definition[Connectable[P]]` boundaries; delegation
without inheritance; and context-manager return type `BlockBuilder`.
The structural result type remains statically expressible even when its
runtime allocation is unsupported.

Negative cases include specifications or occurrences used in an
inappropriate position, non-definitions, `Definition[int]` or other
non-connectable results, wrong occurrence aliases despite a common
interface, missing interface members and attempts to mutate registered
read-only values. Mark the actual lines with expected mypy and Pyright
diagnostic categories. Distinguish runtime-only checks such as a duplicate
name, cached occurrence or forged scope from statically detectable errors.

Both mypy 2.4.1 and Pyright 1.1.414 must satisfy the positive and negative
gates. Fix any unintended source or fixture diagnostics instead of broadening
the accepted categories to cover unrelated failures.

## 6. Verification and milestone exit

After implementing the markers, run the phase-one regression selection. On a checkout that includes milestone 2B, also exclude the later `requires_wiring` marker in both commands below.

```sh
uv run --locked pytest circuit/tests --strict-markers \
  -m "not requires_scope and not requires_local_block and not requires_hierarchy and not requires_full_dsl_typing"
```

Run the focused new runtime tests and independent static gates during each
increment. At the 2A exit, include scope requirements in the implemented gate.

```sh
uv run --locked pytest circuit/tests --strict-markers \
  -m "not requires_local_block and not requires_hierarchy and not requires_full_dsl_typing"
uv run --locked pytest circuit/tests/unit/test_dsl_typecheck.py \
  -k "primitive_typing_contracts or scope_typing_contracts or checker_harness"
uv run --locked ruff check circuit/src/circuit circuit/tests
uv run --locked pytest circuit/tests
```

Record actual counts and classify remaining full-conformance failures by
the missing later capabilities. All implemented contracts and focused 2A
tests must pass. The full suite must continue to run and collect without
unexpected failures caused by the new registry or type changes. Retain all
existing reference oracles and runtime adversarial tests.

Milestone 2A is complete when:

- The public typed builder supports fresh primitive occurrences and
  ordinary trusted structural delegation.
- Scope lifetime, identity, exact endpoint membership and atomic failure
  behavior are enforced by the actual implementation.
- The focused provenance, nested-scope and concurrency regressions pass.
- The primitive suite and both independent required checker gates pass.
- The documented implemented-contract gate includes all scope tests.
- The full suite exposes only identified outstanding later requirements.

Document the final construction context mechanism, any public contract
clarifications and actual verification results in the implementation
milestone. The next increment can use the validated immediate-child registry
to implement local nets, opens and exports without changing the definition
protocol.


## 7. Implementation results

Milestone 2A is implemented. The registration mechanism uses
`ContextVar[ConstructionFrame | None]` in `_core.py`; the frame is reset
after each hook invocation, including exceptional exits. It captures
occurrence and endpoint allocation records before the caller regains
control. The builder in `_builder.py` validates the returned object by
reference, checks named dataclass fields independently against its original
allocation, and verifies the advertised inspection entries by exact handle
identity. An occurrence identity set and endpoint dictionary enforce the
builder-local namespace and ownership checks. Accepted records are retained
until scope exit. The private construction frame is not retained by the
published occurrence.

The public generic signature remains as specified in §2. An ordinary
structural wrapper can delegate to a trusted primitive constructor and
preserve its result type. Independent structural result classes remain
expressible to the checkers and require a supported trusted constructor at
runtime. The implemented shape is the primitive frozen dataclass interface
with direct terminal fields. Recursive interface reconstruction, declaration
snapshots and electrical hierarchy belong to subsequent milestones.

### Verification

| Gate | Result |
|---|---|
| Baseline primitive selection (before builder implementation) | 219 passed, 243 deselected |
| Implemented-contract selection, including scope | 285 passed, 236 deselected |
| Independent primitive and scope checker contracts | Positive and negative fixtures pass mypy 2.4.1 and Pyright 1.1.414 |
| Ruff | Passed |
| Full conformance | 285 passed, 236 failed (521 collected) |

The remaining 236 failures are in the contracts marked for later
capabilities. Of these, 139 fail on missing `net`, 53 on missing
`no_connect`, two on missing `build`, and 34 on missing `Block` imports.
Three recursive-definition tests reach user hook recursion and fail their
requirement for explicit cycle rejection, which is scheduled for milestone 3.
Four full-DSL checker tests fail because the complete graph API and typing
contracts are outstanding. The concurrent wiring integration test reports a
broken barrier when its peer worker fails on the missing `net` operation.
The independent concurrent registration test passes.

The next milestone can build on the validated immediate-child registry
for local net membership, declared opens and export bindings.
