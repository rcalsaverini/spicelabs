# Circuit DSL typing and runtime experiments — centralized report and implementation strategy

> **Historical record.** The repository and test-status statements below refer
> to the original experiments and the conformance-suite audit at `e1263c7`.
> Phase one subsequently merged in PR #31 at `eb58a45`. The
> [current implementation plan](../circuit-dsl-implementation-plan.md)
> incorporates this evidence, the audit and the merged primitive model.
> Historical checker and runtime output snapshots are archived under each
> task's `evidence/` directory. See [archive and reproduction notes](README.md).

Status: all eight scoped investigations and their reports are complete, and an
independent reviewer audited this synthesis (verdict: accept with corrections;
all corrections are recorded in §9). The owner then added the circuit
conformance suite in commit `e1263c7`; this report was revised against that
suite (§10). The detailed test audit is
[`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md). This document
synthesizes the evidence; it does not propose a production implementation and
adds no code to `circuit/` or `dimensional/`.

Repository: the experiment work began on `main` at `8fc0746`
(`Create circuit package`); `main` is now one commit ahead at `e1263c7`
(`Add a test suite for the typed circuit DSL`). `origin/main` remains `8fc0746`;
the local test commit is unpushed. The lead's working fetch command was
`GIT_SSH_COMMAND='ssh -F /home/calsaverini/.ssh/config' git fetch --prune origin`;
several task agents ran `git fetch` without that workaround and reported
SSH-config permission failures, while the lead's fetches succeeded. The
experiment tree is untracked and uncommitted. Python **3.14.10**; uv **0.13.13**.

**Revision note for the conformance suite (`e1263c7`).** The suite adds 17 files
and 6,108 lines and 423 test cases under `circuit/tests/`; 424 tests are
collected including the pre-existing `test_package.py`. It adds 391 static
negative markers and twelve §14 reference circuits. At audit time 420 tests fail
and 4 pass: all runtime failures are missing public API/builder runtime, while
the four static-gate failures include missing exports plus WIP-source strict
diagnostics; untracked WIP `core.py`/`interfaces.py`/`components.py` exist and
`circuit/__init__.py` exports nothing. The tests are treated as the current
acceptance contract, not as failures of the test suite. Where earlier
sections state a depth-128 policy, a required or recommended `DACPorts` default,
limited §14 reference coverage, constructible matching raw `Reified`, or a
token-field construction guard, §10 and the detailed audit supersede them.

## 0. Executive conclusions

1. **The proposed Python 3.14 authoring model is viable**, but not unchanged.
   Exact occurrence inference, nominal/structural interface separation,
   covariance, recursive `BlockInstance[P]`, the candidate
   `[I: Connectable[object]]` builder bound, real `dimensional` inputs, and a
   scoped runtime graph model all passed every required and informational
   checker where tested.
2. **Variance must not rely on PEP 695 auto-variance for frozen dataclasses.**
   Pyright 1.1.414, basedpyright 1.40.2 and ty 1.5.0 infer invariance for
   `@dataclass(frozen=True)` generic fields, while mypy 2.4.1, Pyrefly 1.5.3 and
   Zuban 0.11.2 infer covariance. Explicit covariant `TypeVar`s on frozen
   dataclasses, or read-only properties with PEP 695 parameters, pass all six.
3. **Exact literal widths require a checker workaround under Pyright.** Pyright
   widens even a `Literal[8]`-annotated argument in an unconstrained generic
   call. Finite overloads for widths 1, 4 and 8 plus a generic fallback work
   through both the factory and `b.instantiate` and retain literal returns for
   bare literals; the conformance fixture adopts exactly this pattern and does
   **not** require a default eight-bit `DACPorts` parameter. An expected-type
   context works at the factory and in a
   two-step binding before `b.instantiate`, but not as a one-step annotation
   around `b.instantiate`. The raw §14.9/§15.1 assertions fail required Pyright
   as written.
4. **Some requirements are genuinely runtime-only or not statically
   expressible** in ordinary Python: arbitrary D/P pairing, dependent TypeVar
   bounds, exact same-type equality, static tuple length/width consistency,
   static export-vs-endpoint separation under a common `Port` surface, and
   runtime inspection of erased generic alias arguments. None is evidence that
   the DSL is impossible; each needs the corresponding runtime validation or a
   labeled specification adjustment.
5. **All required gates passed.** mypy 2.4.1 and Pyright 1.1.414 pass every
   task's acceptance fixtures. Informational mismatches are isolated and
   explained: Pyrefly misses one covariant mutable Protocol declaration (T02);
   ty and Zuban preserve bare literals where T06 deliberately recorded the
   divergence. No task has a required checker failure, unresolved import or
   unexpected error; one informational ty warning in the direct T07 model check
   is disclosed in §2.
6. **Behavioral/electrical claims remain outside typing.** Nominal and
   structural compatibility, factory substitution, divider/timer declarations
   and valid graph topology do not prove simulation behavior, ratings, safety
   or model equivalence.
7. **The owner's conformance suite is now the acceptance contract.** It adds
   423 tests (424 collected including the pre-existing package smoke test):
   complete component vocabulary, all twelve §14 circuits with
   independent topology oracles, deep/cyclic graph and concurrency contracts,
   interface reification/provenance and 391 static typing markers. It is
   currently red (420 failed, 4 passed): runtime failures are implementation
   absence, and static-gate failures include missing exports plus WIP-source
   strict diagnostics. Its stricter findings supersede several prototype
   choices:
   identity-based occurrence equality, non-forwardable construction authority,
   verified interface binding reconstruction, snapshotted custom definitions,
   finite containment beyond depth 128, and full contextual `Port.address`
   inspection. An audit-only isolated model (not retained) was reported to pass
   the positive/negative typing gates and all 391 markers under mypy
   2.4.1/Pyright 1.1.414, so the fixtures are believed satisfiable; the suite's
   static gate covers only those two required checkers. Detailed audit and
   test-quality findings are in §10 and
   [`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md).

## 1. Method, environment, and shared harness

### 1.1 Evidence structure

Each task owns one self-contained `SCOPE.md`, disposable prototype/fixtures,
runtime probes where scoped, raw ignored results and one `report.md`. The lead
reviewed every report, reran every checker gate and runtime probe independently,
and ran one additional synthesis probe for a declaration combination not
covered by a single task. Raw JSON and logs live under ignored `results/`
directories; reports retain exact commands, versions, diagnostic codes and
reasons.

| Task | Report | Primary ownership |
|---|---|---|
| T01 | [T01 report](T01-core-occurrences/report.md) | Occurrence/core generics, aliases, inference, trusted pairing |
| T02 | [T02 report](T02-interfaces-protocols/report.md) | Interfaces, structural protocols, variance, D/P bounds |
| T03 | [T03 report](T03-literal-widths/report.md) | Literal widths, `PortVector`/`DACPorts`, cardinality |
| T04 | [T04 report](T04-components-quantities/report.md) | Component hierarchy, aliases, real `dimensional` quantities |
| T05 | [T05 report](T05-builder-factories/report.md) | Builder/build inference and all §14 factory signatures |
| T06 | [T06 report](T06-pep695-boundaries/report.md) | PEP 695 syntax, defaults, bounds, recursive aliases |
| T07 | [T07 report](T07-runtime-graph/report.md) | Runtime graph, identity, scope, lifecycle, reference topology |
| T08 | [T08 report](T08-interface-reification/report.md) | Interface traversal, reification, constructor contract |
| Test audit | [Circuit conformance-suite audit](CIRCUIT_TEST_SUITE_AUDIT.md) | Owner-added commit `e1263c7`: 423 new tests (424 collected), test-design findings, revised analysis |

### 1.2 Exact tool versions

| Tool | Version | Gate |
|---|---|---|
| Python | 3.14.10 | target runtime |
| mypy | 2.4.1 (compiled) | **required** |
| Pyright | 1.1.414 | **required** |
| ty | 1.5.0 | informational |
| basedpyright | 1.40.2 (based on Pyright 1.1.414) | informational |
| Pyrefly | 1.5.3 | informational |
| Zuban | 0.11.2 | informational |

Checkers were installed only in ignored `docs/experiments/.tools/`; no project
dependency or lockfile changed. Static commands use strict mode, Python 3.14,
no plugins/suppressions, `# expect-error` only on marked negative lines, and
`assert_type` for positive inference contracts. Every task manually inspected
diagnostic *reasons*, not only locations.

### 1.3 Shared runner repairs and validation

Two real harness defects were found by task agents and fixed centrally in
[`run_checkers.py`](run_checkers.py):

- The runner discarded caller `PYTHONPATH` and used only `cases/` parents, so
  task-local modules did not import. It now preserves caller paths, adds
  `circuit/src` and `dimensional/src`, and sets `MYPYPATH` for mypy.
- ty/Pyrefly error-header extraction matched fixture basenames as substrings, so
  `definition.py` could inherit errors from `negative_definition.py`. It now
  requires a path boundary.

The blanket `reportMissingTypeStubs` suppression in
[`pyrightconfig.json`](pyrightconfig.json) was removed. Task-local modules
resolved through `PYTHONPATH` therefore carry an empty `py.typed` marker inside
their own task directory; this is a typing declaration, not a suppression. A
permanent self-test at [`harness_smoke/`](harness_smoke/) verifies local import
resolution and basename isolation on all six tools:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/harness_smoke \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/harness_smoke/definition.py \
  docs/experiments/harness_smoke/negative_definition.py
```

Result: all six tools `PASS`. Pyright ignores fixtures placed under hidden
directories such as `.cache/`, so visible fixture directories are required.

Runner contract limits retained from the independent audit: acceptance is
judged by per-case expected/actual *error lines*, so it does not fail on checker
warnings, crashes on zero-expected cases, diagnostics in imported task modules,
or tool-version drift; versions are pinned in the runner and were separately
inspected. Model files were therefore also checked as explicit sources for
T04/T05/T07/T08, and the T07 ty warning below was reviewed manually.

The newer `circuit/tests/unit/test_dsl_typecheck.py` addresses these experiment
runner limits (locked versions, exit codes, stderr, warnings, explicit source
sets and unmarked imported diagnostics) for its own mypy/Pyright gate. It is the
required static gate for the conformance suite; the six-checker experiment
runner below remains useful for informational checker coverage but is not the
suite's acceptance mechanism.

### 1.4 Lead synthesis probe

T01–T03 established explicit covariance on frozen generic dataclasses, and T06
established class-level generic defaults, but no task combined them. The lead's
[`central/strategy_probe.py`](central/strategy_probe.py) verifies
`TypeVar("N_co", bound=int, covariant=True, default=Literal[8])` with
`@dataclass(frozen=True) class DACPorts(Generic[N_co])`, `type DACAlias =
DACPorts`, covariance widening, defaulted class use, and literal construction.
All six tools pass. The conformance suite does not require a default; this
remains an optional extension. The unsupported bare PEP 695 alias default
(`type DACAliasP[N: int = Literal[8]] = DACPorts[N]`, which Pyright/basedpyright
interpret as `DACPorts[int]`) is established by T06's retained
`probes/alias_default_bare.py`; the lead's probe deliberately uses
`type DACAlias = DACPorts` instead.

The lead also retained two builder-literal probes requested by the independent
review:

- [`central/builder_literal_probe.py`](central/builder_literal_probe.py) passes
  all six for both overload-through-builder and two-step expected-type binding,
  plus dynamic `DACPorts[int]` fallback.
- [`central/builder_literal_one_step_probe.py`](central/builder_literal_one_step_probe.py)
  records the non-portable counterexample. Four checkers accept it; Pyright
  and basedpyright report an assignment error because they infer
  `BlockInstance[DACPorts[int]]` where `BlockInstance[DACPorts[Literal[8]]]`
  is declared. The archived
  [diagnostics](central/evidence/builder-literal-one-step.json) preserve that
  distinction. A subsequent independent reproduction required an explicit
  T05 search path in the Pyright configuration for these central probes.

## 2. Six-checker outcome matrix

`PASS` means the runner verified exact equality of expected and actual
diagnostic line sets (plus manual reason review). Informational-tool mismatches
on acceptance files remain visible here and are explained below.

This matrix covers the eight experiments and their independent lead reruns. The
later conformance suite has its own strict mypy/Pyright harness and no optional
checkers; its baseline is 420 failed / 4 passed because implementation is
absent. See §10.

| Task | Acceptance files / markers | mypy 2.4.1 | Pyright 1.1.414 | ty 1.5.0 | basedpyright 1.40.2 | Pyrefly 1.5.3 | Zuban 0.11.2 | Runtime |
|---|---|---|---|---|---|---|---|---|
| T01 | 20 files: 8 positive, 12 negative; 12 markers | PASS | PASS | PASS | PASS | PASS | PASS | assertions pass |
| T02 | 39 files: 14 positive/observational, 25 negative; 26 markers | PASS | PASS | PASS | PASS | **MISMATCH** (1 expected diagnostic missing) | PASS | 61 checks |
| T03 | 20 files: 7 positive/observational, 13 negative; 14 markers | PASS | PASS | PASS | PASS | PASS | PASS | 159 assertions |
| T04 | 13 files: 7 positive, 6 negative; 116 markers | PASS | PASS | PASS | PASS | PASS | PASS | 339 assertions |
| T05 | 64 files: 7 positive, 57 negative; 57 markers | PASS | PASS | PASS | PASS | PASS | PASS | 54 checks |
| T06 | 19 cases; 19 markers | PASS | PASS | **MISMATCH** (2 deliberate bare-literal lines) | PASS | PASS | **MISMATCH** (same 2) | assertions pass |
| T07 | 14 files: 1 positive, 13 negative; 13 markers | PASS | PASS | PASS | PASS | PASS | PASS | 691 assertions, 67 rejections |
| T08 | 5 files; 10 markers | PASS | PASS | PASS | PASS | PASS | PASS | 502 assertions |

Additional direct model checks returned zero errors in all six tools:
[`T04 prototype.py`](T04-components-quantities/prototype.py),
[`T05 t05_dsl.py`](T05-builder-factories/t05_dsl.py) +
[`t05_composites.py`](T05-builder-factories/t05_composites.py),
[`T07 runtime_model.py`](T07-runtime-graph/runtime_model.py),
[`T08 interface_model.py`](T08-interface-reification/interface_model.py), and
[`central/strategy_probe.py`](central/strategy_probe.py). T07's direct run has
**ty exit 1 with one `redundant-cast` warning** at
[`runtime_model.py:376`](T07-runtime-graph/runtime_model.py#L376) (0 errors);
the location-only runner reports PASS, and T07's report correctly states "0
errors each".

Notes on the only informational mismatches:

- **T02 Pyrefly:** it emits no diagnostic for a covariant TypeVar used in a
  mutable Protocol declaration (`negative_covariant_mutable_protocol.py:6`).
  The other five reject it. This is retained, not hidden.
- **T06 ty/Zuban:** both preserve bare literals, so two unmarked exploratory
  assertions in `inference_bare_literals.py` fail there; mypy, Pyright,
  basedpyright and Pyrefly widen them. The two required gates pass.

## 3. Requirement-to-evidence matrix

| Requirement / question | Specification | Evidence | Observed result and strategy |
|---|---|---|---|
| `Connectable[P]`, `Definition[I]`, exact occurrence inference, definitions distinct from occurrences | §3.1, §4.1, §8.1–8.3, §15.1–15.2 | T01, T05, T07 | **Supported.** `b.instantiate` preserves exact `I`; specs/blocks are rejected as occurrences/connectables/endpoints; definitions reusable and occurrences fresh. |
| `Reified[D,P]`, public aliases, `BlockInstance[P]`, `Block[P]` | §8.3, §8.6, §14.1, §15.1 | T01, T05, T06, T07, suite | **Supported.** Recursive `type BlockInstance[P] = Reified[Block[P], P]` works in all six; nominal `BlockInstance` alternative also passes. Aliases must be non-callable/non-`isinstance` annotations; PEP 695 `TypeAliasType` is the natural implementation (T01/T06) though the conformance suite asserts only behavior, not the runtime alias class. |
| Nominal interfaces vs structural protocols; read-only `TwoTerminalPorts`, `PoweredSignalSource`; independent D/P constraints | §5.1, §8.4–8.5 | T02, T04, T05, T06 | **Supported.** Nominal same-shape interfaces remain distinct; third-party structural protocols work; independent D/P bounds work; D/P coupling is not implied. |
| Intended covariance of `Connectable`, `Definition`, `Reified`, `Block`, `PortVector` | §8.6, §15.1–15.2 | T01, T02, T03, T05, T06 | **Supported with explicit variance.** Explicit covariant `TypeVar`s pass all six; PEP 695 auto-variance is portable for protocols/property classes but not frozen dataclasses. Mutable covariance is unsound and, for dataclasses, accepted unsafely by required tools. |
| Recursive/structural hash, equality, and exact type preservation | §4.2, §8.6, §15 | T01, T02, T06, T07, suite | **Occurrence equality settled by suite.** Exact types preserved statically; contextual paths are not identities. Occurrences must compare by instance identity (empty same-name occurrences unequal); `Block` structural equality remains optional/explicit. |
| Literal widths, `PortVector`, `DACPorts`, cardinality, defaults, overloads | §5.3, §8.7, §11, §14.9, §15.1–15.3 | T03, T05, T06, T07, T08, suite | **Supported with concrete workarounds.** Explicit covariance + runtime validation; the conformance fixture adopts overloads 1/4/8 + generic fallback and two-step expected-type binding for other literals; it explicitly does **not** require a `DACPorts` default. A one-step annotation around `b.instantiate` fails Pyright/basedpyright. Static tuple-length proof is impossible/deferred. |
| Capacitor hierarchy, exact component aliases, active substitutions, real `dimensional` quantities | §9.1–9.2, §12, §14.2–14.12, §15.1–15.2 | T04, T02, T05 | **Supported.** Full capacitor/interface matrix works; same P does not excuse wrong D; polarized/non-polarized and NPN/PNP rejected correctly; real quantities reject dimensional mismatches statically and invalid magnitudes at runtime. |
| All §14 factory signatures, `build(ports=P)`, abstract definitions, primitive/composite substitution | §10–11, §14, §15.1–15.2 | T05, T04, T07, suite | **Supported and now comprehensively tested.** The conformance fixture implements all twelve §14 circuits with independent topology/effective-connectivity oracles and three-instance rebuild checks; active definitions/composites substitute; `b.build(ports=P)` infers `Block[P]`. `ne555_functional_from`/wrapper blocks and overloaded `r2r_ladder` are fixture declarations, not required public exports. |
| PEP 695 syntax, bounded/defaulted generics, dependent bounds, same-TypeVar relationships, explicit function specialization | §3.1, §8.2, §8.5–8.7, §14.9, §16.2–16.3 | T06, T02, T01, T03 | **Syntax/defaults/ordinary bounds supported.** Dependent bounds (`[P, I: Connectable[P]]`) rejected by all six; repeated `T` widens to a union/join; explicit function type arguments unsupported. |
| Union/mixed-definition inference | §7, §8.6, §15 | T02, T05, T06, suite | **Checker-dependent; suite pins only interface P.** A repeated `T` selects a join in mypy but a union elsewhere; `b.instantiate` on a union of definitions preserves `.ports: P`, while mypy erases concrete `D` to `object` and the other five preserve occurrence unions. The conformance fixture accepts a union of capacitor specs while asserting only `.ports: NonPolarizedPorts`. Rely on `P`, not concrete `D`. |
| Runtime identity, scoping, namespaces, exports, no-connect, terminal completion, cycles, builder lifecycle | §4, §5.2, §6–7, §10–12, §15.3, §16.1–16.2 | T07, T08, T01, suite | **Superseded and greatly extended by suite.** T07's 26-row mapping remains experiment evidence; the 90-test graph file now enforces identity-based occurrence equality, atomic/recoverable operation failures, exact inspection records, non-forwardable authority, leaf provenance, cached/mutable custom-definition handling, depth >128, nested/concurrent isolation and one-shot lifecycle. All 26 §15.3 rows are still exercised in T07, but reference/interface depth now comes from the suite. Static tools prove none of these invariants. |
| Interface traversal/reification, ordered/nested interfaces, immutable containers, unsupported containers | §5.3, §8.7, §11, §15.3, §16.2–16.3 | T08, T07, suite | **Supported and tightened by suite.** T08's traversal rules for frozen dataclasses, direct `Port` tuples and `PortVector` are largely confirmed, but the suite adds full contextual `Port.address`/hashable identity, per-interface-path `local_ports`/`port_bindings`, exact concrete type preservation, finalization revalidation of mutated vectors, foreign-export provenance rejection and malicious-constructor binding checks. Nested container-of-container buses, scalar metadata and unsupported constructors are rejected; dynamic schemas remain deferred. One isolated internal `cast` is still the rebuilding boundary (T07 uses two guarded plus one rebuild cast). |
| Trusted D/P construction and no unchecked public `Reified` factory | §8.3, §12, §15.2, §16.2 | T01, T04, T05, T07, T08, suite | **Now required, not merely recommended.** Raw public `Reified(name, definition, ports)` must fail for all untrusted calls, including matching pairs; `dataclasses.replace`-forwarded tokens must not forge occurrences; hook-returned typed ports must match `local_ports` provenance. Authority must be non-forwardable (e.g. required `InitVar`/private capability) while remaining a trusted-library boundary, not a security guarantee. |
| Public inspection/API surface and conformance fixtures | §5.2, §13, §16.2; `circuit/tests/README.md` | suite | **Pinned by tests.** Occurrences expose `path`, `identity`, `definition`, typed `ports`, and read-only tuple `children`/`nets`/`local_ports`/`port_bindings`/`opens`; `Port` exposes contextual `address` and `identity`; `Net` exposes `name`/`endpoints`; active interfaces/specs/aliases and exact component fields are required. Order is enforced for some `local_ports` assertions and not for `port_bindings` in the interface oracle. These are test-contract choices beyond spec deferral and should be promoted or explicitly documented. |
| Layered validation and separation from downstream interpretation | §12–13, §16 | All | **Confirmed by design and evidence.** Static type checks, specification construction, builder construction, finalization, interface reification and electrical interpretation are distinct; no simulation or electrical behavior was implemented or claimed. |

## 4. Recommended declarations and implementation strategy

These are the centralized recommendations. Full prototypes and alternatives are
in each task report; the declarations below are the smallest forms supported by
the evidence.

### 4.1 Core typing model

Use explicit covariant `TypeVar`s for the variance-critical public generics and
frozen dataclasses for the public values:

```python
type Address = tuple[str | int, ...]

P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)

class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...

@dataclass(frozen=True, slots=True, eq=False)   # identity-based equality
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co
    path: tuple[str, ...]
    identity: object
    children: tuple[Reified[object, object], ...]
    nets: tuple[Net, ...]
    local_ports: tuple[tuple[Address, Port], ...]
    port_bindings: tuple[tuple[Address, str], ...]
    opens: tuple[Port, ...]
    # authority is supplied by a trusted factory and is not forwarded by
    # dataclasses.replace; raw public construction must fail

type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type Diode = Reified[DiodeSpec, DiodePorts]

type BlockInstance[P] = Reified[Block[P], P]

@dataclass(frozen=True, slots=True)
class Block(Generic[P_co]):
    _ports: P_co
    # private hierarchy/template; no public .ports
    def instantiate(self, name: str) -> BlockInstance[P_co]: ...

class BlockBuilder:
    def __enter__(self) -> Self: ...
    def __exit__(self, ...) -> None: ...
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
    def net(self, name: str, *endpoints: Port) -> Net: ...
    def no_connect(self, endpoint: Port) -> None: ...
    def expose(self, net: Net) -> Port: ...
    def build[P](self, *, ports: P) -> Block[P]: ...
```

Rationale and alternatives:

- PEP 695 protocols and read-only property classes are covariant in all six
  tools, so `class Connectable[P](Protocol)` also works. Explicit `TypeVar`s are
  recommended for uniformity and because the same declaration style is required
  for frozen `Reified`/`Block`/`PortVector`.
- A property-based `class Reified[D,P]` passes covariance everywhere (T06), but
  loses dataclass construction/equality ergonomics and private backing storage
  remains mutable at runtime unless guarded. Explicit covariant frozen
  dataclasses preserve value semantics and pass all six.
- Keep `BlockInstance[P]` as the lazy recursive alias. The tested nominal
  alternative preserves the contract if a future checker regresses.
- Occurrences compare by instance identity, not structural fields; two empty
  same-name occurrences must be unequal. Keep `Block` equivalence an explicit
  operation/helper rather than required structural `__eq__`; the conformance
  suite compares topology independently and does not require dataclass
  `Block.__eq__`.
- Keep `[I: Connectable[object]]`; a narrower bound blocks valid third-party
  powered interfaces, and `AnyConnectable` (`ports -> object`) is a verified
  fallback. Do not add a `Block` overload.
- Use `with BlockBuilder() as b:` as the public lifecycle. Exiting never
  implicitly builds; successful build is one-shot; failed finalization
  publishes nothing and clears state (poison or repair are both allowed).
- Guard `Reified`/`Port` construction in a private/trusted definition hook.
  Validation must reject inconsistent D/P pairs, base specs with no declared
  interface, **and raw public construction including matching pairs**. Authority
  must not be forwarded by `dataclasses.replace`/copy/deepcopy; a required
  `InitVar`/private capability or explicit copy hooks are viable, while a copied
  dataclass field is not. Prefer a per-definition declared port type/closure
  over a centralized `isinstance` registry, and validate leaf provenance (typed
  interface leaves must be the exact ports registered in `local_ports`/scope).
- Expose the measured inspection surface as a deliberate API choice:
  occurrences carry `path`, hashable `identity`, `definition`, typed `ports`,
  read-only tuple `children`/`nets`/`local_ports`/`port_bindings`/`opens`
  (tests assert tuple types; ordering only partially enforced); `Port`
  carries full contextual `address` and `identity`; `Net` carries `name` and
  `endpoints`. Interface paths use string field names and integer bus indices;
  `local_ports` keeps every interface path in traversal order. These names are
  in the conformance README but not the deferred spec; promote them or document
  them as the accepted prototype surface.

### 4.2 Interfaces, components, and quantities

- Use frozen nominal dataclasses for interfaces whose electrical contract
  matters (`NonPolarizedPorts`, `PolarizedPorts`, `DiodePorts`, `DividerPorts`,
  `VoltageRegulatorPorts`, active/timer interfaces). Add read-only `terminals`
  properties where structural two-terminal compatibility is intended.
- Keep `TwoTerminalPorts`, `PoweredSignalSource` and consumer protocols
  read-only and structural. Decorate `@runtime_checkable` only where presence
  dispatch is wanted; document that `isinstance` checks member presence, not
  types, mutability or electrical semantics.
- Follow T04 for component families: concrete technology/variant specs carry
  `.instantiate`; `CapacitorSpec`/`ElectrolyticCapacitorSpec` are constructible
  metadata/family bases with **no** instantiation hook; exact aliases pair D/P;
  polarized and bipolar electrolytics are distinct nominal interfaces despite
  shared technology. Preserve
  `requires_electrolytic[P: TwoTerminalPorts](c: Reified[ElectrolyticCapacitorSpec, P])`
  and independent D/P consumers.
- The conformance suite requires the complete initial vocabulary, including
  `IncandescentLampSpec`, `TimerLatchSpec`/`TimerLatchPorts`,
  `OutputBufferSpec`/`BufferPorts`, `ControlledSinkSpec`/`ControlledSinkPorts`,
  `NE555Spec`, ideal/physical op-amp and comparator specs/occurrences, and exact
  active occurrence aliases (`NE555`, `TimerLatch`, `OutputBuffer`,
  `ControlledSink`, `IdealOpAmp`, `PhysicalOpAmp`, `IdealComparator`,
  `PhysicalComparator`, `IncandescentLamp`). T04's `NE555Functional` and
  `Composite*Spec` stand-ins are probe scaffolding, not required API.
- Exact metadata fields and optional defaults are now pinned: resistor
  `tolerance`/`rated_power`; inductor `tolerance`; capacitor `rated_voltage`/
  `tolerance` plus ceramic `dielectric`; diode `part`/`max_reverse_voltage`/
  `max_forward_current`; optional `part` on transistors/lamp/NE555; required
  `part` on physical `OpAmpSpec`/`ComparatorSpec`. Unknown optionals must be
  `None`. `NE555Spec`'s default part, inductor ratings beyond tolerance and
  `BJTSpec` constructibility remain open.
- Construction/trust validation failures should use `TypeError`/`ValueError`
  subclasses (the conformance tests accept these for components; graph tests
  also allow `RuntimeError`, and the README currently says the hierarchy is
  implementation-defined — resolve that inconsistency).
- Use real `dimensional` types in component fields. Static annotations reject
  wrong quantity dimensions; constructor `__post_init__` validation rejects
  wrong types, non-positive/non-finite magnitudes and invalid tolerances/ratings.
  Do not compare scaled float quantities with decimal literals; use `is_close`
  or same-unit expressions.
- Keep dataclass field order compatible with positional construction. Make
  required subclass-specific fields `kw_only=True`; do not make the base
  keyword-only because that breaks documented positional spec constructors.
- Preserve optionals as `None` when unknown; do not invent ratings or model
  parameters. Type/constructor success proves no electrical performance.

### 4.3 Widths and literal inference

Use explicit covariant frozen `PortVector[P,N]` and `DACPorts[N]`, plus
mandatory runtime checks:

```python
@dataclass(frozen=True)
class PortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]
    # __post_init__: exact int width >= 1; exact built-in tuple;
    # len(ports) == width; frozen storage; order preserved

@dataclass(frozen=True)
class DACPorts(Generic[N_co]):
    bits: PortVector[Port, N_co]
    out: Port
    gnd: Port
```

- A class-level `DACPorts` default is **optional, not conformance-required**:
  the owner suite explicitly does not require it and uses constructor inference
  from `bits` or explicit specialization. If selected, a TypeVar
  `default=Literal[8]` on an explicit `Generic` class passes all six (lead
  probe), whereas a bare PEP 695 alias default fails Pyright/basedpyright. An
  exact `bits` type still determines `N`, and `N:int` remains dynamic.
- Do not trust `__orig_class__` or generic alias arguments at runtime; frozen
  instances do not reliably retain them and aliases are erased. Validate actual
  width/cardinality, container kind, positivity and `type(width) is int`.
  Finalization must revalidate `PortVector` state even if a frozen instance was
  corrupted with `object.__setattr__`.
- Keep the §8.7 consumer signatures. The owner's reference fixture adopts the
  finite-overload pattern for `r2r_ladder` (`Literal[1]`/`[4]`/`[8]` plus generic
  fallback) and a raw generic `r2r_ladder_generic` for other expected-type
  literals (e.g. width 7). These are fixture declarations, not required public
  `circuit` exports:
  - The lead-retained [`builder_literal_probe.py`](central/builder_literal_probe.py)
    verifies all six for `Block.instantiate`, `b.instantiate` and
    `.ports.bits.width`, including dynamic `DACPorts[int]`; T03/T05 verify raw
    calls and bare literals.
  - If the raw generic signature is kept, an expected-type binding must be
    materialized in a separate assignment before the builder:
    `dac_block: Block[DACPorts[Literal[8]]] = r2r_ladder(...)`, then
    `b.instantiate("DAC", dac_block)`. That two-step form passes all six.
  - Do **not** rely on a one-step outer annotation:
    `dac: BlockInstance[...] = b.instantiate("DAC", r2r_ladder(...))`.
    The retained
    [`builder_literal_one_step_probe.py`](central/builder_literal_one_step_probe.py)
    shows Pyright/basedpyright infer `DACPorts[int]` there; the other four
    accept it.
  - The overload form preserves exact widths for typed and bare calls 1/4/8;
    widths outside the set may widen to `int` in Pyright. The conformance
    reference tests exercise runtime widths 1, 2, 4, 7, 8 and 16 and reject
    0, -1, `False`, `True` and 4.0. Do not add a `cast`/ignore to enforce a
    literal.
- Factoring the runtime width guard through a small `object`-typed helper avoids
  Zuban's unreachable-code warnings while preserving `type(width) is int`.

### 4.4 Builders, factories, and reference declarations

- Keep the builder API minimal: `instantiate`, `net`, `no_connect`, `expose`,
  `build(ports=P)`. Complete every local terminal or intentionally mark it open
  before finalization. Do not auto-connect or drop endpoints.
- Preserve the §14 factory signatures and exact public return/port types. The
  conformance suite requires `ComparatorDef`, `TimerLatchDef`, `BufferDef` and
  `ControlledSinkDef` beside `OpAmpDef`/`Timer555Def`, and requires the active
  interfaces (`TimerLatchPorts`, `BufferPorts`, `ControlledSinkPorts`, etc.) as
  public exports. The parameterized `ne555_functional_from(...)` and composite
  wrapper blocks live in the reference fixture; production needs only the
  underlying aliases/interfaces/specs and generic composite support unless the
  owner chooses to promote that factory.
- Keep primitive/composite interchangeability through
  `Definition[Connectable[P]]`; concrete `NE555Spec` and `ne555_functional()`
  both satisfy `Timer555Def`.
- Treat `b.build(ports=...)` as unconstrained in `P`; validate interface
  container shape, immutable containers, export provenance/ownership,
  constructor-binding preservation and nested `PortVector` state at
  finalization. An arbitrary `object()` type-checks as `Block[object]` and must
  be rejected at runtime.
- The public builder must validate definition objects and hook results
  gracefully (reject non-callable/missing `instantiate`, scalar results and
  malformed occurrences with `TypeError`/`ValueError`/`RuntimeError`, not
  `AttributeError`), keep operation failures atomic, and integrate full scoped
  graph validation rather than delegating it to separate experiments.
- `Block.instantiate` must work directly outside a builder; block factories
  must also be usable inside an active outer builder (nested/re-entrant
  contexts); independent builders must be thread-isolated. Occurrence names may
  be non-identifier strings such as `"2R_0"`; empty/`None`/non-string and
  dot-containing names are rejected. Occurrence, net and interface namespaces
  are independent.
- Keep graph algorithms and consumer flattening outside the declaration builder.

### 4.5 Runtime graph and identity design

T07 and T08 provide complementary minimal designs; integrate them as follows:

- Immutable typed `Block[P]` templates whose finalized content is **snapshotted**
  for custom definitions: either freeze the validated child topology/spec
  values at finalization or reject unsupported mutable definitions. Do not store
  a live custom definition and re-invoke it on every materialization (T07's
  prototype drifts after mutation); cached hook occurrences must not be
  registered twice or surface stale endpoints.
- Occurrence construction runs through a builder-owned trusted
  scope/context; declarations and occurrences have separate tokens. `Port`
  identity is `(owning scope token, contextual address)` plus a unique handle
  token; display paths are deterministic but not identities. Full public
  `Port.address` is `(*occurrence.path, *interface_path)`; top-level `Port` at
  root `ROOT` has address `("ROOT",)`, not empty.
- Construction authority must be non-forwardable by
  `dataclasses.replace`/copy/deepcopy (required `InitVar` or private capability;
  no copyable authority field). Raw `Reified`/`Port` construction must fail.
  Registering a hook-returned occurrence must validate that every typed
  interface leaf matches the registered `local_ports` handles, paths, ownership
  and identities; a nominal container alone is insufficient.
- Accept only immediate-child endpoint-role handles for the active builder;
  reject foreign, detached, descendant/private and export handles distinctly.
  Keep `expose(net)` return handles role-scoped at runtime. Static separation is
  not possible while one nominal `Port` type is used. Separate `expose(net)`
  calls must yield distinct public endpoint identities; repeated use of the
  same export handle must retain every binding (canonical shared identity or
  independent per-path identity are both allowed by README/interfaces tests,
  but the graph oracle currently assumes unique per-path identities — reconcile
  before supporting shared handles in graph fixtures). Unused `expose` handles
  must not block an unrelated build.
- Keep local occurrence, net and interface namespaces separate; reject duplicate
  occurrence/net names, repeated endpoints, endpoints on two nets, empty nets,
  no-connect conflicts and finalization with unassigned terminals. Preserve
  aliases and child namespace isolation; parent local nets remain distinct and
  flatten only in read-only consumer interpretation. Operation failures
  (duplicate name, bad endpoint, failed hook) must be atomic: do not reserve a
  rejected name, consume a valid endpoint, register a partial occurrence or
  poison the active builder.
- Make builders one-shot after successful build with explicit states and
  non-publishing failures. Construction before context entry must reject
  without consuming future entry; active re-entry rejects and restores the outer
  context; normal/exception exit clears state without implicit build; failed
  finalization may poison or permit repair, but must never publish a partial
  graph. Duplicate `no_connect` may be idempotent or rejected, but must never
  duplicate open records. Do not leak handles across builders.
- Detect self/mutual definition re-entry exactly during construction and use an
  explicit, configurable finite-expansion policy; do not catch Python
  `RecursionError`. **T07's fixed depth-128 cutoff is invalid under the suite:**
  finite generated containment to depth 140 must materialize. Prefer iterative
  materialization with a documented resource budget; any fixed fresh-expansion
  bound must accept depth 140 and reject unbounded fresh recursion within the
  probe's 1024-call limit. Clean up active state on every failure path.
- Prefer an explicit trusted construction context over a hidden `ContextVar` for
  propagating builder scope/path through `Definition.instantiate(name)`, which
  has no scope parameter. However, a frozen third-party structural definition
  that delegates to `Block.instantiate(name)` must work and acquire the
  invoking builder's scope/path, so the chosen API must preserve ambient/context
  propagation during hook execution. This remains an open §16.2 API decision.
- Occurrences must compare by instance identity (T07 excluded identity from
  comparison); contexts such as `Block` structural equivalence remain an
  explicit helper/policy, not required dataclass `__eq__`. Do not treat Python
  equality as circuit equivalence. T07's fallback signature for unknown custom
  definitions uses only the class name and can collide; define
  definition-value equality or require labels if structural equality is used.
- Reify interfaces by deterministic traversal of frozen dataclasses (field
  order, inherited fields), direct `Port` tuples and `PortVector`, preserving
  declaration order and exact concrete types. `local_ports` and `port_bindings`
  retain every interface path in traversal order; validate frozen vector
  contents at finalization. Rebuild through keyword constructors so
  `__post_init__`/frozen invariants run, but **verify reconstructed field
  bindings** against expected paths/handles: a constructor that swaps,
  duplicates or replaces endpoints must be rejected at build or defensively
  re-bound with trusted field-setting. Note that a constructor conditioned on
  the occurrence root name (`"ROOT"`) may behave differently at build and
  instantiate; the suite's malicious-constructor test allows only build-time
  rejection or consistent reification, not an uncaught instantiate error, so
  either reject such constructor shapes or use a verified-binding fallback.
  Accept top-level `Port`/empty tuple/empty frozen dataclass and custom
  keyword-only `__init__`; reject non-init fields, required `InitVar`, scalar
  metadata, mutable dataclasses, mappings, arbitrary iterables, tuple
  subclasses/namedtuples, nested container-of-container buses and cycles.
  Share repeated endpoint handles while preserving all paths; canonical address
  must be one of their corresponding paths. This same-type rebuild needs one
  isolated internal unchecked cast unless per-interface generated/trusted
  reifiers are adopted. Builder/finalization must reject foreign exports and
  revalidate mutated vectors before publication; raw T08 reuse must be adapted
  to this combined surface.

### 4.6 Validation-layer responsibility

| Rule | Static typing | Specification/builder/interface runtime | Downstream interpretation |
|---|---|---|---|
| D/P generic relationship | Independent bounds only; arbitrary pair annotation allowed | Trusted pairing; raw `Reified` rejection; scope; declared interface | No |
| Exact literal width | Explicit specialization, overload/context; consumers reject mismatches | `type(width) is int`, positivity, actual width/count | No |
| Interface nominality/structure | Nominal vs protocol checks | Supported immutable containers; exact concrete type; binding-preserving reconstruction | No |
| Quantity dimensions/magnitudes | Real `dimensional` field types | Positive/finite/tolerance checks | Ratings/model provenance only with evidence |
| Names, endpoints, scopes, completion, cycles, provenance | No | Atomic graph/namespace checks + finalization; non-forwardable authority; leaf provenance; snapshot custom definitions | Read-only flattening; no implicit wiring |
| Electrical behavior, simulation, safety | No | No | Explicit consumer/model interpretation; never implied by types |

## 5. Classification of gaps and proposed specification adjustments

### 5.1 Checker-only limitations (not Python impossibility)

| Issue | Evidence | Smallest portable response |
|---|---|---|
| PEP 695 frozen-dataclass auto-covariance | mypy/Pyrefly/Zuban say covariant; Pyright/ty/basedpyright invariant | Explicit covariant `Generic` TypeVars, or PEP 695 read-only properties. |
| Pyright widens typed literals in unconstrained generic calls | T03/T05/T06 raw §14.9/§15.1 calls; lead builder probes (T08's typed-literal observation is exploratory/report-only) | Finite overloads, or a two-step expected-type binding before `b.instantiate`; do not claim inference-only or one-step literal preservation. |
| Pyright ignores bare PEP 695 alias generic defaults | T06's retained `probes/alias_default_bare.py`; lead probe uses `type DACAlias = DACPorts` | Optional class-level TypeVar default (`DACPorts`/`type DACAlias = DACPorts`) or explicit alias specialization; conformance does not require any `DACPorts` default. |
| Mypy joins incomparable same-TypeVar inputs while others form unions | T02, T06, T05 | Do not assert a specific widened type; contract only "not proven equal". |
| Union definition instantiation erases concrete D in mypy | T05 (`pick_ports`, `union_occurrence_type`) | Rely on `.ports: P`; do not depend on concrete `D` after a union; mypy gives `Reified[object, P]`, others a union. |
| Pyright/ty narrow annotated locals/tuple elements | T01, T04, T05, T06 | Test erasure/covariance through function boundaries (or helper returns). |
| Pyrefly misses covariant mutable Protocol declaration | T02 | Informational only; retain fixture as documented mismatch. |
| Zuban reports unreachable code for runtime `type(x) is not int` guard | T05 | Factor guard through `object`-typed helper. |
| ty reports redundant cast in T07 direct model check | T07 `results/model-checkers.json`, ty exit 1 / 0 errors, `runtime_model.py:376` | Location-only runner reports PASS; prefer removing the redundant cast or qualify the result as 0 errors plus one warning. |
| Pyright ignores hidden-directory fixtures; strict config needs local `py.typed` | Harness fixes, all tasks | Visible fixture dirs and task-local `py.typed`; documented self-test. |
| Static conformance harness limits | `test_dsl_typecheck.py`: only locked mypy/Pyright, broad marker code alternatives, no message checks | Use as the required static gate; keep optional checkers informational unless owner promotes them. Markers are version-specific and should be revisited on checker upgrades. |

### 5.2 Genuine Python typing limits / deliberately runtime-only rules

- **Arbitrary D/P coupling and conditional bounds:** no dependent TypeVar bounds
  (`[P, I: Connectable[P]]` rejected by all six, quoted or not); arbitrary
  `Reified[ResistorSpec, BJTPorts]` annotations remain expressible. Runtime
  trusted construction is mandatory. `CoupledDefinition[D,P]` is an optional
  consumer-side protocol only when `instantiate` returns `Reified[D,P]`.
- **Exact same-type equality:** repeated `T` unifies to a common supertype/union;
  it never proves equal interfaces, width, orientation or behavior.
- **Width/shape proofs:** tuple length, `width == len(ports)`, positivity,
  bool/zero rejection, literal arithmetic, range proofs and generic alias
  arguments cannot be proved/inspected as required; runtime `PortVector`
  validation is the enforcement point.
- **Export-vs-endpoint static separation:** one nominal `Port` surface makes
  `b.net` accept an export handle statically; a subtype would not help under
  `*Port`. Runtime role/scope checks are required unless the public Port type
  design changes.
- **Protocol runtime checks:** `@runtime_checkable` `isinstance` verifies member
  presence only, not types, mutability or semantics; it cannot substitute for
  static typing or explicit validation.
- **Runtime generic enforcement:** Python accepts `DACPorts[str]()` and
  dependent bounds at runtime; only static checkers reject them. Bounds/defaults
  must not be treated as runtime validation.
- **Explicit function type arguments:** `f[T](...)` is unsupported at runtime and
  by all six checkers; use class/alias specialization, overloads or typed
  helpers.
- **Mutable covariance:** both required checkers accept an unsound widening/write
  for covariant mutable dataclasses; public types must be frozen/read-only.
- **Union definition instantiation:** `P` is preserved, but mypy erases the
  concrete definition type to `object` while the other five preserve a union of
  occurrences; consumers must not rely on `D` in that case.
- **Deep finite recursion:** recursive traversals/materializers are bounded by
  Python recursion or an explicit bound; truly arbitrary finite nesting requires
  iterative algorithms and a stated resource policy. The suite requires finite
  depth 140 and rejects unbounded fresh expansion within a 1024-call bound; a
  fixed T07 cutoff of 128 is nonconforming.
- **Constructor behavior cannot be proven safe by static typing or a single
  build-time probe:** an interface constructor can condition behavior on the
  occurrence root address and change only during reification. Runtime
  verification of reconstructed field bindings, rejection of unsupported
  constructors, or defensive trusted field-setting is required; the suite's
  malicious-constructor case allows build-time rejection but not an uncaught
  instantiate-time error.
- **Custom definition snapshots and authority:** live custom definitions cannot
  be trusted to stay immutable after finalization, and dataclass copy/replace
  can forward authority fields. Runtime snapshotting/rejection and
  non-forwardable construction capability are required.
- **Public inspection representation:** the exact occurrence/port/net attribute
  names, tuple ordering, contextual addresses and error-base families are API
  decisions pinned by the conformance suite, not consequences of Python typing.
- **Electrical/behavioral equivalence:** none is proved by substitution,
  compatibility, runtime construction or valid topology.

### 5.3 Proposed specification adjustments (for owner review)

1. **§5.3 / §8.3 / §8.6:** state that `@dataclass(frozen=True)` alone does not
   establish portable PEP 695 auto-covariance in required tools; adopt explicit
   covariant `TypeVar` declarations (recommended) or read-only property classes.
   If a class generic default is retained, use a TypeVar default on the explicit
   class rather than relying on bare PEP 695 alias defaults. Note that §5.3
   currently specifies no `DACPorts` default; adding one is an API extension.
2. **§5.3:** add the immutable built-in tuple container check to the reference
   `PortVector` validation (prose already requires immutable tuples; the snippet
   only checks width/count). Decide explicitly whether tuple subclasses are
   rejected and whether non-tuple containers raise `TypeError` or `ValueError`.
3. **§8.7 / §14.9 / §15.1 / §15.4:** state that typed literal input alone is
   insufficient in Pyright for an unconstrained generic call. Add expected-type
   bindings and/or finite literal overloads; make exact literal inference an
   explicit test contract with the overload list documented. For the §15.1
   builder path, either use overloads or bind the block in a separate step;
   a one-step annotation around `b.instantiate` is not portable to Pyright.
4. **§15.2:** reiterate that arbitrary inconsistent `Reified[D,P]` type
   expressions cannot be rejected statically; protect construction with a
   trusted hook and runtime validation. Do not promise static rejection for
   foreign/duplicate endpoints or unknown cardinality without a tested mechanism.
5. **§8.2 / §16.2:** settle construction context and pairing ownership —
   `Definition.instantiate(name)` currently has no scope parameter. An explicit
   trusted builder context or builder-owned factory is preferable to hidden
   context propagation; define which object owns declared port metadata.
6. **§12 / §16.2:** specify builder failure/retry semantics, duplicate
   `no_connect` policy, cycle-detection timing, one-shot/premature/unused-expose
   behavior, empty-name rules, and finite-expansion/resource limits. The
   conformance suite rejects a fixed 128 cutoff (depth 140 must work); failed-
   builder poison-or-repair and duplicate-`no_connect` idempotent-or-reject
   remain open.
7. **§4.2 / §16.2:** define block/handle equality explicitly. Recommend an
   explicit topology-equivalence operation and identity-based occurrence/handle
   equality rather than relying on incidental dataclass `==`.
8. **§14.11:** add definition aliases for comparator, timer latch, buffer and
   controlled sink and consider the parameterized `ne555_functional_from`
   factory; §9.2 currently lists the specs but §14.11 instantiates only concrete
   primitives although replacement is part of the contract.
9. **§8.6:** align wording on one-TypeVar inference with observed behavior:
   mypy chooses a common supertype, others a union; both reject exact uses, and
   no specific widened type is portable.
10. **§16.3:** retain explicit deferral of arbitrary nested buses, dynamic
    schemas, dependent arithmetic, static length/range proofs and static
    export-vs-endpoint separation; link each to its runtime enforcement rule.
11. **§5.2 / §13 / §16.2:** promote or explicitly document the conformance
    inspection surface: occurrence `path`/`identity`/`definition`/typed `ports`/
    `children`/`nets`/`local_ports`/`port_bindings`/`opens`; `Port` contextual
    `address` and hashable `identity`; `Net` `name`/`endpoints`; string+int
    structured paths; eager in-construction inspection. Tests pin these beyond
    the spec's deferred wording.
12. **§9.1–9.2 / §14.11:** require the active occurrence aliases/classes,
    physical op-amp/comparator spec classes, lamp/latch/buffer/sink vocabulary
    and active interfaces; make `CapacitorSpec`/`ElectrolyticCapacitorSpec`
    constructible metadata bases with no instantiation hook; state that aliases
    have non-callable/non-`isinstance` behavior (PEP 695 `TypeAliasType` is the
    natural implementation; the suite does not assert that runtime class); pin
    exact component field names/optionals.
    Promote `ComparatorDef`/`TimerLatchDef`/`BufferDef`/`ControlledSinkDef` to
    required public aliases. Clarify that `ne555_functional_from`, composite
    wrapper blocks, overloaded `r2r_ladder` and `r2r_ladder_generic` are
    fixture declarations unless separately adopted.
13. **§5.3 / §8.3 / §16.2:** state supported interface rules precisely:
    top-level `Port`, empty tuple and empty frozen dataclass are accepted;
    direct-`Port` tuples/vectors and nested frozen dataclasses are supported;
    container-of-container buses, scalar metadata, `init=False` fields and
    required `InitVar` are rejected; exact concrete nominal types are preserved;
    traversal order is dataclass declaration order then container index order.
    This resolves the apparent §5.3 "order and nesting" tension with §16.3.
14. **§12 / §16.2:** add finalization-time revalidation of nested/mutated
    `PortVector` contents and foreign export provenance, binding-preservation
    checks for custom interface constructors, and a stated rule for rejecting or
    deflecting transforming constructors. Include non-forwardable construction
    authority and typed-leaf provenance validation in the trusted construction
    contract.
15. **Test/API policy:** align README and tests on exception base classes and
    message requirements; document one-shot builder/premature-use/empty-name/
    unused-expose/export-identity policies; decide whether `assert_well_formed`
    or the README governs repeated same-export-handle identity. Keep the
    conformance static gate on locked mypy/Pyright unless optional checkers are
    deliberately promoted.

## 6. Recommended implementation sequence

The conformance suite (`e1263c7`) is now the acceptance contract. Until the
owner resolves its open test/README issues (§10 and the detailed audit), use it
as the target and keep the audited deviations explicit.

1. **Settle test/spec contract decisions first:** exception base policy,
   transforming-constructor policy, finite-expansion resource bound, repeated
   export-handle identity, supported custom definitions, and which test-pinned
   policies (inspection surface, one-shot/premature/empty-name/unused-expose,
   active field names) become normative. Update the spec/README accordingly.
2. **Public typing surface and exports:** export the 71 names required by the
   typing/reference fixtures, explicit covariant `Connectable`/`Definition`/`Reified`/
   `Block`/`PortVector`/`DACPorts`, non-callable/non-`isinstance` aliases
   (PEP 695 `TypeAliasType` is natural), active
   aliases/interfaces/spec classes, `Port`/`Net` nominality, and the builder
   signatures. Make the package pass `test_dsl_typecheck.py` for positive and
   negative fixtures (391 markers) under locked mypy/Pyright before runtime work.
3. **Widths and components:** implement `PortVector`/`DACPorts` (no default
   required) with runtime validation and finalization revalidation; implement the
   complete 18-spec component vocabulary, base-capacitor metadata bases with no
   hook, real `dimensional` validation, exact interfaces/aliases and trusted raw
   `Reified` rejection. Verify T03/T04/T05 static patterns and component tests.
4. **Trusted construction and interface contract:** implement non-forwardable
   authority, exact contextual `Port.address`/hashable identity, full
   `local_ports`/`port_bindings` projection, deterministic traversal/reification
   of frozen dataclasses, direct `Port` tuples and `PortVector`, exact nominal
   type preservation, mixed-scope foreign-export rejection, constructor-binding
   verification and build-time vector revalidation. Keep the internal rebuild
   cast isolated.
5. **Graph/builder runtime:** implement the eager scoped occurrence model,
   namespaces, atomic net/no-connect/expose rules, terminal completion,
   one-shot lifecycle, failed-finalization non-publication, nested/concurrent
   builders, identity-based occurrence equality, custom-definition snapshots,
   leaf-provenance checks, detached `Block.instantiate`, and cycle handling.
   Remove the fixed depth-128 cutoff; support finite depth 140 and reject
   unbounded expansion with a documented resource policy and no
   `RecursionError`.
6. **Reference circuits:** implement the generic builder/composite capabilities
   required by the fixture and run all 34 reference tests. All twelve §14
   circuits now have independent topology/effective-connectivity/rebuild oracles;
   T07's partial divider/R-2R/feedback coverage is no longer the acceptance
   limit. Keep fixture-only factories/overloads in the test fixture unless the
   owner promotes them.
7. **Consumer/interpretation boundary:** implement only on concrete experiment
   demand, preserving model provenance, ratings and uncertainty. No simulator,
   layout or physical-design claims in the declaration library.
8. **CI/tool policy:** make the conformance suite's locked mypy/Pyright gate
   required; keep ty/basedpyright/Pyrefly/Zuban as informational experiment/CI
   observations unless promoted. Rerun on pinned versions because frozen-
   dataclass variance, literal inference, diagnostics and defaults are
   version-sensitive.

## 7. Open owner decisions

**Settled by the conformance suite (document explicitly):**

- Raw public `Reified`/`Port` construction must fail, including matching pairs;
  construction authority must be non-forwardable.
- Occurrences compare by instance identity; `Block` structural equality is not
  required.
- `DACPorts` has no required generic default.
- The complete active vocabulary, aliases/interfaces and exact component fields
  are public; base capacitor specs are constructible metadata without hooks.
- All twelve §14 circuits and their rebuild behavior are in scope.
- Finite containment to depth 140 must work; a fixed 128 cutoff is invalid.
- Separate `expose` calls give distinct public identities; detached
  `Block.instantiate` and nested builders must work; failed finalization must
  not publish; duplicate `no_connect` may be idempotent or rejected.
- The concrete inspection surface and contextual `Port.address` are required.

**Still open:**

- Exception base classes/messages: reconcile README "implementation choice"
  with component/interface `TypeError`/`ValueError` and graph
  `ValueError`/`TypeError`/`RuntimeError` plus message fragments.
- Transforming-constructor policy: reject custom `__post_init__`/path-dependent
  constructors at build, or verify bindings and use a trusted field-setting
  fallback at reification; whether instantiate-time rejection should be allowed.
- Finite-expansion policy above depth 140 and below the 1024-call infinite test
  bound; iterative materialization and exact cycle-detection expectations.
- Repeated same-export-handle identity policy vs the graph oracle; unused
  expose tolerance; one-shot/premature-use/empty-name policies; definition
  object identity assertions.
- Supported custom definitions: accept arbitrary structural hooks vs
  frozen/snapshottable definitions; add non-`replace` provenance attacks if
  builder-level validation is required.
- Whether `ne555_functional_from`, composite wrapper blocks, overloaded
  `r2r_ladder`/`r2r_ladder_generic` stay fixture-only or become public API.
- `NE555Spec` default part, inductor optional ratings, and `BJTSpec`
  constructibility; whether T04 stand-ins are retired.
- `PortVector` tuple-subclass/exception policy; implementation of `DACPorts`
  metadata validation; interface rebuild cast vs generated/trusted reifiers.
- Frozen dataclass explicit covariance versus PEP 695 read-only property classes
  (tests require covariance, not a specific syntax).
- Declaration-side vs occurrence-side `Port` type separation and
  `runtime_checkable` policy.
- Test-suite corrections/strengthening from
  [`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md) §5.
- CI hardening beyond the new static harness (optional-checker gate, checker
  upgrades).

## 8. Evidence limits

- The eight experiments are disposable proofs, not a complete circuit DSL. No
  production graph, simulator, layout, model library or physical validation was
  implemented. The later conformance suite now specifies tests/oracles for all
  twelve §14 circuits, but the current package is still a red WIP: 420 of 424
  tests fail because public exports/builder runtime are absent.
- Within the experiments, T07 implements only the divider, R-2R and feedback
  topologies; its row 26 rebuild sample is limited. That limitation is no longer
  the acceptance boundary: the conformance reference tests cover all twelve §14
  circuits. The suite's own coverage and oracle limitations are catalogued in
  [`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md).
- Internal unchecked boundaries are confined to runtime reconstruction
  (`T08-interface-reification/interface_model.py`: one flagged cast;
  `T07-runtime-graph/runtime_model.py`: two guarded container casts plus one
  flagged rebuild cast); static fixtures use no cast/`Any`/ignore. T07's probe
  has one explicit `noqa` catch-all to report wrong exception types.
- Raw result files under `results/` are ignored by git; commands and results are
  summarized in each report and rerun by the lead. The lead's checker/runtime
  reruns and central probes all passed as recorded above. T08's exploratory
  typed-literal variable probe is report-only; no raw JSON/source was retained
  for it, though its observation agrees with raw-verified T03/T05/T06 results.
- Remote synchronization and all checks were performed locally; nothing was
  committed or pushed, and no PR was opened.

## 9. Independent review and disposition

An independent reviewer, given read-only access to the specification, all eight
reports, raw results and harness, audited this synthesis. Verdict: **accept with
corrections; no blocking issues**. The reviewer independently reran all eight
acceptance gates, all runtime probes, the harness smoke test, the central
strategy probe, direct model checks, marker counts, representative diagnostic
reasons, link resolution and git status. It confirmed that required gates really
pass, T07's probe totals match its report, the recommended declaration
combinations are supported, and no tracked/production file changed.

All corrections were applied to this report:

1. **Builder literal-width coverage (real gap):** the expected-type alternative
   was only demonstrated at the factory and in a two-step binding before
   `b.instantiate`; a one-step annotation fails Pyright/basedpyright. Added
   retained [`central/builder_literal_probe.py`](central/builder_literal_probe.py)
   (both portable paths pass all six) and
   [`central/builder_literal_one_step_probe.py`](central/builder_literal_one_step_probe.py)
   (records the divergence), and narrowed §4.3 and §5.1 accordingly.
2. **T07 row counts:** row 26 rebuild breadth is limited to divider/R-2R/feedback.
   §3 now reports 21 fully owned rows, 3 supporting rows (20–22), row 24
   DSL-valid with a consumer stub, and row 26 breadth-limited.
3. **Evidence attribution:** bare PEP 695 alias-default evidence is credited to
   T06's retained probe; the lead probe only verifies the supported
   `type DACAlias = DACPorts` combination.
4. **T08 citation scope:** T08 is no longer cited as a raw §14.9/§15.1 required
   failure; its typed-literal observation is noted as exploratory/report-only.
5. **Mismatch wording:** informational mismatches on acceptance files are
   described as retained mismatches, not as outside the acceptance set.
6. **T07 ty warning and cast count:** direct T07 model check is qualified as
   zero errors plus one ty `redundant-cast` warning at
   `runtime_model.py:376`; T07's three casts and T08's one cast are distinguished.
7. **Citation/path precision:** direct model check paths and narrowing citations
   were corrected (T02 dropped from the annotated-local list); the T07 custom-
   definition equality collision caveat was added.
8. **Missing findings/decisions:** union definition-instantiation behavior,
   T08's static acceptance of runtime-rejected container/protocol values,
   `PortVector` tuple/exception policy, `BJTSpec` constructibility, `DACPorts`
   field validation, class-default spec-extension status, rebuild-cast policy and
   runner/CI hardening were added to the conclusions/owner decisions.

Reviewer caveats left explicitly open: the reviewer did not contact the remote
or verify PR state (local refs only); T08's exploratory typed-literal probe has
no retained raw result; not every exploratory probe was rerun individually;
T07 row 24 has no real adapter/simulator consumer; and no single fixture combines
every recommended detail simultaneously (the central probes cover the previously
missing composition piecewise). These limitations are consistent with the
disposable experimental scope and are not claims of production readiness.

This review predates commit `e1263c7`. Its verdict applies to the experiment
evidence and is retained for provenance; the conformance-suite reanalysis and
its test-contract corrections are in §10 and
[`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md).

## 10. Conformance-suite reanalysis (commit `e1263c7`)

### 10.1 Current state

The owner added 17 files / 6,108 lines and 423 test cases under `circuit/tests/`
in commit `e1263c7` (424 tests are collected including the pre-existing
`test_package.py`). The tree is one commit ahead of `origin/main`; the test
commit is unpushed. Baseline under `uv run --locked pytest circuit/tests`:
**424 collected, 420 failed, 4 passed**. All 416 runtime failures are missing
public API (`circuit/__init__.py` exports nothing; no `BlockBuilder`/`Block`
runtime); the four static-gate failures include missing exports plus WIP-source
strict diagnostics. Untracked WIP `core.py`/`interfaces.py`/`components.py`
exist. The test modules themselves collect cleanly and their independent checker
harness passes.

| Module | Tests | Baseline |
|---|---:|---|
| `test_dsl_components.py` | 218 | 218 failed |
| `test_dsl_interfaces.py` | 74 | 74 failed |
| `test_dsl_graph.py` | 90 | 90 failed |
| `test_reference_circuits.py` | 34 | 34 failed |
| `test_dsl_typecheck.py` | 6 | 4 failed, 2 harness tests passed |
| `test_dsl_boundaries.py` | 1 | passed |
| `test_package.py` (pre-existing) | 1 | passed |

The static fixtures contain 391 negative markers. An audit-only isolated model
snapshot was reported to pass the positive/negative gates (six test cases
including the two harness cases; 5.09 s) and every marker, with no unmarked
diagnostics; the mirror/output were not retained, so this is audit-reported
rather than reproducible from the tree. It supports satisfiability of the
positive fixtures and soundness of the negative markers under mypy 2.4.1 and
Pyright 1.1.414; it is not evidence that the current WIP package passes. The
suite's static gate intentionally covers only those two required checkers.

### 10.2 Conclusions that supersede the experiments

The conformance suite is now the acceptance contract. Its additions require
revising the earlier prototype recommendations:

- **Trusted construction:** raw public `Reified(name, definition, ports)` must
  fail for all untrusted calls, including a matching pair; T04's matching
  constructible pair is obsolete. Authority must not be forwarded by
  `dataclasses.replace`/copy (required `InitVar`/private capability or explicit
  copy hooks), and hook-returned typed interface leaves must be provenance-
  valid, not merely contained in a nominally correct container.
- **Identity/equality:** occurrences must compare by instance identity
  (two empty same-name occurrences unequal); T07's occurrence dataclass excluded
  identity from comparison. `Block` structural equality is optional; topology
  is checked independently by tests.
- **Depth/finiteness:** T07's fixed depth-128 cutoff is invalid; finite
  containment to depth 140 must materialize. Infinite fresh expansion must fail
  without `RecursionError` within the test's 1024-call bound. Use iterative
  materialization and a documented resource policy; exact self/mutual re-entry
  detection remains valuable.
- **Custom definitions:** finalized blocks must snapshot/freeze mutable custom
  definition topology and values or reject unsupported definitions; cached hook
  occurrences must not be re-registered; T07's live-template rematerialization
  drifts after mutation and fails.
- **Interface/reification integration:** public `Port.address` is the full
  contextual tuple `(*occurrence.path, *interface_path)` and `identity` is
  hashable; T08's interface-relative address model must be adapted. The builder
  must reject foreign/mixed-scope exports, revalidate mutated vectors at
  finalization, preserve exact concrete nominal types and verify reconstructed
  field bindings against a constructor that swaps/duplicates/replaces
  endpoints. Top-level `Port`, empty tuple/empty frozen dataclass and custom
  keyword-only `__init__` are supported; nested container-of-container buses,
  scalar metadata, `init=False` fields and required `InitVar` are rejected.
- **Full reference scope:** all twelve §14 circuits are now implemented with
  independent topology/effective-connectivity oracles, three-instance rebuild
  checks, nested factory builders and direct detached `Block.instantiate`.
  T07's partial divider/R-2R/feedback coverage is no longer the acceptance
  boundary. T05's literal-width workaround is adopted in the fixture (overloads
  1/4/8 + generic fallback and a raw generic helper); `DACPorts` default is
  explicitly not required (T06/REPORT recommendation downgraded to optional).
- **API and vocabulary:** 71 public names are required by the typing/reference
  fixtures, including complete
  active/lamp/primitives, active interfaces, exact occurrence aliases,
  `ComparatorDef`/`TimerLatchDef`/`BufferDef`/`ControlledSinkDef`, constructible
  metadata-only capacitor bases, non-callable/non-`isinstance` alias behavior
  (the tests do not assert the `TypeAliasType` runtime representation), exact
  component fields and explicit covariance/read-only values. The public builder
  must integrate
  scoped graph validation, provenance, lifecycle/atomicity and trusted
  construction rather than delegating to separate components.

### 10.3 Test-quality and contract issues to settle

The suite's core oracles are strong and all twelve reference topologies were
independently checked with no expected-graph errors. The detailed audit found
these issues for owner disposition:

1. **Exception base-class policy is under-specified:** README says the domain
   exception hierarchy is an implementation choice; component/interface tests
   accept only `TypeError`/`ValueError`, graph tests accept `(ValueError,
   TypeError, RuntimeError)` and require selected message fragments, and T01's
   prototype used `ConstructionError(RuntimeError)`. A hierarchy deriving from
   `ValueError`/`TypeError` satisfies both; the message fragments align with
   spec §12 SHOULD.
2. **Malicious-constructor test:** the `duplicate`/`replace` branches trigger
   only when `Port.address[:1] == ("ROOT",)`; the test never asserts the branch
   fired, and it allows rejection at `build` but not at `block.instantiate`.
   Clarify supported-constructor policy, assert the branch, or allow
   instantiate-time rejection.
3. **Depth policy:** depth 140 and a 1024-call fresh-recursion probe allow an
   arbitrary fixed bound in `(140, 1024]`; the spec has no numeric limit.
   Document the resource policy and consider exact cycle-detection tests.
4. **Repeated export-handle policy:** README/interfaces allow canonical shared
   identity; `test_dsl_graph.assert_well_formed` assumes one unique identity per
   path (latent conflict; no graph test currently reuses one expose handle).
5. **Potential vacuity:** blocking `replace` via `InitVar` makes replace-attack
   tests pass before builder provenance is exercised; rejecting all plain-class
   custom definitions weakens recursion/cache/mutable-definition tests. If
   builder provenance is required, add a non-`replace` forgery test and define
   supported custom definitions. The detached-endpoint case also falls back to
   a foreign port if direct `spec.instantiate` is rejected, so detached-handle
   rejection is not guaranteed to be exercised.
6. **Oracle/coverage gaps:** reference ordering collapsed to dicts, definition
   identity not checked, several tests omit `assert_definitions`, 555
   substitutions are symmetric/all-at-once; component `False` tolerance, base
   metadata positives, multi-terminal `local_ports` order and broader alias
   samples; interface count-only `opens`, under-asserted identity disjointness,
   dict-based projection duplicate risk; `assert_well_formed` checks `Block`
   binding keys/values (including root) but skips typed `ports` fields,
   non-`Block` bindings and endpoint class checks; static markers broadly allow
   code alternatives and do not check messages; missing negative cases include
   `no_connect`, `BlockInstance` as definition, and `requires_bjt`/
   `accepts_resistor_def`/`accepts_bjt_def` wrong-family uses (occurrence-as-
   definition is covered for matrix `accepts_*_def` consumers; electrolytic
   P-bound failure is combined, not isolated). The positive static gate checks
   all package sources strictly, so internal style becomes test contract.
7. **API pins beyond spec:** inspection attribute names/ordering, one-shot and
   premature-use lifecycle, unused-expose tolerance, empty-string name
   rejection, definition object identity, exact active spec/alias names/fields,
   non-callable/non-`isinstance` alias behavior (the specific `TypeAliasType`
   representation is not asserted), exact concrete types,
   `not hasattr(spec, "ports")` and custom keyword constructors. Promote them in
   spec/README or relax tests where they are not intended public contract.

The full prioritized list, file/test citations, commands and recommended
test/contract changes are in
[`CIRCUIT_TEST_SUITE_AUDIT.md`](CIRCUIT_TEST_SUITE_AUDIT.md). These are test
contract/quality issues, not evidence that the DSL is unimplementable; the
416 runtime failures are implementation absence, while the four static failures
also include WIP-source strict-hygiene diagnostics.
