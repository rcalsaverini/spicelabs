# Circuit conformance-suite audit and revised analysis

> Historical audit of the conformance suite at `e1263c7`. The
> [implementation plan](../circuit-dsl-implementation-plan.md) incorporates
> the findings and the subsequently merged primitive implementation.

Audit of commit `e1263c7` (`Add a test suite for the typed circuit DSL`), which
adds 17 files / 6,108 lines and 423 test cases under `circuit/tests/` (424
collected total including the pre-existing `test_package.py`). This is a
read-only review of the tests and their contract; no test or implementation
file was modified.
The centralized experiment analysis is [`REPORT.md`](REPORT.md); this document
records how the new acceptance suite changes that analysis and what issues were
found in the suite itself.

## 1. Baseline and inventory

Repository state at audit time:

- `main` is one commit ahead of `origin/main`: `e1263c7` adds only the test
  suite. The suite is committed and tracked.
- Untracked work-in-progress files
  `core.py` (the work-in-progress predecessor of the implemented `_core.py`),
  [`interfaces.py`](../../circuit/src/circuit/interfaces.py) and
  [`components.py`](../../circuit/src/circuit/components.py) exist, but
  [`__init__.py`](../../circuit/src/circuit/__init__.py) exports nothing and no
  builder/block runtime exists. They were treated as WIP, not as evidence that
  tests are wrong.
- `docs/experiments/` remains untracked.

Command and baseline:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  uv run --locked pytest circuit/tests -q --tb=short
```

Result: **424 tests collected; 420 failed, 4 passed** in about 9 seconds. All
416 runtime-test failures begin with missing public API/imports
(`circuit.ResistorSpec`, `circuit.BlockBuilder`, etc.). The four static-gate
failures are assertion failures: positive/negative runs see missing exports and
also WIP-source diagnostics when `SOURCES.rglob("*.py")` is checked strictly
(for example cross-module private helper use and untyped validation
parameters). The four passing tests are the pre-existing package import smoke
test, the AST import-boundary test, and the two independent checker harness
smoke tests.

| Module | Collected | Baseline | Primary contract |
|---|---:|---|---|
| `unit/test_dsl_components.py` | 218 | 218 failed | 18 primitive specs, interfaces, quantities, validation, trusted `Reified` |
| `unit/test_dsl_interfaces.py` | 74 | 74 failed | `PortVector`, interface traversal/reification, provenance, constructor contract |
| `unit/test_dsl_graph.py` | 90 | 90 failed | Identity, scope, names, nets/opens, hierarchy, lifecycle, concurrency, depth |
| `unit/test_reference_circuits.py` | 34 | 34 failed | All twelve §14 circuits, topology/effective-connectivity oracles, rebuilds |
| `unit/test_dsl_typecheck.py` | 6 | 4 failed, 2 passed | Locked mypy/Pyright positive/negative gates and harness self-test |
| `unit/test_dsl_boundaries.py` | 1 | passed | Forbidden dependency imports in `circuit/src` |
| `unit/test_package.py` (pre-existing) | 1 | passed | Package import smoke test |

The static suite contains four positive fixture modules and four negative
fixture modules with **391 `# E[...]` markers**
(`negative_component_matrix.py` 269; `negative_core.py` 56;
`negative_components.py` 41; `negative_factories.py` 25).

## 2. What the suite establishes

### 2.1 Runtime builder and graph contract

`test_dsl_graph.py` is a strong, largely independent runtime oracle. It pins:

- Public inspection on every occurrence: `path`, hashable `identity`,
  `definition`, typed `ports`, and read-only tuples `children`, `nets`,
  `local_ports`, `port_bindings`, `opens`; `Port.address`/`identity`; `Net.name`/
  `endpoints`; interface paths of `str` names and `int` bus positions.
- Occurrence identity: fresh identities per instantiation; **identity-based
  equality** (`first != second` for two empty same-name occurrences);
  deterministic addresses that are not identities; definition object identity
  for reused `Block`.
- Builder ownership: local namespaces for occurrences/nets/interfaces; unique
  names; repeated/overlapping endpoint rejection; foreign, abandoned, detached,
  descendant/private and export-role rejection; immediate-child terminal
  ownership; empty-net rejection and singleton acceptance; no-connect
  conflict/duplicate handling; complete terminal status at finalization;
  intentional opens preserved and isolated.
- Lifecycle: context manager required for construction; no implicit build;
  premature use recoverable; re-entry rejection; one-shot builder after
  successful build; failed finalization must not publish a partial graph
  (poison or repair both allowed); closed/aborted handles unusable elsewhere;
  nested builders isolated; concurrent independent builders thread-isolated.
- Topology: local junctions and child-alias equivalence are preserved in
  declaration inspection and resolved only by a consumer-side oracle; same
  names/grounds do not imply global connectivity; finite feedback is legal.
- Trusted construction: `dataclasses.replace` must not forward construction
  authority to forge a definition/interface pair, clone identity inconsistently,
  or retarget a registered port; hook results with forged/foreign/invalid typed
  interface leaves or truncated `local_ports` must be rejected; cached hook
  occurrences must not be registered twice; mutable custom definitions must be
  snapshotted or explicitly rejected after finalization.
- Depth/finiteness: finite generated containment to **depth 140** must
  materialize; cyclic/unbounded definition expansion must fail without
  `RecursionError` and within the probe's 1024-call bound; active state must
  clean up so later independent builds succeed.
- Hypothesis property test over 40 disjoint-junction/open partitions (both
  declaration orders).

Measured gaps in the earlier T07 prototype against these tests:

| Behavior | T07 prototype result | Conforming consequence |
|---|---|---|
| Depth 140 finite nesting | Rejected at fixed depth 128 | Fixed 128 cutoff invalid; iterative/expanded resource policy required |
| `replace` forged definition/ports | Accepted/preserved trusted token | Authority must be non-forwardable; hook results must be provenance-validated |
| Two empty same-name occurrences | Compare equal (`identity` excluded from dataclass comparison) | Occurrence equality must be identity-based |
| Mutable definition width/resistance changed after build | Rebuilt topology/value drift | Freeze/snapshot template state or reject unsupported definitions |
| External frozen definition delegating to a `Block` | Accepted and correctly rooted | Keep support; context-local propagation works |
| Retargeted port passed to `Builder.net` | Rejected by registration check | Keep full owner/address/identity validation |

### 2.2 Interface and reification contract

`test_dsl_interfaces.py` requires:

- `PortVector` exact built-in `int` width >= 1, exact plain-tuple storage,
  cardinality, positional/keyword construction, immutability, specialized alias
  validation, and revalidation of mutated frozen instances at finalization.
- Supported shapes: top-level `Port`, empty/plain tuples, `PortVector`, frozen
  dataclasses (including inherited fields, `slots=True`, `kw_only=True`, empty
  and custom keyword-only `__init__`), nested dataclass/tuple/vector paths.
- Rejected shapes: scalar metadata, mutable dataclasses/fields, mappings
  (including immutable `MappingProxyType`), arbitrary iterables, tuple
  subclasses/namedtuples, nested container-of-container buses, `init=False`
  fields, required `InitVar`, non-dataclass structural objects, cycles; arbitrary
  iterables must not be consumed.
- Projection consistency: typed fields, ordered `local_ports` (every interface
  path, same handle objects; order asserted in several tests but flattened to a
  dict in `_assert_projection`) and `port_bindings` (every path; order not
  asserted in interface tests) must agree;
  `Port.address == (*occurrence.path, *interface_path)`; repeated shared
  handles may use a corresponding path as canonical address.
- Exact concrete nominal type preservation, including inherited and same-shape
  distinct dataclasses.
- Separate `expose` calls yield distinct public endpoint identities; repeated
  use of one export handle must preserve every binding, with canonical-handle
  or per-path identity policy both allowed by the README.
- Foreign exports with colliding local net names must be rejected at
  finalization; mixed-scope nets must not merge.
- Constructors that swap, duplicate or replace endpoint bindings during
  reification must either be rejected at build or reify consistently.

### 2.3 Component and quantity contract

`test_dsl_components.py` expands T04 to the complete initial vocabulary:

- 18 primitive definitions and their exact interface types/terminal sets:
  resistor, inductor, four capacitor variants, diode, NPN/PNP, lamp, ideal and
  physical op-amp, ideal and physical comparator, NE555, timer latch, output
  buffer and controlled sink.
- Value/copy semantics, immutable metadata, unknown optionals exactly `None`,
  exact optional fields (`rated_power`, `rated_voltage`, `max_reverse_voltage`,
  `max_forward_current`, `part`, `dielectric`, `tolerance`).
- Constructible `CapacitorSpec`/`ElectrolyticCapacitorSpec` metadata bases with
  no callable `instantiate`; concrete variant hooks; technology/polarity
  independence; exact aliases with non-callable/non-`isinstance` behavior
  (`TypeAliasType` is the natural representation, but the tests do not assert
  that runtime class).
- Real `dimensional` quantities: wrong dimension/bare number/`bool`, zero,
  negative, non-finite magnitudes, wrong ratings and invalid tolerances
  rejected; nominal arithmetic dimensions preserved.
- **Raw public `Reified(name=..., definition=..., ports=...)` must fail for all
  calls including a matching resistor pair**; failed raw construction must not
  disturb a real occurrence. This conflicts with T04's earlier prototype, which
  allowed matching direct construction.

### 2.4 Reference circuits

`reference_circuits.py` implements all twelve §14 circuits plus the §7/§10/§11
helpers (`pass_through_decoupler`, `divider_for_values`, `cascaded_dividers`).
The audit found **no incorrect expected topology, net membership, orientation,
or effective-connectivity group**. The test module uses:

- Independent `ExpectedBlock` facts and manual hierarchical group sets rather
  than production flattening or snapshots.
- Three materializations per reference (two from one block, one from a freshly
  reconstructed block), asserting exact topology, bindings, opens, child
  identities, and pairwise-disjoint occurrence/port identities.
- R-2R widths 1, 2, 4, 7, 8 and 16 with an independently derived incidence
  formula; invalid widths 0, -1, `False`, `True`, 4.0 rejected.
- Half-/full-wave alias distinction, pass-through alias propagation, feedback,
  composite active substitutions, 555 internal ladder/comparator/latch topology
  and internal clock topology.
- Nested builder use inside factories and direct detached `Block.instantiate`
  outside any builder.

The fixture also adds test-only authoring extensions: `r2r_ladder_generic`,
overloaded `r2r_ladder` (1/4/8 + fallback), `ne555_functional_from`, and
composite wrapper blocks. These are fixture declarations, not required public
exports, except for the aliases/interfaces/specs they import.

### 2.5 Static typing gate

The audited static suite consists of four positive modules, four negative
modules (391 markers), `contract_helpers.py`, and `reference_circuits.py`
checked as a source. It pins 71 public names, explicit covariance/read-only
fields, non-callable/non-`isinstance` alias behavior (not the specific
`TypeAliasType` representation), exact occurrence/spec/interface types, active
aliases, complete component vocabulary and fields, builder signatures, and
literal-width fixture behavior.

Key audit result (audit-reported; the mirror and raw output were not retained,
so it is not independently reproducible from the tree): an isolated `/tmp`
mirror built from a snapshot of the
untracked WIP sources plus a minimal conforming `Block`/`BlockBuilder`/`Net` and
public exports passed all six *test cases* (two positive, two negative, two
harness; i.e. four substantive fixture gates) under the exact copied harness
(mypy 2.4.1 and Pyright 1.1.414; 5.09 s). All **391 negative markers** were
reported to produce diagnostics on their exact marked lines with codes inside
the marker alternatives (or the Pyright unknown-type followup allowlist), with
no unmarked diagnostics. This is audit evidence for satisfiability and marker
soundness, not a retained proof; it does not mean the current package passes.

The suite deliberately tests only the two required checkers, pinned exactly to
`uv.lock`; ty/basedpyright/Pyrefly/Zuban are not part of its gate. The
experiment reports' optional-checker evidence remains valid as informational
evidence, not as acceptance criteria.

## 3. How the new suite revises the prior analysis

| Prior conclusion | Revised conclusion from conformance suite |
|---|---|
| T07's implemented depth-128 cutoff is acceptable (T07 itself already recommended iterative/configurable expansion) | **Invalidated.** Finite depth 140 must work; no fixed low cutoff. Infinite fresh expansion must fail without `RecursionError` within 1024 hook calls. Use iterative materialization with an explicit resource policy, or a carefully justified configurable bound (>140, <=1024). |
| T07's `_trusted` token field is sufficient pairing protection (T01 already called its own token a non-security compromise) | **Superseded for copy paths.** `dataclasses.replace` forwards token fields, so T07's token can be reused; raw T01 construction was already guarded but raises `RuntimeError`. Authority must be non-forwardable (e.g. required `InitVar`, private capability, or explicit copy/replace hooks), and builder must also validate occurrence typed-port leaf provenance against `local_ports`/scope. |
| T07 occurrence classes retain identity semantics | **Report claim was inaccurate.** T07 excluded identity from comparison. Conformance requires identity-based occurrence equality (empty same-name occurrences unequal). `Block` structural equality remains optional. |
| T04 matching direct `Reified` construction is an accepted limitation | **Superseded.** Public `Reified(name, definition, ports)` must fail for all untrusted calls, including matching pairs. Trusted construction is required. |
| T07/T05 immutable templates may retain live child definition objects | **Superseded for custom definitions.** Finalized blocks must freeze/snapshot custom definition topology and nominal values or reject unsupported/mutable definitions; cached hook occurrences must not be re-registered. |
| T08 interface-relative `EndpointId.address`/`Port` surface | **Superseded for public API.** Public `Port.address` must be full contextual tuple `(*occurrence.path, *interface_path)`; `identity` hashable; `local_ports`/`port_bindings` contain every interface path (order only partially enforced by tests; see §4.2). T08 traversal can keep internal relative paths but must expose the T07-compatible surface. |
| T08 keyword reconstruction + concrete type check is sufficient | **Insufficient.** Must verify reconstructed field bindings against expected paths/handles. Transforming constructors must be rejected or defensively re-bound; mixed-scope/foreign exports must be rejected before reification; vectors must be revalidated at finalization. |
| T07 row 26/partial reference coverage; remaining §14 circuits need oracles | **Superseded.** All twelve §14 circuits have independent topology/effective-connectivity/rebuild oracles. The conformance gate is much broader than the earlier disposable runtime prototypes. |
| T04 omitted lamp and §14.11 active interfaces; they were probe stand-ins | **Superseded.** Lamp, timer latch, output buffer, controlled sink, physical op-amp/comparator specs/interfaces and exact active occurrence aliases are required public API. T04's `NE555Functional`/`Composite*Spec` stand-ins are not required. |
| T05/T03 literal-width workaround was a recommendation/probe | **Adopted by the fixture.** `reference_circuits.r2r_ladder` uses overloads 1/4/8 + generic fallback and a raw `r2r_ladder_generic`; the builder path is tested. This is fixture authoring convention, not a public `circuit` export requirement. |
| T06/REPORT recommended retaining a `DACPorts` generic default | **Optional only.** The suite explicitly does not require it and uses constructor inference without it. Spec §5.3 has no default; adding one is an extension, not conformance. |
| T05 minimal builder with validation delegated to T07/T08 is sufficient for the public suite | **Superseded.** The public builder must integrate full scoped graph validation, interface provenance/reification, lifecycle/atomicity, trusted construction, and custom-definition policy. |
| Experiment evidence spans six tools | **Conformance gate narrowed.** The prior experiment reports already treated ty/basedpyright/Pyrefly/Zuban as informational. The circuit suite formally gates only mypy and Pyright; optional checkers remain experiment/CI observations unless the owner promotes them. |
| T08 `Port` and T07 `Port` models can remain separate | **Must integrate.** Use T07's public inspection/handle model as the outer surface and T08's strict traversal/container/constructor rules inside it. |

Additional test-resolved choices: separate `expose` calls produce distinct
public endpoint identities; failed finalization may poison or permit repair but
must not publish; duplicate `no_connect` may be rejected or idempotent but must
not duplicate opens; unused `expose` handles are tolerated; one-shot construction
after successful build is required; empty/`None`/non-string names rejected;
actors accept custom keyword-only interface constructors; detached
`Block.instantiate` must work; nested/concurrent builders must work; finite
feedback is legal.

## 4. Test and contract issues found

None of these invalidates the suite's core oracles, but the owner should decide
them before treating green tests as final conformance.

### 4.1 Contract inconsistencies / high priority

1. **Exception base classes are under-specified against the README.** The
   README says the domain exception hierarchy is an implementation choice,
   while component/interface tests accept only `TypeError`/`ValueError` for
   construction/trust failures and graph tests accept `(ValueError, TypeError,
   RuntimeError)` and require selected message fragments. A hierarchy deriving
   from `ValueError`/`TypeError` satisfies the tests; an unrelated base or
   T01's `ConstructionError(RuntimeError)` would fail. The message checks align
   with spec §12's SHOULD ("identify scoped occurrence/terminal, net name and
   rule"), so the main gap is base-class policy. Decide either (a) a public
   base exception policy deriving from the accepted bases, or (b) broaden
   tests/README. At minimum document that `AttributeError`/`KeyError`/
   `RecursionError` are not valid domain outcomes.
2. **Malicious-constructor test assumes an unasserted path convention and
   disallows instantiate-time rejection.** In
   `test_interface_constructor_cannot_change_endpoint_binding_during_reification`,
   the `duplicate`/`replace` branches fire only when
   `self.a.address[:1] == ("ROOT",)`; the test never asserts `root.path ==
   ("ROOT",)` or that the malicious branch ran. It also wraps only
   `builder.build(...)` in rejection, not `block.instantiate("ROOT")`.
   A build-time probe cannot detect a path-conditioned constructor without
   executing it under the occurrence root. Either define a supported-constructor
   contract (e.g. verified binding projection + trusted field-setting fallback,
   or rejection of transforming/custom `__post_init__` constructors) and assert
   the branch, or allow instantiate-time rejection as the README's
   "unsupported constructor" policy suggests.
3. **Depth policy is under-specified and the tests permit an arbitrary cutoff.**
   T07's 128 cutoff fails depth 140, but any bound in `(140, 1024]` can satisfy
   both finite and infinite-fresh tests. The spec does not define a numeric
   limit. Document the resource policy and prefer iterative materialization;
   strengthen cycle tests to distinguish exact re-entry detection from generic
   depth exhaustion if that distinction matters.
4. **Repeated same-export-handle policy conflicts with the graph oracle.**
   README/interfaces tests allow a repeated export handle to share one canonical
   identity; `test_dsl_graph.assert_well_formed` assumes one unique identity per
   `local_ports` path and exact address per path. No graph test currently reuses
   one expose handle, so the conflict is latent. Align the oracle or restrict
   the policy.
5. **Several provenance/finiteness tests can pass vacuously.** If authority is
   made non-forwardable (e.g. required `InitVar`), `replace`-attack tests reject
   before reaching builder validation; if plain-class custom definitions are
   rejected wholesale, recursive/cached/mutable-definition tests can pass
   without exercising their target logic. The README explicitly permits
   rejecting unsupported custom definitions, but then §8.2's structural
   `Definition` contract is only demonstrated for frozen dataclass wrappers.
   Define the supported custom-definition policy and add at least one
   non-`replace` provenance attack if builder-level validation is required.
   Similarly, the `"detached"` case in
   `test_wiring_rejects_every_nonlocal_or_nonendpoint_role` falls back to a
   foreign port if direct `spec.instantiate` is rejected, so detached-handle
   rejection is not guaranteed to be exercised.

### 4.2 Oracle/coverage weaknesses

1. **Reference oracle:** converts ordered `local_ports`/`port_bindings` to
   dicts/sets (order not enforced outside R-2R bits); checks `definition ==`
   rather than identity; several composite/substitution/host tests omit
   `assert_definitions`; 555 substitution replaces all five primitives at once
   and reuses one comparator object; `assert_ports` assumes unique public
   identities; `VoltageRegulatorPorts` is unused dead fixture code;
   `at_path` supports only flat dataclass/`PortVector`; `import_module` relies
   on pytest prepend import mode; `Block` definition object identity not
   asserted.
2. **Graph oracle:** `assert_well_formed` verifies `port_bindings` only for
   `Block` definitions. For those occurrences (including root) it does require
   `port_bindings` keys to equal `local_ports` keys and values to name existing
   nets, but it does not check typed `ports` fields, non-`Block` bindings or
   endpoint class membership; `equivalence_groups` can collapse paths sharing
   identity; Hypothesis covers flat resistors only; boundary test scans only
   AST imports (not dynamic imports/dependencies).
3. **Component tests:** tolerance invalid matrix lacks `False` (range check
   rejects `True` alone); base capacitor positive metadata only covers
   `capacitance` (rated_voltage/tolerance positives missing); non-finite test is
   satisfied at the dimensional layer before component validation; multi-
   terminal interface/local_ports order is not asserted; runtime alias/non-
   constructibility sampling covers 5 of many aliases; equal-value equality is
   tested broadly for all 18 specs and 10 metadata cases, while
   inequality/different-value/tolerance-sensitive equality is resistor-only;
   `NE555Spec` default part, `InductorSpec` optional ratings, and `BJTSpec`
   constructibility remain open.
4. **Interface tests:** `opens` diamond check is count-only; cycle rejection can
   occur via invalid field types before cycle detection; occurrence/export
   identity disjointness is under-asserted; `_assert_projection` uses dicts and
   can miss duplicate records unless sequence order is separately asserted;
   unsupported-container tests conflate construction-time and finalization-time
   rejection; post-build interface mutation and constructor type changes are not
   covered.
5. **Static harness:** 269 matrix markers broadly allow `arg-type|type-var`;
   diagnostic messages are not checked; missing negative coverage includes
   `no_connect` wrong types, `BlockInstance` as a definition, and
   `requires_bjt`/`accepts_resistor_def`/`accepts_bjt_def` wrong-family uses.
   Occurrence-as-definition is covered for matrix `accepts_*_def` consumers;
   `requires_electrolytic` P-bound failure is exercised on non-two-terminal
   occurrences but not isolated from the D mismatch. Harness smoke does not
   exercise alternative codes/followups/multi-diagnostic lines/version
   mismatch. The positive gate runs every module under `circuit/src` in strict
   mode, so internal style (private cross-module helpers, unused functions,
   untyped validation helpers) is part of the static contract.
6. **API pins beyond spec text:** the concrete inspection record names/types,
   one-shot builder / premature-use recoverability / unused-expose tolerance /
   empty-name rejection, definition object identity, exact active spec/alias
   names and fields, non-callable/non-`isinstance` alias behavior (the specific
   `TypeAliasType` representation is *not* asserted), exact concrete runtime
   types, `not hasattr(spec, "ports")`, and constructor custom-keyword support
   are now test contract. The README documents some but not all; §13/§16.2 still
   defer inspection representation. Either promote them in the spec/README or
   make tests less implementation-pinning.

## 5. Recommended test/contract actions

Priority order for owner review (not applied here):

1. Reconcile the exception base-class policy (README + component/interface/graph
   base classes or broader acceptance); message context aligns with spec §12
   SHOULD and does not need removal.
2. Clarify and align the transforming-constructor contract; assert the malicious
   branch fires or allow instantiate-time rejection; state whether custom
   `__post_init__` is supported.
3. Document the finite-expansion/resource policy and iterative materialization;
   replace the arbitrary 128/140 relationship with a stated budget.
4. Reconcile repeated-export-handle policy between README/interfaces and
   `assert_well_formed`; define whether unused exposes/invalid names/one-shot
   lifecycle are normative.
5. Decide supported custom definitions; if builder provenance validation is
   required beyond non-forwardable authority, add a non-`replace` forgery test.
6. Strengthen reference assertions (order, definition identity, missing
   `assert_definitions`, mixed/asymmetric 555 substitutions, exact tuples) and
   remove dead fixture code/stale docstring; document import-mode dependence.
7. Strengthen component/matrix coverage (`False` tolerance, base metadata,
   multi-terminal order, alias sample, error message contracts) and add missing
   static negatives if desired.
8. Keep optional checkers as experiment/CI observations unless explicitly
   promoted; `test_dsl_typecheck` should remain the required static gate.

## 6. Audited commands and read-only status

Commands run by the lead and audit agents (all read-only; no test or source
files edited):

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  uv run --locked pytest circuit/tests --collect-only -q
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  uv run --locked pytest circuit/tests -q --tb=short
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  uv run --locked pytest circuit/tests/unit/test_dsl_typecheck.py \
  -k harness -q -p no:cacheprovider
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  uv run --locked pytest circuit/tests/unit/test_dsl_components.py -q
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  uv run --locked pytest circuit/tests/unit/test_dsl_interfaces.py -q
```

Baseline outcomes: 424 collected; 420 failed / 4 passed; checker harness smoke
2 passed; components 218 failed; interfaces 74 failed; graph 90 failed;
reference 34 failed. The audit-only isolated conforming typing mirror was
reported to pass six test cases (positive, negative and harness under mypy and
Pyright) and all 391 markers; it was not retained, so that result is
audit-reported rather than reproducible from the tree. `git status` showed no
changes to tracked test or production files; only the pre-existing untracked
WIP source modules and `docs/experiments/` were present.
