# T08 — Interface traversal, immutable containers, and endpoint reification

Disposable proof for `docs/circuit-dsl-spec-v0.1.md`; not production DSL code.
No files in `circuit/`, `dimensional/`, the shared harness, dependencies or
another experiment directory were modified by T08. The shared runner and
`pyrightconfig.json` were updated by the lead during this run; the final
results below were produced against the updated harness in one consistent run.

## 0. Final status

| Gate | Tool/version | Verdict |
|---|---|---|
| Required | mypy 2.4.1 | **PASS** — all 10 expected diagnostic locations matched; 0 unexpected diagnostics |
| Required | Pyright 1.1.414 (`--level error`, strict project) | **PASS** — all 10 expected diagnostic locations matched; 0 unexpected diagnostics |
| Informational | ty 1.5.0 | **PASS** — all 10 expected locations matched |
| Informational | basedpyright 1.40.2 | **PASS** — all 10 expected locations matched |
| Informational | pyrefly 1.5.3 | **PASS** — all 10 expected locations matched |
| Informational | zuban 0.11.2 | **PASS** — all 10 expected locations matched |
| Supplementary | all six on `interface_model.py` as an explicit source file | **PASS** — 0 diagnostics in every tool |
| Runtime | `runtime_probe.py` on CPython 3.14.10 | **PASS** — `T08 runtime PASS: 502 assertions` |

`checkers.json` records `expected == actual` for every case file in every tool.
Tools exit 1 on the primary run because the negative fixtures intentionally
contain errors; the runner exits 0 because the required-tool comparisons pass.
The runtime probe exits 0.

Environment used for the recorded runs:

- repository HEAD: `8fc0746d4139773fbce00ab09083d6b61975527d` (local `main` matched `origin/main` at the start; remote fetch was blocked by host SSH-config permissions, so no remote state was changed);
- Python: CPython 3.14.10;
- tools measured with `--version`: mypy 2.4.1 (compiled), Pyright 1.1.414, ty 1.5.0, basedpyright 1.40.2 (based on Pyright 1.1.414), pyrefly 1.5.3, zuban 0.11.2;
- `pyrightconfig.json`: `typeCheckingMode: strict`, Python 3.14, `reportMissingTypeStubs` no longer suppressed, `reportUnusedImport`/`reportUnusedVariable` error.

## 1. Scope and requirement citations

`SCOPE.md` cites specification §§3.1–3.3, 5.1–5.2, 8.5, 8.7, 11, 14.9, 15.3
and 16.2–16.3. The v0.1 document has only §3.1 under §3 (`§3.2` and `§3.3` do
not exist), so §4.1–4.2 identity rules were also read for the occurrence and
reification requirements. Relevant requirements and where they are exercised:

| Spec / rule | Requirement used by T08 | Evidence |
|---|---|---|
| §3.1 | Public interfaces are immutable typed values; order is meaningful for buses. | Frozen dataclass fixtures, `PortVector` order/width checks, runtime paths. |
| §4.1–4.2 | Definitions and occurrences are distinct; instantiation creates fresh endpoint identities; deterministic contextual addresses; independent builds share no connectable identity; identity is not inferred from names, equality or values. | `Scope`, `EndpointId`, `NetId`, fresh-token matrix, independent-declaration checks, alias/copy tests, no-implicit-connectivity probe. |
| §5.1 | Interfaces are immutable descriptions; `Port` is the terminal reference type; nominal dataclass types are distinct even when structurally identical. | `OtherPorts` vs `DacPorts[Literal[4]]` negative fixtures; `HasBits4` structural fixtures. |
| §5.2 | Multiple public entries may expose one local net; instantiation exposes fresh occurrence-scoped handles in the same public interface type; export handles and occurrence endpoints share the nominal `Port` surface with runtime role/scope enforcement. | `Aliases` and `Pair` probes, `same_net`/`same_endpoint` matrix, fresh `Scope`, role checks, `Port` role validation, scope-reuse guard. |
| §5.3 | Reference `PortVector[P, N]` with positive width/cardinality validation; literal integer generics; order significant; immutable tuples and supported vectors preserve order/nesting; unknown, mutable or cyclic containers must not silently omit ports. | `PortVector` construction/rejection, widths 1/4/8, tuple/vector paths, rejection table, cycle probes. |
| §8.5 | Structural constraints use Protocol properties; structural compatibility does not replace nominal identity. | `HasBits4` positive (`DacPorts[Literal[4]]`, `OtherPorts`, `ManualBits4`) and negative (`DacPorts[int]`) fixtures; nominal `OtherPorts` → `DacPorts[Literal[4]]` rejection. |
| §8.6 | Type preservation for interface results; `assert_type` contracts. | Positive `assert_type` fixtures; observed `DacPorts`/`PortVector` invariant `N` in Pyright diagnostics (variance itself is owned by T02/T06). |
| §8.7 | Literal width preservation and generalization; unknown/arbitrary width cannot satisfy a literal requirement; do not assume bare literal inference retains a literal type in all checkers. | `inference_edges.py` bare-widening, explicit-specialization and generic-`N` cases; dynamic-width negatives; exploratory typed-literal probe. |
| §11 | Factories preserve literal width when statically known; dynamic widths remain `int`-parameterized. | `generic_factory`, `dynamic_width_remains_int`, `DacPorts[Literal[1]]`/`[Literal[8]]` cases. |
| §14.9 | `DACPorts[N]` with `n` ordered MSB-first bit ports plus `out`/`gnd`; n = 1, 4, 8; reject zero/negative widths and mismatched cardinalities; dynamic width carries `DACPorts[int]`. T08 tests the interface transport, not ladder construction. | Widths 1/4/8 vector order/binding, invalid widths/cardinalities, literal and `int` width static cases. |
| §15.3 | Runtime conformance rows relevant here: vector width/zero/negative/bool/cardinality; valid ordered bindings preserved under instantiation; repeated endpoint/alias behavior; export vs endpoint; two entries exposing one net; cyclic containment rejected; deterministic rebuild. Rows on net/connectivity validation belong to other tasks. | `runtime_probe.py` coverage items 1–8 in §6 and rejection table. |
| §15.4 | Python 3.14 importability; type preservation; structural constraints; explicit runtime rejection strategy for unsupported cases. | Six-tool runs, generic `P` fixtures, `runtime_only_boundary.py`, runtime probe. |
| §16.1 | Approved decisions 3–6, 8–9: explicit net memberships, no implicit connectivity, fresh occurrence identity, nominal+structural interfaces, vector width preserved. | Runtime identity/net probes; static exact-`P` fixtures. |
| §16.2 | Open API rows: supported interface containers; port-vector cardinality; scope identity/equality/paths; declaration-side vs occurrence-side handles. | Supported-container table, one-shot `Scope`, first-encounter canonical paths, role-scoped handles. |
| §16.3 | Deferred: arbitrary nested buses, dynamic interface schemas, dependent width arithmetic, static length proofs. | Boundary table and rejected cases; no silent expansion. |
| Constitution §3, §7, §8; experiments README | Invalid/unsupported states remain distinguishable; report actual commands and evidence; no fixture suppressions, `Any`, or outcome-forcing casts; isolate and flag any internal unchecked boundary. | Explicit `InterfaceError` paths; commands/results below; single flagged internal cast; no `ignore`/`Any`/cast in fixtures or probe. |

## 2. Prototype declarations

`interface_model.py` (task root, shared by static fixtures and runtime probe):

```python
class InterfaceError(ValueError): ...

@dataclass(frozen=True)
class InterfacePath:
    segments: tuple[str | int, ...] = ()
    def child(self, segment: str | int) -> InterfacePath: ...
    def render(self) -> str: ...                 # "$.a[0].b"

@dataclass(frozen=True)
class NetId:
    scope_token: object
    local_name: str

@dataclass(frozen=True)
class EndpointId:
    scope_token: object
    address: InterfacePath

@dataclass(frozen=True, eq=False)
class Port:
    endpoint_id: EndpointId
    net_id: NetId
    role: Literal["export", "endpoint"]
    # __post_init__ validates role

class Scope:
    def __init__(self, label: str) -> None: ...
    @property
    def token(self) -> object: ...
    def claim_occurrence(self) -> None: ...      # one reification per scope
    def net(self, local_name: str) -> NetId: ...
    def export(self, name: str, net: NetId) -> Port: ...
    def endpoint(self, path: InterfacePath, net: NetId) -> Port: ...

@dataclass(frozen=True)
class PortVector[P, N: int]:
    width: N
    ports: tuple[P, ...]
    # __post_init__: width is exact int >= 1; ports is exact tuple; len == width

@dataclass(frozen=True)
class PortLeaf:
    port: Port
    paths: tuple[InterfacePath, ...]

def same_endpoint(left: Port, right: Port) -> bool: ...
def same_net(left: Port, right: Port) -> bool: ...
def enumerate_interface(value: object) -> tuple[PortLeaf, ...]: ...
def reify_interface[P](value: P, *, scope: Scope) -> P: ...
```

Traversal design:

- Dispatch order: exact `Port` → exact `PortVector` → exact plain `tuple` →
  frozen dataclass instance → explicit rejection branches. Exact-type checks
  deliberately exclude subclasses (`tuple` subclasses/namedtuples, custom
  vector subclasses, `Port` subclasses).
- Supported containers are validated before rebuilding. Tuples and vectors
  accept only direct `Port` entries; container-of-container buses are rejected
  as deferred with the offending index path.
- Dataclass traversal uses `dataclasses.fields` metadata (declaration order,
  inherited base fields first, `init` flag) and `__dataclass_params__.frozen`.
  Rebuild calls `type(value)(**replacements)` with every `init=True` field by
  keyword. Non-init fields, missing constructor/`InitVar` arguments and
  constructors returning a different concrete type are rejected.
- Semantic endpoint key is `EndpointId` value; `Port` object identity and
  dataclass equality do not define endpoint identity (`Port` is `eq=False`,
  `same_endpoint`/`same_net` are explicit). Repeated aliases are memoized to one
  reified `Port`; conflicting copies (same `EndpointId`, different net or
  role) are rejected.
- Reification allocates fresh `Scope`-token endpoints in role `endpoint` and
  maps each unique input `NetId` to one fresh output `NetId` with the same local
  name, preserving pairwise net equivalence but never crossing occurrence
  scopes. A reified endpoint's canonical address is its first encounter path.
- A scope can be claimed by at most one `reify_interface` call; accidental
  reuse raises `InterfaceError` instead of leaking identities.
- Cycle detection tracks active dataclass identities; only dataclasses can
  recurse arbitrarily because tuples/vectors accept only direct `Port` leaves.
- **Static boundary:** all public signatures are typed; no public API uses
  `Any`. `enumerate_interface` accepts `object` because support is a runtime
  traversal rule; `reify_interface[P]` preserves `P` through the generic
  return. One internal `cast(P, rebuilt)` at the reconstruction return is
  isolated and flagged `T08-UNCHECKED`: ordinary Python typing cannot prove a
  dynamic same-type rebuild. Static fixtures and the runtime probe use no
  `ignore`, `Any`, or cast.

Layout and harness notes:

- `interface_model.py` stays at the task root as the shared prototype module;
  `cases/interface_fixtures.py` holds shared fixture declarations.
- Empty `py.typed` markers exist at the task root and in `cases/`. They assert
  that these local modules are typed; they are not suppressions. With
  `reportMissingTypeStubs` active, Pyright 1.1.414 classifies modules resolved
  through `PYTHONPATH`/`MYPYPATH` search paths as library modules and otherwise
  reports `reportMissingTypeStubs` for our own local modules.
- Because mypy and Pyright treat `PYTHONPATH`/`MYPYPATH`-resolved imports as
  external/library modules in the case-only run, the prototype body was also
  run through the same six tools as an explicit source file
  (`results/checkers-model.json`). Both runs are reported separately below.
- `runtime_probe.py` intentionally constructs invalid values to test rejection;
  it is not part of the static fixture graph and is not type-checked by the
  runner.

## 3. Supported and rejected interface containers

| Value / container | Result | Traversal / reification behavior |
|---|---|---|
| `Port` (top-level or leaf) | **Supported** | One leaf; top-level path `$`; reified fresh endpoint with empty address; field/vector paths otherwise. |
| `PortVector[Port, N]` | **Supported** | Width exact `int >= 1`, cardinality `len(ports) == width`, `ports` exact `tuple`; order preserved; same concrete `PortVector` rebuilt. Empty/zero/negative/bool/non-int widths, non-tuple ports and mismatches rejected. |
| Plain `tuple[Port, ...]` | **Supported** | Ordered; empty `()` accepted; top-level and nested; tuple rebuilt; exact tuple length/`P` preserved statically. |
| Frozen dataclass with supported fields | **Supported** | Field order (including inherited base fields) and names preserved; nested dataclasses traversed recursively; exact concrete type rebuilt. `slots=True`, `kw_only=True`, custom keyword `__init__`, and empty frozen dataclass accepted. |
| Nested frozen dataclasses | **Supported** | Recursive; runtime tested to three levels (`Outer` → `Composite` → `Inner`); paths prefixed by field names. |
| Aliased entries / repeated references | **Supported** | Same semantic `EndpointId` (same object or copied handle) appears once with all paths; reified handle memoized. Repeated containers (diamond dataclass/tuple) are not cycles; each field gets its own rebuilt container while leaf handles stay shared. Distinct exports bound to one net keep distinct endpoints and shared net. |
| Empty tuple / empty interface dataclass | **Supported** | Enumerate to `()`; empty tuple reifies to `()`; empty frozen dataclass reifies to a fresh equal instance. Empty `PortVector` is rejected by the positive-width invariant. |
| Strings, `bytes`, `bytearray` | **Rejected** | `Text/bytes are not interface containers`; never iterated as characters/bytes. |
| Mappings (`dict`, `MappingProxyType`, any `Mapping`) | **Rejected** | `Mappings are not supported interface containers`; immutable mapping proxy is still not a bus. |
| Arbitrary iterables (`list`, `set`, `frozenset`, `range`, generator, custom `Iterable`) | **Rejected** | `Unsupported iterable interface container <type>`; generators/custom iterables are never consumed. |
| Namedtuple / tuple subclass | **Rejected** | Not a plain `tuple`; rejected as an unsupported iterable container rather than silently flattened. |
| Unknown container object, structural Protocol object, dataclass class object | **Rejected** | `Unsupported non-Port leaf <type>`; structural Protocol satisfaction does not make a non-dataclass reifiable. |
| Mutable dataclass / nested mutable dataclass | **Rejected** | `Mutable dataclass <type>`; nested mutable containers (list/mapping fields) rejected at their field path. |
| Non-Port scalar leaves (`int`, `None`, arbitrary objects) | **Rejected** | `Unsupported non-Port leaf <type> at <path>` (strings/bytes use the text/bytes rejection); interface dataclasses are pure port compositions. |
| Container-of-container buses (tuple of tuples, vector of vectors, tuple/vector of dataclasses) | **Rejected / deferred** | `Only direct Port <tuple|vector> entries are supported at <path[i]>; nested buses are deferred`. |
| Direct cyclic dataclass references (self, mutual) | **Rejected** | `Cyclic interface container at <path>`; finite deterministic error, no unbounded recursion. |
| Cyclic mutable containers (`list`/`dict` cycles) | **Rejected** | Rejected by container kind before traversal; no recursion. |
| Mutated frozen vector state (`width`/`ports` changed via `object.__setattr__`) | **Rejected** | Revalidated during traversal and reported as `InterfaceError` at the vector path. |
| Non-init dataclass field, required `InitVar`, constructor requiring extra metadata | **Rejected** | `Non-init dataclass field <name>` or `Constructor must accept every field by keyword at <path>: ...`. |
| Dynamic mapping-based schema / dynamic interface registry | **Deferred** | Not implemented; maps are rejected. A dynamically generated frozen dataclass would satisfy the documented metadata/constructor contract, but no dynamic-schema API is claimed. |

## 4. Static experiments

### 4.1 Fixture files

| File | Role | Expected errors |
|---|---|---|
| `cases/interface_fixtures.py` | Frozen interface declarations: nested, composite (tuple + empty tuple + alias), slots/kw-only, generic `DacPorts[N]`, nominal `OtherPorts`, structural `HasBits4`, typed consumers. | none |
| `cases/positive_signatures.py` | Exact-`P` preservation and positive inference: generic `P`, concrete `DacPorts[Literal[4]]`, literal widths 1/4/8, composite paths, slots, scalar `Port`, ordered/empty tuple, `PortVector`, generic/dynamic widths, structural protocol preservation, nominal structural compatibility. | none |
| `cases/negative_signatures.py` | Nominal vs structural rejection, literal width rejection, frozen write protection, vector element type, exact tuple arity. | 9 marked lines |
| `cases/inference_edges.py` | Literal-width constructor boundaries: bare widening, explicit specialization, generic `N`, widened integer rejection. | 1 marked line |
| `cases/runtime_only_boundary.py` | Proves static signatures accept unsupported `list`/`dict`/`ManualBits4` values and preserve their `P`, while runtime rejects them. | none |

No passing file has markers; no fixture uses `type: ignore`, `cast`, `Any` or a
type assertion to force an outcome. `assert_type` is used only for stated
positive inference contracts; negative expectations are expressed through
assignability, return types, typed consumer calls and immutable-assignment
diagnostics rather than suppressed or forced assertions.

### 4.2 Primary six-tool result

Command (exact documented form; `PYTHONPATH` contains the task directory):

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/T08-interface-reification \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T08-interface-reification/cases/*.py \
  --json docs/experiments/T08-interface-reification/results/checkers.json
```

Observed runner exit code: `0`. Runner stdout:

```text
mypy 2.4.1: PASS
pyright 1.1.414: PASS
ty 1.5.0: PASS
basedpyright 1.40.2: PASS
pyrefly 1.5.3: PASS
zuban 0.11.2: PASS
```

Every tool matched exactly these expected/actual lines (10 total):

- `cases/inference_edges.py`: `47`
- `cases/negative_signatures.py`: `18, 25, 30, 34, 38, 42, 46, 50, 56`
- all other files: `[]`

Raw JSON with full diagnostics: `results/checkers.json`. Summary text:
`results/checkers.txt`.

### 4.3 Prototype-body six-tool result

Because imported modules resolved from `PYTHONPATH`/`MYPYPATH` are treated as
external/library code by mypy and Pyright, the prototype body was also run as
an explicit source file with the same six tools:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/T08-interface-reification \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T08-interface-reification/interface_model.py \
  --json docs/experiments/T08-interface-reification/results/checkers-model.json
```

Observed runner exit code: `0`; all six tools `PASS` with zero diagnostics and
tool exit codes 0 (`results/checkers-model.json`, `results/checkers-model.txt`).

### 4.4 Positive static matrix

| Contract | Fixture(s) | Expected / observed |
|---|---|---|
| Generic `P` is preserved exactly by `reify_interface` | `positive_signatures.preserve_generic[P]` | `assert_type(result, P)` passes all six |
| Concrete nominal interface and vector width preserved | `concrete_dac4`, `literal_widths`, `generic_factory`, `dynamic_width_remains_int` | `DacPorts[Literal[4/1/8]]`, `PortVector[Port, Literal[...]]`, `DacPorts[int]` preserved |
| Nested dataclass, tuple, empty tuple, alias fields preserved | `composite_paths`, `ordered_tuple` | `CompositePorts`, `NestedPorts`, `tuple[Port, Port]`, `tuple[()]` preserved |
| `slots=True, kw_only=True` frozen interface preserved | `slots_interface` | `SlotsPorts` and `Port` fields preserved |
| Scalar `Port` and top-level `PortVector` preserved | `scalar_port`, `port_vector` | `Port`, `PortVector[Port, Literal[4]]`, `PortLeaf` tuple |
| Structural protocol constraint preserves subtype `P` | `structural_compatibility_preserves_subtype[P: HasBits4]` | `assert_type(result, P)` and `accept_bits4(result)` pass |
| Nominal dataclasses satisfy structural protocol | `concrete_dac4`, `nominal_other_satisfies_structural_protocol` | `DacPorts[Literal[4]]` and `OtherPorts` accepted by `HasBits4` consumer |
| Explicit/generic literal width preservation | `inference_edges.explicit_specialization_preserves_literal`, `generic_width_preserved[N]` | literal 4 and `N` preserved in `PortVector` and `DacPorts` |
| Bare literal widening is reported, not unsoundly asserted | `inference_edges.bare_constructor_literal_widens_to_int` | all six infer `PortVector[Port, int]`, width `int`, `DacPorts[int]` |
| Static acceptance of unsupported runtime values | `runtime_only_boundary.*` | all six accept `list[Port]`, `dict[str, Port]`, `ManualBits4`; `P` preserved |

### 4.5 Exploratory typed-literal variable probe (outside pass/fail suite)

The official suite uses explicit specialization or generic `N`. An additional
exploratory probe (not kept in `cases/`, because the tools disagree and no
single marker set can pass all six) tested:

```python
def typed_literal_variable(port: Port) -> None:
    width: Literal[4] = 4
    vector = PortVector(width, (port, port, port, port))
    assert_type(vector, PortVector[Port, Literal[4]])
    assert_type(vector.width, Literal[4])
    dac = DacPorts(vector, port, port)
    assert_type(dac, DacPorts[Literal[4]])
```

Observed results:

| Tool | Result |
|---|---|
| mypy 2.4.1 | accepted all three assertions |
| ty 1.5.0 | accepted all three assertions |
| pyrefly 1.5.3 | accepted all three assertions |
| zuban 0.11.2 | accepted all three assertions |
| Pyright 1.1.414 | 3 × `reportAssertTypeFailure`: received `PortVector[Port, int]`, `int`, `DacPorts[int]` |
| basedpyright 1.40.2 | same 3 `reportAssertTypeFailure` diagnostics |

This sharpens §8.7's warning: even a variable annotated `Literal[4]` does not
retain the literal through the unconstrained constructor parameter in Pyright.
Explicit specialization or a generic `[N: int]` helper is the portable pattern.

## 5. Negative static diagnostics: codes and inspected reasons

All ten expected diagnostics were inspected for reason, not only location.
Codes/rule names are reported as emitted; basedpyright mirrors Pyright on all
ten lines. Rows are ordered by fixture location.

| Location / expression | mypy 2.4.1 | Pyright 1.1.414 | ty 1.5.0 | basedpyright 1.40.2 | pyrefly 1.5.3 | zuban 0.11.2 | Inspected reason |
|---|---|---|---|---|---|---|---|
| `inference_edges.py:47` `accept_dac4(DacPorts(vector, port, port))` | `[arg-type]` (at `DacPorts` constructor) | `reportArgumentType` (at `accept_dac4`) | `invalid-argument-type` | `reportArgumentType` | `[bad-argument-type]` | `[arg-type]` | Bare `width: int` yields `DacPorts[int]`; cannot satisfy `DacPorts[Literal[4]]` (N invariant). mypy attaches the error to the inner constructor, the others to the outer consumer call. |
| `negative_signatures.py:18` `return reify_interface(...)` to `OtherPorts` | `[return-value]` | `reportReturnType` | `invalid-explicit-return` | `reportReturnType` | `[bad-return]` | `[arg-type]` at `reify_interface` | `DacPorts[Literal[4]]` is nominally distinct from `OtherPorts` even though fields match. zuban pushes the expected return type into `P` and reports the argument; same line, same root cause. |
| `negative_signatures.py:25` `accept_dac8(result)` | `[arg-type]` | `reportArgumentType` | `invalid-argument-type` | `reportArgumentType` | `[bad-argument-type]` | `[arg-type]` | `DacPorts[Literal[4]]` is not `DacPorts[Literal[8]]`; Pyright notes invariant `N@DacPorts`. |
| `negative_signatures.py:30` `accept_dac4(result)` | `[arg-type]` | `reportArgumentType` | `invalid-argument-type` | `reportArgumentType` | `[bad-argument-type]` | `[arg-type]` | Dynamic `DacPorts[int]` does not satisfy literal width 4. |
| `negative_signatures.py:34` `accept_dac4(value)` | `[arg-type]` | `reportArgumentType` | `invalid-argument-type` | `reportArgumentType` | `[bad-argument-type]` | `[arg-type]` | `OtherPorts` has the same attributes as `DacPorts[Literal[4]]` but is a different nominal dataclass; structural equality does not substitute for nominal identity. |
| `negative_signatures.py:38` `accept_bits4(value)` | `[arg-type]` + member-conflict notes | `reportArgumentType` (protocol member, `N@PortVector` invariant) | `invalid-argument-type` with protocol member chain | `reportArgumentType` | `[bad-argument-type]` | `[arg-type]` + notes | `DacPorts[int].bits` is `PortVector[Port, int]`, not `PortVector[Port, Literal[4]]`; structural protocol check rejects it. |
| `negative_signatures.py:42` `PortVector[Port, Literal[1]](1, ("not-a-port",))` | `[arg-type]` | `reportArgumentType` | `invalid-argument-type` | `reportArgumentType` | `[bad-argument-type]` | `[arg-type]` | Element `"not-a-port"` is not a `Port`; constructor parameter is `tuple[Port, ...]`. |
| `negative_signatures.py:46` `value.bits.width = 8` | `[misc]` (read-only) **and** `[assignment]` | `reportAttributeAccessIssue` (Literal[8] vs Literal[4]) | `invalid-assignment` (read-only) | `reportAttributeAccessIssue` | `[read-only]` | `[assignment]` **and** `[misc]` | Frozen `PortVector` field is read-only; value `8` also conflicts with `Literal[4]`. mypy and zuban emit two diagnostics on this line; the runner deduplicates locations. |
| `negative_signatures.py:50` `value.out = port` | `[misc]` | `reportAttributeAccessIssue` | `invalid-assignment` | `reportAttributeAccessIssue` | `[read-only]` | `[misc]` | Frozen `DacPorts` field is read-only. |
| `negative_signatures.py:56` `return reify_interface(...)` length 3 to length 2 | `[return-value]` | `reportReturnType` (tuple size 2 vs 3) | `invalid-explicit-return` (length 3 not 2) | `reportReturnType` | `[bad-return]` | `[arg-type]` at `reify_interface` | Exact tuple type/arity is preserved; `reify_interface` does not widen or reshape. zuban reports contextual `P` argument incompatibility at the call. |

No expected location is an incidental import error, unknown-type cascade, or
duplicate across files. No diagnostics appear on passing files or on the
prototype model run.

## 6. Runtime evidence

Command:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T08-interface-reification \
  uv run python docs/experiments/T08-interface-reification/runtime_probe.py
```

Observed exit code `0`; raw output saved at `results/runtime.txt`:

```text
T08 runtime PASS: 502 assertions
Composite unique paths: (('$.inner.left',), ('$.inner.right',), ('$.ordered[0]',), ('$.ordered[1]',), ('$.first', '$.repeated'), ('$.bits[0]',), ('$.bits[1]',), ('$.bits[2]',), ('$.bits[3]',))
Widths checked in declaration order: 1, 4, 8
Empty tuple and empty frozen interface accepted; empty vector rejected
Nested buses rejected as deferred; arbitrary iterables never consumed
Fresh occurrence scopes preserve aliases but share no endpoint/net identity
Copy-with-object.__setattr__ documented as unsafe alternative to rebuild
```

The probe uses assertions with independently stated expected paths, counts,
widths, names and exceptions (not snapshots generated from the implementation).
Coverage:

1. **Deterministic traversal and reification** (`probe_nested_order_and_reification`):
   9 unique leaves and 10 path encounters for `Composite`; exact path groups;
   vector width/cardinality/order `D0..D3`; repeated `first`/`repeated` handle
   identity; distinct entries sharing net `A`; fresh tokens in supplied scopes;
   pairwise net-equivalence matrix; cross-occurrence disjointness; unique net
   count 6 and names `{A, B, D0..D3}`; declaration unmutated; independent
   equivalent declarations disjoint. Canonical reified address is the first
   encounter path (`$.first`), while the declaration export address was
   `$.repeated`.
2. **Deep nesting and empty interface** (`probe_deep_nesting_and_empty_interface`):
   `Outer(Composite, tail)` gives 10 unique leaves with prefixed paths; concrete
   types preserved at three levels; empty frozen `EmptyPorts` enumerates to `()`
   and reifies to a fresh equal instance.
3. **Scope reuse guard** (`probe_scope_reuse_guard`): second reification with the
   same `Scope` raises `Scope has already been used for an occurrence`; a fresh
   `Scope` with the same label produces disjoint endpoints and nets.
4. **Aliases and semantic identity** (`probe_aliases_and_semantic_identity`):
   distinct exports to one shared net remain distinct endpoints and shared net;
   repeated object aliases share one reified handle; copied handle with equal
   `EndpointId` deduplicates by semantics while `Port` object equality stays
   identity-based; conflicting net/role copies rejected at the copy's path;
   same scoped net name is the same net; same names in another scope are not.
5. **No implicit connectivity** (`probe_no_implicit_connectivity`): field names
   do not connect distinct local nets; distinct field names bound to the same
   scoped net remain connected; equal field paths/net names in separate scopes
   do not connect; reification adds no connectivity.
6. **Repeated references** (`probe_repeated_nested_dataclass`): repeated
   dataclass and repeated tuple are diamonds, not cycles; container instances
   are rebuilt separately per field while leaf `Port` handles remain shared.
7. **Vectors, tuples and scalar Port** (`probe_vectors_and_tuples`): widths
   1/4/8 preserve width, cardinality, order and scope; invalid widths
   `0, -1, True, 1.0, "4", None` rejected; non-tuple vector ports rejected;
   cardinality mismatches rejected; empty/single/alias tuples and scalar `Port`
   paths (`$`, `$[0]`, `$[i]`) behave as specified; empty tuple accepted.
8. **Rejections, cycles and constructor contract**
   (`probe_rejections_and_constructor_contract`):
   - every invalid value in the supported-container table raises `InterfaceError`
     from both enumerate and reify, with the reported path and kind;
   - tracked generators/custom iterables are never consumed;
   - direct, mutual and mutable-container cycles fail finitely with deterministic
     paths (`$.child`, `$.child.child`);
   - invalid `Port` role and mutated `PortVector` width/ports are rejected;
   - accepted constructor shapes: `slots=True, kw_only=True`, inherited field
     order, custom keyword `__init__`, empty dataclass;
   - rejected constructor shapes: non-init field, required `InitVar`, missing
     constructor metadata, nested missing metadata (path `$.extra`);
   - **rebuild vs copy strategy:** reification rebuilds via constructor calls.
     A copy-with-`object.__setattr__` alternative preserved a non-init `_cache`
     field and could replace a `Port`, but bypassed `GuardedPorts.__post_init__`
     (it produced an empty tag that the constructor rejects), bypassed frozen
     semantics, and was not chosen.

Independent expected values appear directly in the probe: e.g. expected path
groups, `["D0", "D1", "D2", "D3"]`, net-name set `{"A", "B", "D0", "D1", "D2",
"D3"}`, widths `(1, 4, 8)`, tuple arities, cyclic paths and exact error
messages.

## 7. Static vs runtime boundary and identity conclusions

- **Static compatibility ≠ runtime reifiability.** `runtime_only_boundary.py`
  shows all six tools accept `reify_interface(list[Port])`, `dict[str, Port]`
  and a `ManualBits4` Protocol object while preserving `P`; the runtime rejects
  them (`Unsupported iterable...`, `Mappings...`, `Unsupported non-Port leaf
  ManualBits4`). `enumerate_interface` likewise accepts `object` statically and
  validates at runtime. This is intentional: the spec's supported-container set
  is a traversal rule, and §16.3 defers dynamic schemas.
- **Static interface compatibility ≠ nominal identity.** `OtherPorts` satisfies
  `HasBits4` and matches `DacPorts[Literal[4]]` field-for-field, yet cannot be
  passed where `DacPorts[Literal[4]]` is expected. Nominal aliases remain
  distinct; structural Protocol consumers accept only declared properties.
- **Literal width preservation is tool-sensitive.** Bare `PortVector(4, ...)`
  widens to `int` in all six tools; explicit specialization and generic `N`
  preserve it in all six; a typed `Literal[4]` variable preserves it in
  mypy/ty/pyrefly/zuban but widens in Pyright/basedpyright. Recommended fixture
  and factory pattern: explicit specialization or generic `N`, with runtime
  cardinality checks.
- **Identity is explicit and scoped.** `EndpointId` (scope token + canonical
  address) and `NetId` (scope token + local name) define semantics. `Port` uses
  object identity for `==`/hash (`eq=False`), so dataclass equality cannot
  silently merge handles. Aliases deduplicate by `EndpointId`, preserving all
  paths and rejecting conflicting copies. Same-scope/same-name net equality is
  an explicit namespace rule; different scopes never connect.
- **Occurrence isolation.** Fresh `Scope` per reification preserves pairwise
  net structure but shares no endpoint/net identity with the declaration or with
  other occurrences/declarations. The one-shot claim guard prevents accidental
  reuse of an occurrence scope.
- **Traversal is deterministic and total over supported shapes.** Field order
  and index order define paths; every unsupported shape raises a located
  `InterfaceError` rather than silently omitting ports. Nested buses are
  explicitly deferred, not silently flattened.

## 8. Recommended public signatures and constructor strategy

For the eventual production DSL (subject to owner review; T08 is a proof):

1. **Public surface.**
   ```python
   def enumerate_interface(value: object) -> tuple[InterfaceLeaf, ...]: ...
   def reify_interface[P](value: P, *, occurrence: OccurrenceScope) -> P: ...
   ```
   Keep `assert_type`-visible `P` preservation. Do not replace `P` with `Any`
   or a non-generic base. If a statically narrower overload is later desired,
   derive it from an explicit protocol/contract; keep runtime validation.
2. **Occurrence allocation.** Make an occurrence scope one-shot and
   library-allocated during instantiation (`BlockBuilder.instantiate`) rather
   than caller-constructible for arbitrary reuse. The prototype's public
   `Scope.claim_occurrence()` guard is the minimal stand-in; production should
   bind scope tokens to trusted occurrence construction (as T01's trusted
   construction token suggests).
3. **Interface constructor contract.** Require interfaces to be:
   - frozen dataclasses or supported immutable containers;
   - composed only of `Port`, `PortVector[Port, N]`, plain `tuple[Port, ...]`
     and nested frozen interfaces (no scalar metadata fields);
   - `init=True` for every field, keyword-constructible with exactly one
     keyword per field, returning the same concrete class;
   - free of required `InitVar`/extra constructor inputs and `init=False`
     derived state.
   Validate this contract when `build(ports=...)` is finalized (fail early with
   the field/path context), then use the same metadata/rebuild strategy during
   instantiation. If consumers need extra constructor policy, add an explicit
   trusted rebuild hook rather than adopting `copy` + `object.__setattr__`,
   which bypasses validation and frozen semantics.
4. **Address and net semantics.** Keep canonical reified address = first
   deterministic encounter path; retain all alias paths in `enumerate_interface`
   output. Preserve net equivalence by mapping each unique input `NetId` to one
   occurrence net with the same local name; document that same-scope same-name
   is the declared-net namespace rule.
5. **Vector width and variance.** Keep the runtime width/tuple/cardinality
   checks as mandatory (type checkers cannot prove tuple length from `N`).
   Preserve literal `N` via explicit specialization or generic factories.
   PortVector `N` was observed invariant in Pyright structural checks in this
   experiment; covariance/read-only variance claims should be settled with the
   T02/T06 evidence before becoming normative.
6. **Unchecked boundary.** The single internal `cast` at `reify_interface` is
   acceptable only as an isolated, documented proof boundary. Production
   alternatives (generated per-interface reifiers or a trusted classmethod hook)
   should be evaluated only if the cast is unacceptable; do not add casts or
   `Any` to fixtures or public signatures.

## 9. Limitations, compromises and deferred scope

- **Deferred/rejected by design:** arbitrary container-of-container buses
  (tuple/vector of dataclasses, tuple of tuples, vector of vectors), mapping or
  dynamic schemas, tuple subclasses/namedtuples, non-Port interface metadata
  fields, mutable dataclasses/containers, cyclic containment, and constructors
  requiring state not in fields (`InitVar`, non-init fields).
- **Plain tuple only.** Namedtuples and tuple subclasses are rejected rather than
  flattened; supporting them would need an explicit constructor contract.
- **Empty interfaces.** An empty frozen dataclass is accepted as a degenerate
  zero-leaf interface; an empty `PortVector` is rejected by its positive-width
  invariant.
- **Container identity.** Rebuilding produces new containers per occurrence
  field (diamond fields do not share container identity); only semantic `Port`
  identity is preserved. Code must not rely on container object identity across
  reification.
- **One internal unchecked cast**, isolated at `reify_interface`; internal
  reflection for `__dataclass_params__` uses `getattr` (no public `Any`).
- **Runtime-only validation.** Unsupported containers/protocol objects are
  statically accepted and only rejected at runtime; static IDE feedback cannot
  flag them without a narrower public protocol or overload set.
- **Scope claim consumes on failure.** Reification claims the scope before
  traversal; a failed reification still consumes that scope. Callers must create
  a fresh scope per attempt. Declaration scopes are not claimed.
- **Public handle constructors.** `Port`, `EndpointId`, `NetId` and `Scope`
  methods are public in this disposable model, so a caller can forge handles or
  conflicting copies; the traversal rejects conflicts it observes, but
  production should make handle construction trusted/private.
- **Recursion depth.** Cycles are detected, but very deep non-cyclic nesting is
  bounded by Python's recursion limit; no iterative traversal or depth limit was
  added.
- **Display paths.** `InterfacePath.render()` is diagnostic and does not escape
  dots/brackets in field names; paths are identity values, not a display
  grammar.
- **Pyright/harness layout.** Empty `py.typed` markers are required for strict
  `reportMissingTypeStubs` when local modules are resolved through
  `PYTHONPATH` search paths; the prototype body is additionally checked as an
  explicit source file. This is a harness/packaging compromise, not a
  production package claim.
- **Dynamic dataclasses.** A runtime-generated frozen dataclass with the same
  contract would pass the traversal checks, but no dynamic-schema API, registry
  or validation of generated names is provided.
- **Not covered here:** full block/builder net validation, no-connect state,
  cross-scope endpoint rejection at the builder, graph/connectivity expansion,
  dependent width arithmetic, covariance proof, and T07's runtime graph. T07
  files were not edited; T08 supplies the traversal/endpoint vocabulary it can
  consume conceptually.

## 10. Reproduction files

- `interface_model.py` — prototype declarations, traversal and reification.
- `cases/` — static fixtures; `cases/py.typed` marker; no suppressions.
- `runtime_probe.py` — executable runtime probes (502 assertions).
- `results/checkers.json`, `results/checkers.txt` — primary six-tool run.
- `results/checkers-model.json`, `results/checkers-model.txt` — explicit
  prototype-body six-tool run.
- `results/runtime.txt` — runtime probe stdout.
- `py.typed` — empty typing marker at task root for Pyright strict import
  classification.
