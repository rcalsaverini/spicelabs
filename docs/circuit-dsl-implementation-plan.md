# Circuit DSL implementation plan

This plan implements the [v0.1 specification](circuit-dsl-spec-v0.1.md)
incrementally. Its governing rules are the [repository constitution](../CONSTITUTION.md)
and the approved semantic decisions in specification §16.1. The
[conformance suite](../circuit/tests/README.md) supplies executable acceptance
criteria. The [experiment reports](experiments/REPORT.md) and
[test-suite audit](experiments/CIRCUIT_TEST_SUITE_AUDIT.md) establish the
typing feasibility, known counterexamples, and remaining contract questions.

The next deliverable is a voltage divider that can be declared, finalized,
instantiated repeatedly and inspected through the public API. It must be
possible to connect its exported ports in another block in the following
hierarchy phase. This is a small circuit with enough structure to exercise
the essential ownership, typing, binding and immutability rules.

## 1. Baseline and milestones

PR [#31](https://github.com/rcalsaverini/spicelabs/pull/31) merged at
`eb58a45`. It includes the conformance tests and primitive definitions.
The reported local run collected 462 tests, with 219 passing and 243 failing
because the builder, blocks and full typing integration were missing.
The primitive mypy and Pyright gates and Ruff passed. These counts describe
that baseline and should be refreshed before later implementation work.
They are evidence of progress against contracts, rather than a measure of
the fraction of domain logic implemented.

| Milestone | Deliverable | Acceptance |
|---|---|---|
| 1 | Primitive specifications, interfaces and occurrences | Implemented and verified in PR #31 |
| 2A | Builder lifecycle and trusted occurrence registration | Implemented; [verification results](circuit-dsl-milestone-2a-plan.md#7-implementation-results) |
| 2B | Local nets, explicit opens and export bindings | Implemented; [verification results](#implementation-results-2b) |
| 2C | Immutable block templates and interface reconstruction | Implemented; [verification results](#implementation-results-2c) |
| 2D | Voltage-divider vertical slice | Verified with the local-block gate and executable electronics example |
| 3 | Hierarchical composition | Implemented; [verification results](#implementation-results-3) |
| 4 | Complete declaration conformance | Verified; [full regression gate](#verification-results-4) |
| 5 | Consumer integration | Implement interpretations when required by concrete electronics experiments |

The two test gates below were established during 2A and unified when full
conformance passed in phase 4. Keep the library
backend-independent throughout.

## 2. Test strategy

Maintain two gates while the DSL is incomplete.

1. **Implemented contracts** are the mandatory regression gate for every
   increment. They include the package and architecture tests, primitive
   runtime and typing contracts, the checker harness, and all contracts for
   capabilities already delivered.
2. **Full conformance** runs the entire existing suite and reports remaining
   failures. It becomes a mandatory passing gate at milestone 4.

Introduce explicit pytest markers for capability requirements, such as
`requires_scope`, `requires_wiring`, `requires_local_block`, `requires_hierarchy` and
`requires_full_dsl_typing`. Register them in the relevant pytest configurations
and document the active implemented-contract selection. Each test's marker
should describe the capability its assertions need, independently of whether
it happens to pass on a given run. A test requiring multiple capabilities
should be in the implemented gate only when all of them are delivered.
Unmarked primitive and harness tests remain mandatory.

At the phase-one baseline run the proposed regression command below.

```sh
uv run --locked pytest circuit/tests -m "not requires_scope and not requires_wiring and not requires_local_block and not requires_hierarchy and not requires_full_dsl_typing"
```

This command becomes available after the markers have been implemented. The
full suite runs through the existing command below.

```sh
uv run --locked pytest circuit/tests
```

The primitive checker gate is already available through the following command.

```sh
uv run --locked pytest circuit/tests/unit/test_dsl_typecheck.py -k primitive_typing_contracts
```

Introduce independently executable checker fixtures for each new typed public
surface where the full checker gate still depends on later capabilities.
Reuse the structured diagnostic harness and its locked mypy/Pyright versions.
Advance the implemented gate deliberately after a milestone's complete
contract passes. Keep the existing full tests and their assertions throughout.
Investigate unexpected failures, unexpected passes and missing diagnostics.
Do not implement placeholder symbols, suppress diagnostics or use blanket
`xfail` to manufacture a green build.

When changing a test because an audit exposes an inconsistency, identify the
specification rule, explain the proposed contract, and preserve independent
assertions for its semantic invariant. Follow the constitution's owner
authority for consequential semantic choices. No test should be weakened to
accommodate an invalid implementation.

At each milestone, record the actual checker versions, commands, passing and
remaining failures, and any unresolved decisions. Compare reference circuit
connectivity to independently stated terminal memberships.

## 3. Domain model and construction decisions

### Existing primitive contracts

Retain the following implemented public type relationships.

```python
class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...

type Resistor = Reified[ResistorSpec, NonPolarizedPorts]

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
```

The explicit covariance of the public occurrence, definition and interface
types must continue to work in both required checkers. The capacitor family
hierarchy and the nominal interface types remain distinct classification axes.
The existing quantity validation, immutable tuple storage and cardinality
checks remain in the domain. Preserve the tested exact-width overload
strategy in the reference DAC fixture, using a generic fallback for other
widths. The DSL has no required default eight-bit type parameter.

A `Port` identifies a specific endpoint or declaration-side export. Its
hierarchical address is contextual while its identity is independent of that
address. A specification is a reusable nominal value. A `Reified` occurrence
has its own identity, concrete definition and typed interface. Each
instantiation allocates fresh identity. Existing primitive calls to
`spec.instantiate(name)` produce detached occurrences.

### Builder-owned registration

The most important remaining decision is how the builder establishes an
occurrence's provenance without erasing its type. The proposed implementation
retains `Definition.instantiate(name)` and uses a private, invocation-scoped
construction context.

- The builder owns its active registration state. It records the actual
  handles allocated for each successful immediate child and the identity of
  its own local nets and exports.
- A single `instantiate` call creates a fresh construction frame associated
  with the requesting builder and name. The frame records the trusted
  allocations performed during that call. A private `ContextVar` may carry
  the frame through the existing name-only definition hook. Restore it in a
  `finally` block and give nested builders their own frames. All mutable
  connectivity state belongs to the builder instance.
- The builder calls the typed definition hook and retains its exact return
  type `I`. Before registration, verify that the returned occurrence was
  allocated by trusted construction in this invocation, has the requested
  name and contextual address, has fresh identity, and exposes exactly the
  interface leaves it declares for inspection. Check actual leaf types,
  endpoint identities and address correspondence with the returned interface.
  Only then publish the occurrence and reserve its local name.
- A hook that returns a cached occurrence, an occurrence constructed outside
  this invocation, a foreign handle, a forged copy, or an inconsistent
  interface must fail without consuming the name or registering its endpoints.
  Preserve the existing non-forwardable construction authority. It guards
  ordinary construction and copying. Registration provides the additional
  scope boundary.

Support ordinary structural definitions that delegate to a trusted primitive
or finalized block construction hook. The resulting occurrence may retain
the delegated definition, as already tested. A structural protocol establishes
type compatibility. Runtime registration additionally requires a valid
construction path and supported immutable declaration. For independent custom
occurrence classes, define the smallest trusted extension hook if a concrete
need arises. Until then, reject unsupported runtime construction explicitly
and preserve the static protocol contract. Do not introduce a public unchecked
`Reified` factory.

This is the proposed mechanism to verify in 2A. If it cannot preserve the
defined public type or nested-builder semantics, revisit the construction
context decision explicitly using checker and runtime evidence.

### Immutable block templates and interface reconstruction

A finalized `Block[P]` owns a stable declaration. Capture the validated
immediate child declarations, local net membership, explicit opens, and
public interface bindings. Use structured local addresses to relate these
records. Keep templates distinct from materialized occurrence identities.
For primitive leaves, retain the already validated immutable specification.
For composites, retain their finalized block declaration.

In particular, do not retain an arbitrary mutable factory object as the sole
source of future materialization. Once a hook has produced a supported
declaration, the finalized parent must retain that declaration. An unsupported
definition whose state cannot be captured safely is rejected explicitly.
Freezing the outer `Reified` dataclass, invoking `deepcopy` on arbitrary
objects, or rerunning a definition that previously succeeded cannot establish
transitive immutability.

The builder captures a deterministic interface shape and the binding of
each field path to a local net. At instantiation, allocate fresh public
endpoint identities and reconstruct the exact concrete interface type.
Verify the resulting interface independently by enumerating its actual
fields and comparing each expected path to the exact allocated handle.
Check field count, order, type, alias equivalence and identity correspondence.
Even a constructor that returns the right class can swap, duplicate, or
replace endpoints, so a nominal type check alone is insufficient.

Supported containers are frozen dataclasses with enumerable port fields,
including nested dataclasses and keyword-constructible custom interfaces,
plain immutable ordered port tuples, and `PortVector`. Revalidate vector
width, tuple storage, and every leaf. Reject mutable, cyclic, unknown and
unsupported nested-bus shapes with the offending path. Handle top-level
`Port` and empty supported interfaces as covered by the tests.

The proposed public identity rule is one new endpoint per distinct public
interface path, including two paths that reuse the same export handle.
Each binding to the same local net retains the electrical equivalence.
This satisfies the currently tested separate-export identity contract and
aligns the graph inspection oracle with the interface-path model. Confirm
the repeated-handle policy before tightening its acceptance fixture.

## 4. Phase 2A — Scoped occurrence registration

The detailed [milestone 2A plan](circuit-dsl-milestone-2a-plan.md) specifies the
invocation-scoped registration mechanism, test-first sequence, capability
gates and exit criteria for this increment.

Implement a minimal, real `BlockBuilder` with its construction scope and
explicit context lifetime. Reuse the primitive allocation mechanism from
`circuit._core`, extending it for invocation provenance and contextual
addresses. Keep the generic definition and occurrence APIs independent of
the eventual internal organization of graph storage.

### Work

1. Define the active construction state and context manager transitions.
   Operations require an active builder. Context exit without an explicit
   successful build abandons construction. A builder that has successfully
   finalized cannot publish another block or modify the published declaration.
2. Implement the invocation-scoped definition hook and atomic registration
   described in §3. Reserve names only after successful validation.
3. Validate the occurrence data and its typed interface against independently
   traversed actual port fields. Retain the identity registry of immediate
   child endpoints for the next milestone.
4. Make direct detached instantiation remain valid. A detached handle is
   ineligible as a local wiring target, even if its name and address exactly
   match an active occurrence.
5. Add phase-specific positive and negative checker fixtures for exact
   `BlockBuilder.instantiate` inference, erasure at intentional protocol
   boundaries, and rejection of inappropriate definitions or hook result
   types. Exercise the actual implementation through its public API.

Use ordinary `TypeError` for unsupported kinds, `ValueError` for invalid
declarations and `RuntimeError` for invalid lifecycle operations, consistent
with the tests. More specific domain exceptions can derive from those bases
if concrete callers need them. Diagnostics should identify the violated rule
and relevant occurrence, terminal, net or interface path. Accidental
`AttributeError`, `KeyError` or `RecursionError` are implementation failures.

### Acceptance

- The same resistor specification instantiated twice under different names
  produces distinct occurrences and distinct terminal identities.
- A valid structural wrapper delegates to trusted construction and retains
  its exact return type.
- Duplicate names, malformed hooks, copied or cached occurrences, and
  mismatched typed-interface and inspection records fail atomically.
- A cached occurrence with the same requested name in a different builder
  is still rejected. Add a regression that bypasses the already guarded
  `dataclasses.replace` path by returning an existing valid occurrence.
- Nested and independent concurrent builder scopes remain isolated.
- Rejected operation-level construction leaves valid registered occurrences
  and an unused requested name intact.

Some existing integration tests require later `net` or `build` operations.
Keep them pending while adding focused registration assertions that can
exercise this milestone without incomplete graph behavior.

## 5. Phase 2B — Local nets, opens and exports

Implement the following local authoring operations from specification §§3, 5 and 6.

```python
def net(self, name: str, *endpoints: Port) -> Net: ...
def no_connect(self, endpoint: Port) -> None: ...
def expose(self, net: Net) -> Port: ...
```

Net names, occurrence names and interface field paths occupy separate local
namespaces. Net declarations retain their actual terminal membership. The
builder's endpoint registry determines eligibility and identity. Use a
per-endpoint assignment record for membership or deliberate open status.

Validate the entire operation before mutating its state. Reject empty nets,
duplicate names, repeated endpoints, endpoints already assigned to another
net or marked open, non-port inputs, detached or foreign endpoints, and
declaration-side export handles. Singleton nets are valid. Net and port
names have no implicit electrical meaning.

`expose` accepts an actual local net handle. Create a distinct declaration-side
export handle and record its binding to that net. Repeated exposures of one
net must remain representable. An unused export does not assign another
terminal or implicitly create a new net. Reject foreign or abandoned nets
and preserve net identity separately from its name.

### Acceptance

- Rejection of invalid wiring or exposure leaves the builder unchanged,
  including name availability and prior assignments.
- A terminal cannot simultaneously be wired and opened. Duplicate open
  declarations may be rejected or treated idempotently, with one recorded
  open assignment.
- Valid singleton nets, separate namespaces and explicit opens work.
- The same local names in separate builders never establish connectivity.
- Repeated export calls preserve their distinct handle identities and target
  binding.
- Positive and negative static fixtures exercise `net`, `no_connect` and
  `expose` with the intended argument and result types.

### Implementation results (2B)

The public `Net` value is immutable and identity-bearing. Local net and
occurrence names occupy separate dictionaries and share the nonempty,
dot-free local name convention. A net registration retains the exact net
handle, its original identity and its original endpoint tuple. The builder
validates the complete endpoint list against its immediate-child registry
before publishing a junction. The per-endpoint assignment dictionary
distinguishes a missing key (unassigned), a net (wired) and `None` (explicitly
open). Repeated open declarations are rejected without changing state.

Each declaration-side export is a fresh `Port` and the export registry
retains its exact handle, original identity and address, and the target net.
The temporary export address includes the local net name and allocation
index. Finalization will remap export handles to public interface paths.
The builder rejects foreign, detached, abandoned and forged handles,
including handles with copied identities. Its scope exit clears all
registration, assignment and export records.

The capability marker `requires_wiring` selects the new independent runtime
and typing contracts. Existing vector constructor tests using export
handles and closed-builder operation tests now enter the implemented gate
when they need only 2B. The build-dependent case retains
`requires_local_block`. All prior assertions remain.

Verification from the workspace root and the circuit package directory:

| Gate | Result |
|---|---|
| Implemented contracts | 347 passed, 213 deselected |
| Independent checker and harness contracts | 14 passed |
| Ruff | Passed |
| Full conformance | 347 passed, 213 failed (560 collected) |

The remaining 213 failures comprise 171 missing `build` operations, 34
missing `Block` imports, a broken barrier in the concurrent finalization
integration test, three recursive-definition cycle rejection cases scheduled
for milestone 3, and four full-DSL checker gates. All independent wiring
contracts pass.

## 6. Phase 2C — Finalization and local block reification

Implement `Block[P]` as a reusable immutable declaration, using the public
instance type and build signature demonstrated by the experiments.

```python
type BlockInstance[P] = Reified[Block[P], P]

def build[P](self, *, ports: P) -> Block[P]: ...
```

Extend the occurrence inspection surface described by the tests. A primitive
has an empty child, local-net, binding and open collection. A composite
occurrence carries its materialized local topology and child occurrences.
Use read-only inspection records with explicit structured addresses and
identity values. Keep `Block[P]` itself a definition without an exposed
occurrence `.ports` interface.

### Work

1. Validate assignment completeness. Every immediate child terminal must
   belong to exactly one local net or have an explicit open declaration.
2. Enumerate and validate the requested public interface, checking all
   exported handles against the active builder's recorded bindings. Capture
   the privately validated shape and binding records from §3. At this stage,
   immediate children may be primitives.
3. Freeze the entire validated local declaration as a reusable `Block[P]`.
   Successful finalization consumes the builder's construction lifetime.
   A failed finalization leaves the active builder available for repair.
4. Implement detached `Block.instantiate(name)` from the stored declaration.
   Allocate fresh child occurrences, local net identities and public endpoints.
   Reconstruct the nominal public interface and verify each field's exact
   endpoint association. The phase-3 builder extends this same mechanism to
   registering a materialized block as a child in a parent scope.
5. Preserve local nets, opens and bindings as inspection data. Keep effective
   electrical equivalence a consequence of the declared relationships.
   No simulator or physical representation is involved.

### Acceptance

- Incomplete or invalid builders publish no block. Closed builders and
  abandoned handles cannot mutate or enter another builder's declaration.
- A successful finalized block is reusable and stable after its construction
  scope exits.
- Public interface fields and read-only inspection agree on their actual
  registered endpoint identities and full contextual addresses.
- Empty interfaces, top-level ports, nested frozen dataclasses, ordered tuples
  and vectors reconstruct faithfully. Unsupported shapes and mixed-source
  scopes fail explicitly.
- A constructor that exchanges or replaces two endpoints cannot create an
  occurrence with inconsistent field bindings. A supported custom
  constructor preserves every expected field. A custom constructor refusing
  reconstruction must fail before an occurrence is published.
- Repeated instantiations have equal declaration topology and distinct
  occurrence, endpoint and net identities.

The audit identified an ambiguity around custom constructors that change
behavior according to the occurrence name. Build-time enumeration cannot
prove arbitrary future Python constructor behavior. Resolve this before
implementing reconstruction: the recommended policy is a stable
keyword-constructor contract, verified at finalization and after each
reconstruction, with explicit atomic rejection if a custom constructor
violates it. Strengthen the malicious-constructor fixture to prove that its
transforming branch is exercised, or that the supported reconstruction
contract prevents its effect. Align the test's permitted failure boundary
with the chosen contract so that an invalid reconstructed occurrence never
escapes, even when the violation is discovered during instantiation.

### Implementation results (2C)

A finalized `Block[P]` owns immutable primitive specification snapshots,
local net and open addresses, interface shape, and path-to-net bindings.
Trusted primitive specifications are captured as their concrete nominal
constructor and immutable field values, including scalar quantity
magnitudes. Materialization reconstructs these specifications and never
reinvokes a structural definition wrapper. Unsupported custom primitive
subclasses or mutable metadata fail explicitly at finalization. This allows
a caller's mutable wrapper or subsequent mutation of its source declaration
to have no effect on the captured block.

Supported interface shapes are ordinary frozen dataclasses with
keyword-constructible fields, plain ordered port tuples, and direct
`PortVector` members. A top-level port or empty interface is legal. The
template retains the shape and nominal class without retaining the original
interface instances or export handles. Ordinary instance allocation is
required for dataclasses to avoid cached objects being reused across
materializations. Custom constructors are probed at finalization and
independently checked after every reconstruction, with exact field paths,
handle identities, addresses, shape and class. A name-dependent constructor
can explicitly reject materialization if it changes the declared binding.
The malicious-constructor fixture now verifies that the transforming branch
is actually reached before accepting an error.

One fresh public endpoint is allocated per interface path, including
repeated uses of the same export handle. Different paths bound to the same
local net retain their shared binding. The block itself has no occurrence
interface. Every detached materialization creates fresh child and root
occurrences, public and child endpoints, and local nets.

A rejected finalization is repairable while the builder context remains
active. A successful finalization consumes the scope and releases all
registration state. Reentrant construction from a custom interface
constructor is rejected. Materialization of a finalized block is detached;
registration of composite children remains phase 3.

| Gate | Result |
|---|---|
| Implemented contracts (excluding hierarchy and full DSL typing) | 538 passed, 41 deselected |
| Independent primitive, scope, wiring, block checker and harness contracts | 18 passed |
| Ruff | Passed |
| Full conformance | 544 passed, 35 failed (579 collected) |

The full typing fixtures pass both checkers. The 35 outstanding failures
require composite registration and containment cycle rejection. The
two hierarchy snapshot regressions that permit explicit rejection are
still classified as hierarchical contracts.

## 7. Phase 2D — Voltage-divider vertical slice

Use the existing `voltage_divider` test fixture in
[`reference_circuits.py`](../circuit/tests/unit/reference_circuits.py) with the
now-real builder. It should read naturally as the original authoring example,
using two resistor definitions, three explicit local nets, three export
bindings, and an explicit build operation.

The independent local topology expectation is given below.

| Net | Terminal membership | Export |
|---|---|---|
| `vin` | `R1.a` | `vin` |
| `out` | `R1.b`, `R2.a` | `out` |
| `gnd` | `R2.b` | `gnd` |

Both resistors are separate occurrences, even when sharing a specification.
The local block contains exactly two child occurrences, three nets and
four assigned child terminals. There are no implicit grounds or opens.
Instantiate the block twice with the same root name and independently rebuild
the same declaration with identical inputs. The topology and contextual
addresses must agree while the identities remain disjoint.

Pass the divider's typed factory return and its `BlockInstance[DividerPorts]`
inference checks. Execute the component integration tests, scope and local
graph contracts, and applicable interface tests. Promote the local-block
capability into the implemented test gate only after this complete vertical
slice and the milestone's relevant rejection tests pass.

### Verification of the local vertical slice (2D)

The independent voltage-divider reference topology tests pass, alongside
primitive integration, local topology and supported interface contracts.
The executable [electronics voltage divider](../electronics/circuits/voltage_divider.py)
now returns `Block[DividerPorts]`, invokes detached materialization twice
with the same root name, checks the actual local net membership and export
bindings, and verifies independent identities. Both required checkers and
Ruff pass for the example. The local-block capability is promoted into the
implemented-contract gate.

## 8. Phase 3 — Hierarchical composition

Extend the validated immutable template model to allow finalized child
blocks to be instantiated as immediate children in their parent. Reuse the
primitive and local block validation rather than creating another composition
path. Coordinate nested allocation contexts and child scope isolation.

### Work

- Preserve deterministic contextual occurrence addresses and fresh scoped
  identities at every level. Private descendant endpoints and local nets
  remain inspectable but are ineligible for wiring or exposure from a parent.
- Bind the child instance's public endpoints to its own local net declarations
  through the captured interface paths. A parent may connect two separate
  local nets to two aliased child ports. Preserve both parent declarations
  and the child's binding relationship so a consumer can resolve the resulting
  equivalence.
- Materialize finalized templates using iterative traversal or an explicit
  stack, supporting finite hierarchy independently of Python recursion depth.
  Distinguish structural cycles from finite electrical feedback. Detect active
  definition re-entry and implement a documented resource policy for opaque
  user-defined hooks that continually produce new recursive definitions.
  Such hooks must fail explicitly before Python's recursion failure. Avoid
  reintroducing the prototype's fixed 128-level limit on ordinary finite
  materialized hierarchy. The exact resource budget remains an implementation
  decision to verify against the finite and unbounded-expansion fixtures.
- Materialize from captured validated child declarations. A custom mutable
  factory changing its original inputs after finalization must not add a
  terminal, alter a nominal value or change a binding in the parent.
- Verify structural third-party delegation using both primitive and composite
  hooks, including factories that themselves create nested builders.
- Reuse the existing read-only inspection contract to derive independent
  topology snapshots and effective electrical equivalence in tests.

### Acceptance

The hierarchy portion of the graph and interface suites must pass. It covers
the following cases.

- The pass-through decoupler, whose separate public power entries bind the
  same internal net, interpreted correctly in a parent with separate local
  groups.
- Cascaded dividers and the Wheatstone bridge, whose repeated local names
  remain isolated and whose hierarchy is independently inspectable.
- Private descendant and foreign-scope access rejection.
- Same-name ground isolation, finite electrical feedback, self/mutual
  structural recursion rejection, unbounded fresh-definition rejection and
  finite containment to at least the existing depth-140 fixture.
- Repeated identical builds, nested builders, concurrent builder isolation,
  same-name cached occurrences and mutable-factory snapshot regressions.

The DSL preserves local topology and alias bindings. The existing independent
test-side algorithms compute effective electrical equivalence. Introduce a
reusable production flattening utility only when a consumer needs it.

### Implementation results (3)

A finalized block stores composite child declarations as references to
already finalized immutable `Block` definitions. The original factory is
never called during subsequent materialization. Composite instantiation
publishes one trusted allocation receipt for the root to the current
invocation frame. Descendant receipts remain attached to that root for
independent validation and never become immediate registrations in the
parent scope.

Materialization uses an explicit postorder stack and an active set of
block definition identities. Reusing a definition in a separate sibling
branch is legal. Re-entering a definition on its active containment path
fails with a domain error. The traversal supports depth 140 even when the
Python recursion limit is temporarily reduced to 100. The validation pass
also operates iteratively. It checks each recorded nominal interface shape,
actual field and inspection handle, occurrence identity, contextual
address, local net membership, opens and public bindings. Local assignments
are independently checked against the exact immediate-child endpoint set
throughout the tree.

Opaque structural definition hooks share an invocation-specific context
chain. Re-entry of the same active definition is rejected, including mutual
recursion. A budget of 64 simultaneously active hooks bounds expansion
through continual allocation of fresh recursive factories. The budget
applies to executing Python hooks and does not constrain already finalized
finite containment. Frame state is restored on success or failure, and an
inactive copied context cannot conceal an active recursive ancestor. A
direct Python recursion failure inside an opaque hook is converted into
an explicit declaration error with the original exception as its cause.

The hierarchy regression suite additionally checks same-name cached
composites, maliciously changed descendants and interfaces, corrupted
template assignments and containment, private descendant provenance,
mutable delegating factories, shared definitions and budget recovery.

## 9. Phase 4 — Full declaration conformance

Run all twelve reference circuits and their independent topology oracles
from the conformance suite. They cover technology/interface restrictions,
abstract active elements, feedback, hierarchy, alias relationships and the
parameterized DAC interface.

The complete required mypy and Pyright positive/negative acceptance suites
must pass through the genuine production public API. Confirm the expected
diagnostic categories and locations. Checkers must have no unexplained errors
in imported production sources. Include the architecture and package tests.

Address remaining audit coverage gaps in the relevant phase rather than
inflating scope indiscriminately. Prioritize the following cases.

- Strengthen the actual typed-field-to-inspection oracle and reject duplicate
  path records, including when aliases share a net.
- Isolate same-name cached and detached provenance tests from unrelated
  errors. Require a known-good supported custom definition alongside
  adversarial custom definitions.
- Check mixed primitive and composite substitutions in reference timer and
  amplifier factories, and exact ordered DAC terminal bindings.
- Add negative `no_connect` argument and occurrence-as-definition typing
  cases where missing. Keep independent component and interface constraints.
- Check that every test-specific API choice remains aligned with the
  specification, particularly concrete inspection fields, exception
  categories, finite-expansion policy and public alias behavior.

Keep the two required checker gates and optional checker observations as
established by the experiments. The full conformance command becomes the
mandatory gate when this phase passes. Remove obsolete pending selections
and retain the reference fixtures as regression tests.

### Verification results (4)

The complete declaration conformance suite passes, including the twelve
reference circuit families and their independently specified topology
expectations. The reference oracle checks actual port field references
against exact inspected handles, unique net identities within a tree, and
independent net identities across repeated materializations. The timer
fixture exercises all-composite and complementary mixed substitutions.
The scope, wiring and block fixtures retain the negative static argument
and mutation checks and all full typing fixtures continue to pass.

| Gate | Result |
|---|---|
| Full circuit conformance, workspace and package directories | 598 passed |
| Complete mypy and Pyright positive and negative fixtures | Passed |
| Ruff | Passed |
| Executable voltage-divider example | Passed |

Full conformance replaces the previous partial implemented-contract
selection as the regression gate. Capability markers remain useful for
focused testing. Consumer integration remains driven by an actual electronics
experiment.

## 10. Phase 5 — Consumer integration

After declaration conformance, choose consumer work based on an actual
electronics experiment. Start with the smallest use case requiring an
interpretation of finalized topology. Preserve the distinction between
logical terminals, physical pins, simulator model pins, device under test and
test bench.

Consumers resolve effective net equivalence, references, models, physical
realization and experiment-specific parameters. A valid abstract declaration
may be unsupported by a consumer and must receive an explicit diagnostic.
Electrical behavior, ratings, convergence, safety, physical connectivity and
measurement accuracy require their own independent evidence.

## 11. Decisions to record as implementation proceeds

The following are proposed implementation choices, not changes to the
approved v0.1 semantics. Record the selected contract and evidence in the
relevant implementation milestone, and seek owner approval for changes to
public domain meaning.

| Decision | Proposed starting point | Resolve by |
|---|---|---|
| Definition construction context | Per-invocation trusted allocation frame, preserving the name-only typed hook | 2A |
| Custom definitions | Support delegation to trusted immutable declarations, with explicit failure for unsupported allocation or mutable declaration shapes | 2A, 2C |
| Local validation errors | Type/value errors for declaration violations, runtime errors for builder state | 2A |
| Builder retry policy | Atomic recoverable operation and finalization failures, one-shot successful build and scope abandonment on exit | 2A–2C |
| Interface reconstruction | Verified field-to-endpoint mapping, including after supported custom keyword constructors, with explicit failure on violation | 2C |
| Repeated export handle | Distinct public endpoint identity per path, preserving aliased net binding | 2C |
| Scope identity and equality | Instance identity for occurrences and port handles, contextual addresses for inspection and independent topology equivalence | 2A–3 |
| Finite expansion | Iterative finalized-template materialization, active custom-hook cycle detection and documented resource policy | 3 |
| Test capability gates | Explicit capability markers while work is incomplete, with full conformance promoted at milestone 4 | Before 2A |

The full audit is retained in [the experimental evidence](experiments/README.md).
This plan is the working implementation sequence. The historical experiment
reports retain their original prototypes, findings and limitations.
