# T07 — Runtime graph, identity, scope, and builder lifecycle validation

Task scope: [`SCOPE.md`](SCOPE.md); specification
[`docs/circuit-dsl-spec-v0.1.md`](../../circuit-dsl-spec-v0.1.md), especially
§§3, 4, 5.2–5.3, 6, 7, 10, 11, 14.1, 14.9, 15.3 and 16.1–16.2; common
checker contract in [`../README.md`](../README.md).

This directory contains a **disposable prototype and runtime probe**, not
production DSL code. No files outside `docs/experiments/T07-runtime-graph/`
were modified.

## 1. Outcome summary

- **All 26 §15.3 rows are exercised.** 22 are fully owned by T07 and pass;
  rows 20–22 are implemented and pass in the T07 minimal subset with full
  interface-container ownership belonging to T08; row 24 passes for DSL
  validity and for an explicit-failure probe-local consumer stub, while a real
  simulator/adapter consumer is not owned by T07.
- **Runtime probe: 691 assertions and 67 expected-rejection checks passed**
  (0 failures, exit 0). The probe uses independently derived expected counts,
  topologies, identities, paths and exception context, not snapshots of the
  prototype.
- **Static API sanity: all six checkers passed** the positive and 13 negative
  fixtures, and also passed the `runtime_model.py` module directly:
  mypy 2.4.1 (required), Pyright 1.1.414 (required), ty 1.5.0,
  basedpyright 1.40.2, Pyrefly 1.5.3, Zuban 0.11.2.
- **Static tools do not prove graph invariants.** They only validate the typed
  public surface and fixture behavior; every identity, namespace, scope,
  finalization, cycle and reference-topology claim rests on runtime assertions
  in `runtime_probe.py`.

## 2. Commands and environment

Executed from the repository root on Python **3.14.10** with **uv 0.13.13**:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  PYTHONPATH=docs/experiments/T07-runtime-graph \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T07-runtime-graph/cases/*.py \
  --json docs/experiments/T07-runtime-graph/results/checkers.json

UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T07-runtime-graph \
  uv run python docs/experiments/T07-runtime-graph/runtime_probe.py
```

Additional API-module sanity run:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  PYTHONPATH=docs/experiments/T07-runtime-graph \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T07-runtime-graph/runtime_model.py \
  --json docs/experiments/T07-runtime-graph/results/model-checkers.json
```

Raw outputs (ignored by git, like the other experiments):

- `results/checkers.json`, `results/checkers.txt` — final six-checker run.
- `results/model-checkers.json`, `results/model-checkers.txt` — model module run.
- `results/runtime.txt` — full runtime probe output and exception inventory.

`py.typed` was added **inside this T07 directory** so that the final shared
`pyrightconfig.json` (which no longer suppresses missing stubs) resolves
`runtime_model` as a typed local module. No harness or shared config was
edited.

## 3. Prototype declarations and public surface

Files:

| File | Role |
|---|---|
| `runtime_model.py` | Disposable graph model, builder, specs, reference factories, read-only flattening helpers. |
| `runtime_probe.py` | Asserted runtime conformance probe for every §15.3 row plus lifecycle/immutability evidence. |
| `cases/positive_public_surface.py` | Positive typed public-surface fixture. |
| `cases/n01..n13_*.py` | 13 independent negative static fixtures, one marked offending expression each. |
| `py.typed` | Local typing marker for the prototype module. |

Public types and key behavior in `runtime_model.py`:

- `Port` — frozen handle with `role: Literal["endpoint", "export"]`,
  `owner` scope token, unique `identity`, contextual `address`, and (for
  exports) `net_name`. Endpoint identity is the tuple
  `(owner_scope_token, address)`; equality is handle identity, not value
  equality. Export handles and occurrence endpoints deliberately share the
  nominal `Port` surface, matching §5.2 and §16.2, with runtime role checks.
- `Net` — local declaration object bound to one builder scope.
- `LocalNet` — finalized local net inside an instantiated block occurrence,
  with contextual address `<occurrence>.net.<name>` and endpoint handles.
- `OccurrenceNode` / `Reified[D, P]` — immutable occurrence view. A node
  exposes `name`, contextual `path`, `identity`, `children`, local `nets`,
  `port_bindings`, `opens`, `local_ports` and internal `scope_tokens`.
  `Reified` adds concrete `definition` and typed `ports`. Trusted construction
  prevents arbitrary forged occurrences.
- `type Resistor = Reified[ResistorSpec, NonPolarizedPorts]` and
  `type BlockInstance[P] = Reified[Block[P], P]`.
- `Block[P]` — immutable reusable composite definition. It has no `.ports`
  property and does not satisfy `Connectable`. Its template stores interface
  export bindings, child definitions, relative net endpoint addresses and open
  terminal addresses. `Block.instantiate(name)` materializes fresh descendants,
  local nets, public endpoints, bindings and opens.
- `BlockBuilder` — scoped construction state:
  `with BlockBuilder(label=...) as b:`; `instantiate`, `net`, `no_connect`,
  `expose`, `build(*, ports)`; state is
  `created | active | built | failed | closed`; exiting never builds.
- `ResistorSpec`, `IdealComparatorSpec`, `Timer555Spec`,
  `InvertingAmplifierSpec` — leaf definitions. `ResistorSpec` keeps a simple
  `float` resistance because real quantities are T04's scope.
- `PortVector[P, N]`, `DACPorts[N]` — runtime width/cardinality validation,
  literal-width static typing, ordered tuple semantics.
- `flatten_connectivity`, `effective_net_of`, `same_effective_net`,
  `connectivity_has_cycle` — **read-only consumer-side interpretation helpers**
  used only by the probe. They are not used to wire and do not replace local
  declarations.

Scope and identity mechanism used by the prototype:

- Each builder owns a unique scope token; each block occurrence owns a fresh
  internal scope token plus descendant scope tokens. A local endpoint is
  accepted only if its role is `endpoint`, its owner is the active builder's
  scope token, and its identity matches a registered immediate-child handle.
  Other-builder/detached endpoints raise `ForeignEndpointError`; private
  descendants of a child occurrence raise `DescendantEndpointError`; export
  handles raise `ExportHandleError`.
- Because `Definition.instantiate(name)` has no builder parameter, the
  prototype propagates owner scope and parent path through a `ContextVar`
  allocation while materializing a definition. This is a prototype mechanism
  for an open API question (§16.2), not a recommendation for production.
- Structural containment uses a `ContextVar` active-definition chain.
  Re-entry of the same definition is rejected exactly as
  `CyclicContainmentError`. Fresh distinct definitions in an unbounded chain
  are stopped by a prototype containment-depth bound of 128 with
  `StructuralExpansionError`, before Python raises `RecursionError`.
- Identity-free topology signature (`Block.topology()`) canonicalizes child,
  net and endpoint declaration order while preserving interface entry order.
  `Block.__eq__`/`__hash__` use this signature. Occurrences, ports, nets and
  local nets retain identity semantics.

## 4. Static API sanity experiments

### 4.1 Fixtures

Positive fixture `cases/positive_public_surface.py` checks exact inference with
`assert_type` for:

- `b.instantiate("R1", ResistorSpec(...))` → `Resistor`, `.definition` →
  `ResistorSpec`, `.ports` → `NonPolarizedPorts`;
- `voltage_divider(...)` → `Block[DividerPorts]`, `b.instantiate("LEFT",
  divider)` → `BlockInstance[DividerPorts]`, `.ports` → `DividerPorts`;
- `b.net(...)` → `Net`, `b.expose(...)` → `Port`, `b.build(ports=...)` →
  `Block[DividerPorts]`;
- `r2r_ladder` with explicit expected `Block[DACPorts[Literal[4]]]` /
  `Literal[8]` annotations, preserving `PortVector[Port, Literal[4/8]]` and
  literal widths through instantiation;
- structural `Connectable[P]` and `Definition[I]` protocols, including
  `Definition[BlockInstance[DividerPorts]]`;
- abstract definitions `IdealComparatorSpec`, `Timer555Spec`,
  `InvertingAmplifierSpec`;
- runtime-only distinction: both an endpoint and `b.expose(net)` have nominal
  type `Port`.

Negative fixtures (13 independent files):

| File | Rejected expression | Primary diagnostic reason |
|---|---|---|
| `n01_spec_not_occurrence.py` | `ResistorSpec` passed where `Resistor` required | argument type |
| `n02_spec_not_connectable.py` | `ResistorSpec` passed as `Connectable[P]` | argument type |
| `n03_block_not_connectable.py` | `Block[DividerPorts]` passed as `Connectable[P]` | argument type |
| `n04_block_ports_attribute.py` | `block.ports` on uninstantiated `Block` | missing attribute |
| `n05_net_not_endpoint.py` | `Net` passed to `b.net` as endpoint | argument type |
| `n06_spec_not_endpoint.py` | `ResistorSpec` passed to `b.net` | argument type |
| `n07_block_not_endpoint.py` | `Block` passed to `b.net` | argument type |
| `n08_endpoint_not_export.py` | occurrence endpoint passed to `b.expose` (expects `Net`) | argument type |
| `n09_build_missing_ports.py` | `b.build()` without keyword `ports` | missing argument |
| `n10_instantiate_missing_definition.py` | `b.instantiate("R1")` without definition | missing argument |
| `n11_wrong_nominal_interface.py` | `Resistor` passed as `Connectable[DividerPorts]` | argument type |
| `n12_non_connectable_definition_result.py` | definition returning non-`Connectable` passed to `instantiate` | type-variable bound / protocol mismatch |
| `n13_occurrence_not_block.py` | `BlockInstance[DividerPorts]` passed where `Block[DividerPorts]` required | argument type |

Note: row 8's "export handle passed as local child endpoint" is **not
statically rejectable** under the common `Port` surface in §5.2; it is a
runtime role check. `n08` statically tests the opposite direction
`expose(Port)` because `expose` requires `Net`.

### 4.2 Final six-checker outcomes

Command: exact six-checker command in §2. Required tools **mypy 2.4.1** and
**Pyright 1.1.414** passed; all four informational tools also passed. Each
negative file has exactly one `# expect-error` line; expected and actual
diagnostic line sets match exactly for all 13 (actual = expected = 13 per
tool). Checker exit code 1 is expected on negative fixtures; runner exit was
0 because all location sets matched.

| Tool | Version | Gate | Cases run | Expected/actual error lines | Outcome |
|---|---|---|---|---|---|
| mypy | 2.4.1 | required | positive + 13 negative | 13 / 13 | **PASS** |
| Pyright | 1.1.414 | required | positive + 13 negative | 13 / 13 | **PASS** |
| ty | 1.5.0 | informational | positive + 13 negative | 13 / 13 | **PASS** |
| basedpyright | 1.40.2 | informational | positive + 13 negative | 13 / 13 | **PASS** |
| Pyrefly | 1.5.3 | informational | positive + 13 negative | 13 / 13 | **PASS** |
| Zuban | 0.11.2 | informational | positive + 13 negative | 13 / 13 | **PASS** |

Direct run over `runtime_model.py` (zero expected errors) also passed all six
tools with 0 errors each.

Diagnostic codes/reasons manually checked against `results/checkers.json`:

- mypy: `[arg-type]`, `[type-var]` (n12), `[call-arg]`, `[attr-defined]`.
- Pyright/basedpyright: argument assignment errors, missing call arguments,
  missing attribute. For n04/n09/n10/n12 Pyright additionally reports
  `reportUnknownVariableType`/`reportUnknownMemberType` on the same offending
  line; these are secondary consequences of the same rejected expression.
- ty: `invalid-argument-type`, `missing-attribute`, `missing-argument`.
- Pyrefly: `bad-argument-type`, `missing-attribute`, `missing-argument`,
  `bad-specialization` (n12).
- Zuban: `arg-type`, `attr-defined`, `call-arg`.

For n12 the underlying reason is consistent even though wording differs:
mypy rejects the type-variable bound (`NotConnectable` is not
`Connectable[object]`), Pyright rejects the `Definition[I]` assignment,
Pyrefly reports an upper-bound violation, and Zuban rejects the argument type.

### 4.3 Checker observations

- **Literal-width inference.** During development, unannotated
  `dac4 = r2r_ladder(width4, 10.0)` widened to `Block[DACPorts[int]]` in
  Pyright and basedpyright, while the other four checkers preserved
  `Literal[4]`. This matches T06's documented finding. The final positive
  fixture gives the binding an explicit expected type
  (`dac4: Block[DACPorts[Literal[4]]] = ...`), which preserves literal width in
  all six tools. This is a checker inference limitation, not a model defect;
  the factory signature follows §14.9.
- **No `ignore`, `cast` or `Any`** is used in the static fixtures;
  `assert_type` is used only for the required positive inference contracts.
  The implementation uses three internal `cast` calls: two exact-type-guard
  container narrowings in `_walk_interface`, and one explicitly flagged
  recursive reconstruction cast in `_reify_interface` (`T07-UNCHECKED`),
  analogous to T08's interface reification, isolated behind a typed public
  surface. There are no `Any` annotations, `type: ignore` or suppression
  comments in the model or static fixtures (`runtime_probe.py` has one
  `# noqa: BLE001` documenting its intentional catch-all for wrong exception
  types).
- The positive fixture passed only after adding the local `py.typed` marker;
  this is a consequence of the final shared configuration removing the
  blanket `reportMissingTypeStubs` suppression.

## 5. Runtime probe results

Command: runtime command in §2. Final line:
`runtime_probe: ALL ASSERTIONS PASSED`, exit 0.

**Totals: 691 assertions, 67 expected-rejection checks**, spread over the
sections below. Full output is in `results/runtime.txt`.

| Probe section | Assertions | Expected rejections |
|---|---:|---:|
| §15.3 row 1: instantiate one ResistorSpec twice | 22 | 0 |
| §15.3 row 2: instantiate same composite twice | 30 | 0 |
| §15.3 row 3: construct equivalent blocks independently | 16 | 0 |
| §15.3 row 4: duplicate occurrence/net names; namespaces | 16 | 2 |
| §15.3 rows 5–6: repeated endpoint / endpoint on two nets | 13 | 2 |
| §15.3 rows 7–8, 25: foreign / descendant / export endpoints | 55 | 14 |
| §15.3 rows 9, 13: empty net rejected; singleton accepted/exposed | 14 | 1 |
| §15.3 rows 10, 12: no-connect conflict and intentional open | 17 | 3 |
| §15.3 row 11: finalize with unassigned terminal rejected | 17 | 4 |
| §15.3 rows 13–14: public aliases and exposed singleton | 15 | 0 |
| §15.3 row 15: child aliases join parent local groups | 7 | 0 |
| §15.3 row 16: same local names in separate children | 15 | 0 |
| §15.3 row 17: same-name grounds not implicitly wired | 5 | 0 |
| §15.3 row 18: finite feedback cycle accepted | 10 | 0 |
| §15.3 row 19: cyclic structural containment rejected | 29 | 3 |
| §15.3 rows 20–21: PortVector cardinality and width rejection | 29 | 10 |
| §15.3 row 22: ordered immutable vector preserved | 10 | 3 |
| §14.1 voltage_divider: independent counts and topology | 27 | 0 |
| §15.3 row 23: r2r_ladder n=1 | 38 | 0 |
| §15.3 row 23: r2r_ladder n=4 | 72 | 0 |
| §15.3 row 23: r2r_ladder n=8 | 116 | 0 |
| §15.3 row 24: abstract comparator and timer | 22 | 3 |
| §15.3 row 26: deterministic rebuild of reference fixtures | 16 | 0 |
| Immutable reusable blocks and handles | 19 | 7 |
| Builder lifecycle, failure cleanup, deterministic exit | 48 | 12 |
| Interface binding validation and unsupported containers | 13 | 3 |
| **Total** | **691** | **67** |

### 5.1 Key exception evidence

Every rejected expression was checked for exception class and message context
(scope, local name, endpoint address, rule). Representative messages:

- `DuplicateOccurrenceNameError`: `duplicate occurrence name 'R1' in block
  'duplicate-occurrence'; occurrence names are unique within one builder
  occurrence namespace`.
- `RepeatedEndpointError`: `endpoint R1.a appears more than once in net 'dup'
  of block 'membership'`.
- `EndpointAlreadyOnNetError`: `endpoint R1.a is already assigned to local net
  'n1' and cannot join net 'n2' in block 'membership'`.
- `ForeignEndpointError`: `net 'foreign_builder' in block 'scope': endpoint
  FR.a does not belong to this builder scope ...` (also detached endpoints).
- `DescendantEndpointError`: `... endpoint LEFT.R1.a is a private descendant
  endpoint of a child occurrence; wire only that child's public ports`.
- `ExportHandleError`: `... <export net='local_net'> is a declaration-side
  export handle, not a local child endpoint`.
- `EmptyNetError`: `net 'empty' in block 'singleton' must declare at least one
  local occurrence endpoint; empty nets are invalid in v0.1`.
- `NoConnectConflictError` both orders (`wired then no_connect` and
  `no_connect then wire`), plus `DuplicateNoConnectError`.
- `UnassignedTerminalError`: `finalization of block 'unassigned-primitive'
  failed: unassigned terminal(s) [R1.b]...`; composite case lists `[D.gnd,
  D.out]`; abstract timer case lists the seven unassigned timer terminals.
- `CyclicContainmentError`:
  `... SelfRecursiveDefinition re-entered while active; containment path:
  SelfRecursiveDefinition:TOP -> SelfRecursiveDefinition:CHILD`; mutual case
  shows a multi-step chain.
- `StructuralExpansionError`: `structural expansion exceeded prototype
  containment depth 128: definition FreshRecursiveDefinition was not proven
  finite; recent path: ...`; entered exactly 128 times, no `RecursionError`.
- `PortVectorError`: width 8 with 7 endpoints → `cardinality mismatch:
  width=8, ports=7`; width `0`, `-1`, `True`, `False` → `Width must be a
  positive integer (not bool)`.
- `FrozenInstanceError` confirmed for `Block`, `Reified` occurrence, `Port`,
  `LocalNet`, `PortVector` and interface dataclasses.
- `BuilderStateError` confirmed before entering, after exit without build,
  after successful build (including double build), after exception close, and
  after failed build (`failed` state).
- `InvalidExportError` confirmed for an endpoint used as an interface member,
  a foreign/abandoned export handle, and a forged export handle; mutable
  interface dataclasses raise `InterfaceError`.

The full 67-context inventory (context, exception type and full message) is
printed by `runtime_probe.py` and saved in `results/runtime.txt`.

### 5.2 Independent reference expectations

These values were written in the probe from the electrical contracts in
§14.1 and §14.9, not generated from the prototype.

**Voltage divider (§14.1), `top=10 Ω`, `bottom=22 Ω`:**

| Property | Expected | Observed |
|---|---|---|
| Occurrences | 2: `R1`, `R2` | pass |
| Specs | `R1=top`, `R2=bottom` (distinct values; equal-value case also tested) | pass |
| Local nets | 3: `vin={R1.a}`, `out={R1.b,R2.a}`, `gnd={R2.b}` | pass |
| Terminal assignments | 4 (2 occurrences × 2 terminals), each exactly once | pass |
| Public entries | 3, in order `vin→vin`, `out→out`, `gnd→gnd` | pass |
| Effective nets | 3; tree (no connectivity cycle) | pass |
| Opens | none | pass |
| Contextual paths | `VD`, `VD.R1`, `VD.R2`, `VD.R1.a`, `VD.net.vin`, etc. | pass |

**R-2R ladder (§14.9), `R = 10 Ω`, `2R = 20 Ω`:**

Independent construction: `n` vertical `2R_i` branches from `LADDER_i` to
`BIT_i`; `n-1` horizontal `R_i` between `LADDER_i` and `LADDER_{i+1}`; one
`TERM` (`2R`) from `LADDER_{n-1}` to `gnd`; `out = LADDER_0`; bits ordered
MSB first as `BIT_0..BIT_{n-1}`.

Expected net membership for every `n >= 1`:

- `LADDER_0 = {2R_0.a} ∪ ({R_0.a} if n > 1 else ∅)`
- `LADDER_i = {2R_i.a, R_{i-1}.b, R_i.a}` for `0 < i < n-1`
- `LADDER_{n-1} = {2R_{n-1}.a} ∪ ({R_{n-2}.b} if n > 1 else ∅) ∪ {TERM.a}`
- `BIT_i = {2R_i.b}`; `gnd = {TERM.b}`

Expected edges (component-terminal membership): `2R_i.a—LADDER_i`,
`2R_i.b—BIT_i`, `R_i.a—LADDER_i`, `R_i.b—LADDER_{i+1}`,
`TERM.a—LADDER_{n-1}`, `TERM.b—gnd`. For `n >= 2` this is a tree with
`2n` leaf components and `2n+1` effective nets; `n=1` is also a tree.

| Expected quantity | n=1 | n=4 | n=8 |
|---|---:|---:|---:|
| Occurrences (2n) | 2 | 8 | 16 |
| Horizontal `R_i` (n-1) | 0 | 3 | 7 |
| Vertical `2R_i` (n) | 1 | 4 | 8 |
| Termination `TERM` (1) | 1 | 1 | 1 |
| Local nets (2n+1) | 3 | 9 | 17 |
| Bit ports (n) + out + gnd | 1+2 | 4+2 | 8+2 |
| Terminal assignments / edges (4n) | 4 | 16 | 32 |
| Effective nets | 3 | 9 | 17 |
| Connectivity cycle? | no (tree) | no (tree) | no (tree) |
| Probe assertions | 38 | 72 | 116 |

For each `n`, the probe checks occurrence count/names/specs/paths, exact net
membership, complete unique terminal coverage, `bits.width`, tuple order,
public binding order, bit address order, effective flattened terminal
partition, `out = first ladder junction`, `gnd = termination return`, and
acyclic connectivity. Runtime width is `int` (literal typing was checked
statically).

**Feedback vs structural cycles:**

- `feedback_loop` (two abstract inverting amplifiers) is accepted; flattened
  nets are exactly `{A.inp,B.out}`, `{A.out,B.inp}`, `{A.gnd,B.gnd}`;
  `connectivity_has_cycle` is true; nesting the loop in a parent remains valid.
- A finite cascaded-divider hierarchy is accepted (4 resistors, 4 effective
  nets); sharing the return path creates a finite electrical loop, also
  accepted.
- Self-recursive and mutually recursive definitions are rejected during
  construction with useful active paths, without `RecursionError`.
- A fresh-definition unbounded chain is rejected at the explicit depth bound
  128 with `StructuralExpansionError`, also without `RecursionError`.
- Ten nested distinct finite blocks materialize correctly (deepest endpoint
  path length 12), showing finite distinct expansion is accepted.

### 5.3 Builder lifecycle evidence

- Operations before `with`, after exit without build, after successful build,
  after exception exit, and after failed build all raise `BuilderStateError`
  naming the builder and state.
- Exiting without `build()` closes the builder and produces no block.
- Successful `build()` snapshots the immutable block, clears construction
  state and leaves state `built`; the returned block remains usable from a new
  builder after the original builder exits.
- A failed finalization (`UnassignedTerminalError`, invalid interface, mutable
  interface, foreign export) marks the builder `failed`, clears state and
  publishes no block; the same builder cannot be reused. Independent builders
  are unaffected.
- Handles from closed/abandoned builders (`Port`, `Net`, export handle) are
  rejected by other builders as foreign; no state leaks across builders.
- Duplicate/role/membership rejections that occur before finalization leave
  the active builder usable and do not reserve newly requested net names that
  were rejected (demonstrated by successfully reusing rejected net names such
  as `n2` and `dup` afterwards).

## 6. §15.3 row-by-row mapping

Legend: **PASS** = tested and asserted by T07; **PASS (supporting)** = T07
tests the minimal subset relevant to its graph scope while primary ownership
of full interface-container semantics lies with T08; **PASS / NOT-OWNED** =
DSL half tested, real consumer/adapter half not owned by T07.

| # | §15.3 test | T07 outcome | Evidence (probe section / files) |
|---:|---|---|---|
| 1 | Instantiate one ResistorSpec twice | **PASS** | Row 1 section (22 assertions), also divider reference; distinct occurrences/identities/endpoints, same spec value. |
| 2 | Instantiate same composite twice | **PASS** | Row 2 (30); fresh public endpoints and descendant identities, stable names/paths/nets. |
| 3 | Construct equivalent blocks independently | **PASS** | Row 3 (16), rebuild section (16); identical contextual addresses/topology, disjoint identities. |
| 4 | Duplicate occurrence or net name | **PASS** | Row 4 (16, 2 rejections); separate occurrence/net/interface namespaces also accepted. |
| 5 | Repeated endpoint within a net | **PASS** | Rows 5–6 (13, 2); rejected with endpoint/net/block context. |
| 6 | Endpoint assigned to two local nets | **PASS** | Rows 5–6; existing and requested net names reported; rejected net name not reserved. |
| 7 | Foreign endpoint passed to local net | **PASS** | Rows 7–8, 25 (55, 14); other-builder, detached, and composite detached endpoints. |
| 8 | Export handle passed as local child endpoint | **PASS** (runtime-only under common `Port`) | Rows 7–8, 25; `ExportHandleError` in `net` and `no_connect`. Static `n08` covers `expose(Port)` because role is not statically separable. |
| 9 | Empty net rejected; singleton net accepted | **PASS** | Rows 9, 13 (14, 1); empty rejected, singleton built and exposed. |
| 10 | Endpoint both no-connect and wired | **PASS** | Rows 10, 12 (17, 3); both declaration orders and duplicate no-connect. |
| 11 | Finalize with unassigned terminal | **PASS** | Row 11 (17, 4); primitive, composite child, and abstract timer cases; cleanup verified. |
| 12 | Finalize intentionally open endpoint | **PASS** | Rows 10, 12; open endpoint accepted, preserved in `opens`, isolated in flattening. |
| 13 | Public interface exposes a local singleton | **PASS** | Rows 9, 13 and 13–14 (15); singleton net exposed through `SingletonPorts` and pass-through aliases. |
| 14 | Two public entries bind same local net | **PASS** | Rows 13–14; `vin`/`vout` both bound to `power`, both bindings preserved, distinct public endpoints equivalent in consumer flattening. |
| 15 | Child aliases connect two parent local groups | **PASS** | Row 15 (7); parent keeps `supply_side`/`load_side` locally separate; consumer flattening resolves equivalence through child alias. |
| 16 | Same local names in separate child blocks | **PASS** | Row 16 (15); A/B both use `vin/out/gnd` and `R1/R2`; no shared identity or implicit connectivity. |
| 17 | Same-name ground ports not wired | **PASS** | Row 17 (5); unwired gnd ports separate; explicit `common_return` merges them; name has no global meaning. |
| 18 | Finite feedback cycle | **PASS** | Row 18 (10); amplifier loop accepted and detected as connectivity cycle; nested loop and finite cascade accepted. |
| 19 | Infinite structural expansion / cyclic containment | **PASS** | Row 19 (29, 3); self/mutual re-entry and unbounded fresh expansion rejected without `RecursionError`; finite nesting accepted. |
| 20 | PortVector width 8 with 7 endpoints | **PASS (supporting)** | Rows 20–21 (29, 10); `PortVectorError` with width/cardinality context. Full interface ownership T08. |
| 21 | PortVector width zero, negative or bool | **PASS (supporting)** | Rows 20–21; `0`, `-1`, `True`, `False` rejected; runtime `type(width) is int`; T08 primary. |
| 22 | PortVector valid immutable ordered ports | **PASS (supporting)** | Row 22 (10, 3) ordered-pair interface; R-2R order/binding checks; immutable dataclass/PortVector/Port. T08 primary for full reification. |
| 23 | r2r_ladder n=1,4,8: 2n occurrences, n bits + out/gnd | **PASS** | Row 23 sections (38 + 72 + 116); independent counts, net membership, bindings, order, tree topology. |
| 24 | Abstract comparator or timer | **PASS / NOT-OWNED** | Row 24 (22, 3): abstract definitions are valid DSL occurrences and obey finalization; explicit consumer failure demonstrated with probe-local `require_supported_model` stub. Real simulator/adapter consumer not owned. |
| 25 | Try wiring an inspected private child endpoint | **PASS** | Rows 7–8, 25; inspection of private paths/nets confirmed, then wiring/no-connect/expose rejected as descendant scope violation. |
| 26 | Rebuild reference fixtures | **PASS** | Row 26 (16); divider/ladder/feedback rebuild topology and addresses identical, identities disjoint; reordered equivalent divider compares equal. Broader §14 reference fixtures not implemented in T07. |

## 7. Independent conclusions

1. **The minimal model is sufficient to enforce scoped graph rules.** Owner
   tokens on endpoints plus a registered immediate-child endpoint map
   distinguish local endpoints, descendant private endpoints, other-builder
   endpoints, detached endpoints and export handles using one common `Port`
   surface. Local net declarations and aliases behave as required: aliasing is
   accepted locally and resolved only by read-only flattening.
2. **Identity and address must be separate.** Contextual paths such as
   `VD.R1.a` and `LEFT.vin` are deterministic and rebuild-stable, but are not
   identities: independent builds share addresses while sharing no occurrence,
   net or endpoint identity. Making `Port`/`Net` equality identity-based and
   keeping `Block.topology()` as a separate identity-free signature worked
   without static-tool friction.
3. **Construction vs finalization detection.** Scope/role/namespace/membership,
   empty-net, no-connect conflicts and cycle re-entry are detected during
   builder operations or definition materialization. Finalization detects
   unassigned terminals, invalid/foreign/endpoint interface bindings,
   unsupported interface containers, duplicate contextual paths/identities and
   empty referenced nets, then discards construction state. Because this
   prototype materializes eagerly from immutable `Block` values, a cyclic
   `Block` value cannot be produced through the public builder; cyclic
   `Definition` expansion is rejected at construction before finalization. A
   lazy/forward-definition implementation would have to perform the equivalent
   active-stack/finiteness check at finalization or before expansion.
4. **Local hierarchy must be preserved, not flattened during construction.**
   Parent groups that collapse through child aliases are accepted; raw local
   nets remain distinct in the declaration. The consumer-side flattening
   helper is needed to observe equivalence, and the same helper distinguishes
   true connectivity cycles (feedback, cascaded shared return) from structural
   containment cycles.
5. **Builder lifecycle needs explicit failure semantics.** Poisoning a builder
   after failed finalization, clearing state on normal/exceptional exit and
   rejecting abandoned handles in other builders prevents partial-block
   leakage and cross-builder contamination. Non-finalization rejections remain
   recoverable and do not reserve newly requested names that were rejected.
6. **Reference expectations are independently satisfied.** The divider has 2
   occurrences/3 nets/4 assignments; the ladder has 2n occurrences, 2n+1 local
   nets, 4n terminal assignments and a tree topology for n=1,4,8. All expected
   counts, net memberships, orientations and public orders were derived from
   the specification text and matched runtime data.
7. **Static tools only validate the API surface.** All six checkers agree on
   positive inference and 13 negative fixtures, but none proves unique names,
   scope isolation, terminal completion, connectivity, acyclic/cyclic
   structure, or reference topology. The 691 runtime assertions are the
   evidence for those invariants.

## 8. Recommended minimal runtime design

The following is a recommendation for the eventual implementation, derived
from this prototype; exact public annotations remain subject to §16.2:

- Keep the layered model: immutable typed `Block[P]` templates; placeholders
  during scoped construction; finalized occurrences with `definition`, typed
  `ports`, contextual `path`, identity, local nets, bindings and opens.
- Represent endpoint identity as `(owner_scope_token, address)` with a
  separate unique token; never infer identity from names, equality of specs,
  object equality, or occurrence path. Make `Port`, `Net`, `LocalNet` and
  occurrences identity-based.
- Bind each endpoint to its owning scope token. A builder accepts only
  endpoint-role handles registered as immediate child terminals for its own
  scope; classify descendant/private handles separately from foreign handles
  for actionable errors. Keep `expose(net)` declaration-side handles distinct
  in role (and ideally in static type if a sound separation is found later).
- Keep local declaration validation immediate where possible, finalization
  complete, and failed finalization non-publishing. Clear mutable state on
  exit and make handle reuse across closed builders impossible.
- Materialize definition expansion iteratively or with an explicit containment
  stack rather than relying on Python recursion. Detect definition re-entry
  exactly; use an explicit, configurable or graph-derived finite-expansion
  policy instead of the prototype's fixed depth 128.
- Preserve local nets and alias bindings verbatim in the definition; provide
  consumer-side read-only flattening/equivalence separately. Reserve component
  union-find or graph algorithms for that interpretation layer.
- Give `Block` an explicit identity-free topology equivalence helper for
  rebuild comparison, and keep occurrence/handle equality separate. If
  `Block.__eq__` is structural, document its limits for custom definitions and
  include qualified interface type identity.
- Include stable builder/definition labels and rendered addresses in
  diagnostics, and list all offending terminals in finalization errors.
- Keep cycle/reference test expectations formula-based and independent from
  implementation snapshots, as done here.

Prototype signatures used for the static surface:

```python
class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...

class BlockBuilder:
    def __init__(self, *, label: str = "block") -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(self, ...) -> None: ...
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
    def net(self, name: str, *endpoints: Port) -> Net: ...
    def no_connect(self, endpoint: Port) -> None: ...
    def expose(self, net: Net) -> Port: ...
    def build[P](self, *, ports: P) -> Block[P]: ...

class Block(Generic[P_co]):
    def instantiate(self, name: str) -> BlockInstance[P_co]: ...
    def topology(self) -> object: ...
```

## 9. Specification contradictions, ambiguities, and further design

1. **Common `Port` surface vs role enforcement (§5.2, §16.2).** The proposed
   v0.1 surface cannot statically distinguish export handles from occurrence
   endpoints. Therefore row 8 is necessarily runtime-only; our negative static
   fixture covers `expose(Port)` instead. A stronger declaration-side vs
   occurrence-side type split is an open design item, not a T07 requirement.
2. **Builder scope in the definition hook (§8.2).** `Definition.instantiate`
   receives only `name`; scope/path propagation must happen through a trusted
   builder mechanism. The prototype uses a context-local allocation. A
   production API should use an explicit trusted construction context or
   builder-owned typed factory to avoid hidden context propagation.
3. **Cycle detection timing and finite expansion (§7, §12).** The specification
   requires rejecting cyclic/infinite structural containment but does not
   prescribe detection at construction or finalization, nor a resource bound
   for unbounded expansion of *fresh* definitions. Our immutable/eager model
   can detect re-entry precisely at construction and uses a 128-depth safety
   bound for fresh chains. Lazy/deferred/mutable templates need an explicit
   finalization-time or expansion-time algorithm; an arbitrary-depth finite
   nesting requirement needs an iterative materializer and a stated resource
   policy.
4. **"Arbitrary finite nesting" vs finite resources (§7).** Our recursive
   materializer is limited to 128 active containment levels in practice;
   ten-level finite nesting and all reference fixtures are accepted. This
   should be documented as an implementation limit, not an electrical rule.
5. **Equality/hash of blocks and occurrences (§4.2, §16.2).** The spec mandates
   semantic identity, not Python equality. Our `Block` compares by topology
   while occurrences/handles use identity. Whether `Block.__eq__` should be
   structural in the production API, and how custom (non-dataclass) definitions
   enter the signature, needs an explicit decision. Our fallback signature for
   unknown custom definitions uses only the class name; distinct instances of
   the same class could collide, so production should define definition-value
   equality or require explicit labels.
6. **Duplicate no-connect declarations (§6.1).** The spec specifies mutual
   exclusion with net membership but not repeated `no_connect` calls. The
   prototype rejects duplicates as duplicate data (`DuplicateNoConnectError`).
7. **Failed-build reuse policy (§12, §16.2).** The prototype marks a builder
   failed and unusable after finalization failure. The spec only forbids
   publishing invalid blocks; explicit builder retry/reset semantics should be
   specified.
8. **Error diagnostics (§12).** Messages SHOULD identify scoped
   occurrence/terminal, net name and rule. We include an optional builder
   label plus rendered addresses. Mutual recursive definitions of the same
   Python class produce a path that names class+name but not distinct instance
   labels (`MutualDefinition:TOP -> MutualDefinition:NEXT -> ...`); stable
   definition labels or topology digests would improve diagnostics.
9. **Interface container boundary (§5.3, §16.2).** T07 supports frozen
   dataclasses, direct-`Port` tuples and `PortVector` for the reference
   interfaces, and rejects mutable/unknown containers and nested tuple buses.
   Full traversal, aliases and reification of arbitrary nested interfaces are
   T08's scope; rows 20–22 are therefore marked supporting here.
10. **Consumer interpretation and alias equivalence (§6.2, §13).** The spec
    leaves flattening to consumers. T07's `flatten_connectivity` is a
    probe-only demonstration; the half/full rectifier alias distinction,
    duplicated divider identity and 555 internal clock topology are explicitly
    not owned/tested here.
11. **Abstract consumer failure (§12).** "Valid DSL; unsupported consumer
    reports explicit failure" separates declaration validity from consumer
    support. T07 demonstrates the latter only with a probe-local check; no
    simulator/adapter behavior was integrated or tested.
12. **Reference fixture breadth (§15.3 final paragraph).** T07 implements the
    required divider and R-2R ladders plus a feedback loop, and rebuilds those.
    The other §14 reference circuits and their independently expected
    connectivity mappings belong to other tasks/design work.
13. **Static vs runtime role/surface checks.** Static checkers pass the public
    surface, but the only true proof of graph invariants is runtime
    conformance. Do not cite checker PASS as graph verification.

### 9.1 Explicitly not testable without further design choices

- **Static separation of export handles from occurrence endpoints** under the
  common `Port` surface; row 8 remains a runtime-only rule unless the public
  type design changes.
- **Exact cycle detection for lazy, deferred or mutable block definitions.**
  The prototype's immutable eager `Block` cannot represent a cycle; only
  recursive definition expansion and a finite depth bound can be exercised.
- **Truly arbitrary finite nesting depth** with a recursive materializer; an
  iterative materializer or explicit graph-budget policy is needed before
  claiming an unbounded finite nesting guarantee.
- **Structural equality semantics for custom (non-dataclass) definitions** and
  for interface types whose names collide across modules.
- **Duplicate `no_connect` declarations and failed-builder retry semantics**,
  which are not settled by the current specification text.
- **Real consumer/simulator support failures for abstract definitions**
  (row 24); T07 only supplies a probe-local explicit-failure stub.
- **Full §14 reference-circuit connectivity mappings** (e.g., half/full
  rectifier alias distinction, 555 internal clock topology); T07 covers only
  `voltage_divider`, R-2R `n=1/4/8`, and the feedback/cascade fixtures.
- **Full nested/mutable interface-container traversal and reification**; those
  belong to T08, with only the minimal direct-`Port`/`PortVector` subset tested
  here.

## Appendix A — File inventory

- `SCOPE.md` — task scope.
- `runtime_model.py` — prototype model.
- `runtime_probe.py` — runtime conformance probe.
- `cases/positive_public_surface.py` — positive static fixture.
- `cases/n01_spec_not_occurrence.py` … `cases/n13_occurrence_not_block.py` —
  negative static fixtures.
- `py.typed` — local typing marker.
- `report.md` — this report.
- `results/` — ignored raw JSON/text output (`checkers.json`, `checkers.txt`,
  `model-checkers.json`, `model-checkers.txt`, `runtime.txt`, plus initial
  development outputs).

## Appendix B — Expected-rejection inventory

Full messages are in `results/runtime.txt`; contexts and exception types:

| Exception | Contexts (count) |
|---|---|
| `DuplicateOccurrenceNameError` | row4 duplicate occurrence (1) |
| `DuplicateNetNameError` | row4 duplicate net (1) |
| `RepeatedEndpointError` | row5 repeated endpoint (1) |
| `EndpointAlreadyOnNetError` | row6 endpoint on two nets (1) |
| `ForeignEndpointError` | other-builder, detached leaf, detached composite (3); abandoned endpoint (1) |
| `DescendantEndpointError` | private descendant `net` and `no_connect` (2) |
| `ExportHandleError` | export handle in `net` and `no_connect` (2) |
| `InvalidEndpointError` | Net, Block, specification as endpoint (3) |
| `InvalidExportError` | expose endpoint, foreign export in interface, abandoned export, endpoint as interface entry, forged export (5) |
| `ForeignNetError` | expose foreign net; abandoned net (2) |
| `DescendantNetError` | expose private descendant net (1) |
| `EmptyNetError` | row9 empty net (1) |
| `NoConnectConflictError` | wired→no-connect; no-connect→wire (2) |
| `DuplicateNoConnectError` | duplicate no-connect (1) |
| `UnassignedTerminalError` | primitive; composite child; abstract timer (3) |
| `CyclicContainmentError` | self-recursive; mutual recursive (2) |
| `StructuralExpansionError` | unbounded fresh-definition expansion (1) |
| `PortVectorError` | width 8/7 ports; widths 0, -1, True, False; negative width (6) |
| `ConstructionError` | invalid r2r width 0, -1, True, False (4); forged Block; forged Reified (2) |
| `FrozenInstanceError` | interface dataclass; Port; PortVector; Block; occurrence; endpoint; local net; public endpoint (8) |
| `UnsupportedModelError` | abstract comparator; abstract timer consumer stub (2) |
| `BuilderStateError` | before entering, build before entering, re-enter active, after exit (2), re-enter closed, after build (2), after exception, after failed build (2) (11) |
| `InterfaceError` | mutable interface dataclass (1) |
