# T03 — Literal integer ports, width inference, and cardinality

Disposable typing and runtime proof for `docs/circuit-dsl-spec-v0.1.md`; not a
production implementation. All work is confined to
`docs/experiments/T03-literal-widths/`. No repository dependency, `circuit/`,
`dimensional/`, shared harness or other task directory was modified.

## Result summary

- **Required static gates: passed.** mypy 2.4.1 **PASS** and Pyright 1.1.414
  **PASS** on all 20 fixture files. Both required tools matched every
  `# expect-error` marker line and produced no unexpected errors.
- **Informational checkers: all passed the same fixtures.** ty 1.5.0,
  basedpyright 1.40.2, Pyrefly 1.5.3 and Zuban 0.11.2 also matched every
  expected marker line exactly. Diagnostic *reasons* were inspected manually;
  they confirm the intended rejection in every negative case.
- **Runtime probe: 159 assertions passed on Python 3.14.10.** Width type,
  positivity, tuple/count/order/immutability, bool/non-int rejection, 1/4/8
  ladder occurrence formulas, deterministic names and generic-alias behavior
  were all exercised.
- The positive fixtures use `assert_type` for every inference contract. No
  `cast`, `Any`, `# type: ignore`, `# pyright: ignore` or suppression is used
  anywhere in task code or fixtures.

## 1. Scope and requirement citations

| Source | Requirement exercised in T03 |
|---|---|
| §3.1 (public authoring surface) | `PortVector`/`DACPorts` are immutable value interfaces; returned `Block[P]` is a finalized immutable definition. Exact Python declaration details remain subject to this proof of concept. |
| §5.3 (fixed and variable-length interfaces) | Reference `PortVector[P, N: int]` (`width: N`, `ports: tuple[P, ...]`) and `DACPorts[N: int]`; literal widths denote known cardinality and `int` denotes unknown width; constructor **MUST** validate width/count at runtime; the type system does not prove tuple length; order is significant; generic coupling functions must validate matching widths because inference may widen `N`. |
| §8.6 (variance and type preservation) | Intended covariance for read-only `PortVector[P, N]`, `Block[P]` and interface types; do not fake variance with unchecked mutation. |
| §8.7 (cardinality and generalization) | `requires_8bits(Connectable[DACPorts[Literal[8]]])`, `accepts_any_dac[N: int]`, `requires_8bits` rejects 4-bit, `int` and unknown width; factory `r2r_ladder[N: int](n_bits: N, ...) -> Block[DACPorts[N]]`; no type-level arithmetic/shape equality; finite overloads or an explicit typed width helper are allowed only after investigating cost. |
| §11 (parameterization) | Widths are preserved as literal type parameters when statically known, validated at construction, and dynamic widths remain valid (`DACPorts[int]`). The intended literal example is `n8: Literal[8] = 8; dac = r2r_ladder(n8, 10*kOhm)` → `Block[DACPorts[Literal[8]]]`. |
| §13 (separation from downstream interpretations) | The interface is read-only and inspectable; no downstream interpretation or graph implementation is part of T03. |
| §14.9 (R-2R ladder) | Factory shape, MSB-first ordered bit vector, `out`/`gnd`, n=1/4/8 behavior, 2n occurrences (n-1 horizontal R, n vertical 2R, 1 termination), deterministic names, reject zero/negative widths and mismatched cardinalities, dynamic widths carry `DACPorts[int]`. T03 omits the graph/nets as permitted by SCOPE; occurrence names/counts are checked in a lightweight `Block`. |
| §15.1 (positive static fixtures) | Exact `BlockInstance[DACPorts[Literal[8]]]`, `dac.ports.bits.width` is `Literal[8]`, `requires_8bits(dac)` and `assert_type(accepts_any_dac(dac), Literal[8])`. |
| §15.2 (negative static fixtures) | `requires_8bits` rejects 4-bit and unknown-width DACs; no claim of static rejection for tuple length, unknown literal cardinality in tuples or dependent arithmetic. |
| §15.3 (runtime conformance fixtures) | Width 8 with 7 ports rejected; width zero/negative/bool rejected; valid immutable ordered ports preserve cardinality/order; n=1/4/8 ladder formulas; literal 0/1 and bool boundary cases. |
| §15.4 (typing prototype gate) | Python 3.14 importability, covariance of `PortVector`, literal width preservation, exact checker versions/commands/outcomes; bare literal widening and finite overload/helper investigation. |
| §16.1(9), §16.2, §16.3 | Locked semantics: port vectors preserve statically known width and validate cardinality at runtime. Open API: literal-typed `N` plus runtime check, no unsound literal arithmetic. Deferred: dependent arithmetic, static range/length proofs and nested buses. |

SCOPE.md additionally required: unknown `int`, literal and `Final` arguments,
generic `N` arguments, inferred list/tuple results, comparison of constructor
inference / contextual annotation / generic helper / proposed helper,
independent valid/invalid literal-tuple combinations, covariance in P and N,
static tuple-length limits, runtime `type(width) is int` and bool rejection,
runtime aliases/`__orig_class__` recording, and 1/4/8 occurrence counts.

## 2. Prototype declarations

Files:

- [`t03_widths.py`](t03_widths.py) — the disposable prototype.
- [`py.typed`](py.typed) — empty task-local marker; see "Harness note" below.
- [`cases/`](cases/) — 7 positive/observation fixtures and 13 negative fixtures.
- [`runtime_probe.py`](runtime_probe.py) — Python 3.14.10 assertion probe.
- `results/` — original generated output (ignored by git); final output is archived in [`evidence/`](evidence/).

Public prototype declarations (abridged; validation details below):

```python
P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)

@dataclass(frozen=True)
class PortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]

    def __post_init__(self) -> None:
        width = _require_positive_width(self.width)
        _require_exact_tuple(self.ports)
        if len(self.ports) != width:
            raise ValueError("Port-vector cardinality mismatch")

@dataclass(frozen=True)
class DACPorts(Generic[N_co]):
    bits: PortVector[Port, N_co]
    out: Port
    gnd: Port

class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

@dataclass(frozen=True)
class Block(Generic[P_co]):
    ports: P_co
    occurrence_names: tuple[str, ...] = ()

def accepts_any_dac[N: int](dac: Connectable[DACPorts[N]]) -> N:
    return dac.ports.bits.width

def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None: ...
def requires_4bits(dac: Connectable[DACPorts[Literal[4]]]) -> None: ...

def make_port_vector[P, N: int](width: N, ports: tuple[P, ...]) -> PortVector[P, N]: ...

@overload
def make_checked_port_vector[P](width: Literal[1], ports: tuple[P]) -> PortVector[P, Literal[1]]: ...
@overload
def make_checked_port_vector[P](width: Literal[4], ports: tuple[P, P, P, P]) -> PortVector[P, Literal[4]]: ...
@overload
def make_checked_port_vector[P](width: Literal[8], ports: tuple[P, P, P, P, P, P, P, P]) -> PortVector[P, Literal[8]]: ...
@overload
def make_checked_port_vector[P, N: int](width: N, ports: tuple[P, ...]) -> PortVector[P, N]: ...

@overload
def r2r_ladder(n_bits: Literal[1], resistance: Resistance) -> Block[DACPorts[Literal[1]]]: ...
@overload
def r2r_ladder(n_bits: Literal[4], resistance: Resistance) -> Block[DACPorts[Literal[4]]]: ...
@overload
def r2r_ladder(n_bits: Literal[8], resistance: Resistance) -> Block[DACPorts[Literal[8]]]: ...
@overload
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]: ...
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]: ...
```

Runtime validation in `PortVector.__post_init__` is deliberately stricter
than the §5.3 reference snippet:

```python
def _require_positive_width(
    value: object, *, message: str = "Width must be a positive integer"
) -> int:
    if type(value) is not int:
        raise ValueError(message)
    if value < 1:
        raise ValueError(message)
    return value

def _require_exact_tuple(value: object) -> None:
    if type(value) is not tuple:
        raise TypeError("PortVector.ports must be an immutable tuple")
```

- `width`/`ports` are frozen dataclass fields; `ports` must be an exact
  built-in `tuple` (list and tuple subclasses are rejected).
- Invalid width type, bool, zero or negative width raises `ValueError`;
  cardinality mismatch raises `ValueError`; non-tuple `ports` raises `TypeError`.
- `r2r_ladder` validates `n_bits` with the spec message
  `"At least one bit is required"`, then builds deterministic strings and
  ports without constructing a graph or nets. `Block.occurrence_names` is a
  T03-only stand-in for occurrence-count checks, not a proposed production field.
- `resistance: Resistance` is part of the §14.9-shaped signature; T03 does not
  model component values or netlists.
- `make_checked_port_vector` is an optional candidate helper retained to
  investigate finite-overload behavior; the report does not recommend making
  it normative (see §7).

### Harness note (`py.typed`)

The final shared runner resolves task-local modules through `PYTHONPATH`
(and `MYPYPATH` for mypy). Under the final `pyrightconfig.json` (which no
longer suppresses `reportMissingTypeStubs`), Pyright treats a `PYTHONPATH`-found
module as an external library and emitted `reportMissingTypeStubs` for
`t03_widths`. Adding the empty marker `T03-literal-widths/py.typed` removed that
diagnostic while retaining full type information from `t03_widths.py`; all six
tools then passed. No shared configuration or harness file was edited. A `.pyi`
stub would be an alternative if the owner prefers not to mark the task
directory as typed.

## 3. Static experiments

### 3.1 Positive and observation fixtures

All files below produce zero diagnostics in all six tools.

| File | Demonstrates |
|---|---|
| [`01_portvector_constructor_inference.py`](cases/01_portvector_constructor_inference.py) | Inferred `list[Port]`/`tuple[Port, ...]`; contextual annotation `PortVector[Port, Literal[8]]`; explicit `PortVector[Port, Literal[8]]` alias construction; generic identity return preserves `N`; unknown width stays `PortVector[Port, int]`; plain generic helper with unknown width returns `int`. |
| [`02_dacports_block_inference.py`](cases/02_dacports_block_inference.py) | Bare `DACPorts`/`Block` inference from a typed 8-bit `PortVector`; exact `DACPorts[Literal[8]]`, `.bits.width` is `Literal[8]`; generic `N` pass-through (`rebind_dac`, `width_of`); `requires_8bits`/`requires_4bits` accept correct blocks; `accepts_any_dac` returns `Literal[8]`/`Literal[4]`; unknown block returns `int`. |
| [`03_factory_r2r_ladder.py`](cases/03_factory_r2r_ladder.py) | Overloaded `r2r_ladder` returns exact `Block[DACPorts[Literal[1]]]`, `[Literal[4]]`, `[Literal[8]]` for typed `Literal` variables, bare literals `1`/`4`/`8`, module `Final`, `Final[Literal[8]]` and local `Final`; `.ports.bits.width`, `.ports.bits.ports`, `.occurrence_names` types; dynamic `int` returns `Block[DACPorts[int]]`; generic `rebind` preserves exact/dynamic width. |
| [`04_helper_overloads.py`](cases/04_helper_overloads.py) | Finite overload helper preserves `Literal[1]/[4]/[8]` when given exact fixed-length literal tuples; dynamic width takes the generic fallback and returns `int`; plain helper with dynamic width returns `int`. |
| [`05_static_tuple_length_not_proven.py`](cases/05_static_tuple_length_not_proven.py) | Observation: width `Literal[8]` with 7-port and 2-port tuples is accepted by all six checkers; overloaded and plain helpers also accept mismatched counts. These are rejected at runtime. |
| [`06_static_bound_admits_runtime_invalid.py`](cases/06_static_bound_admits_runtime_invalid.py) | Observation: `N: int` admits `bool`, `Literal[True]`, `Literal[0]` and `Literal[-1]`; `accepts_any_dac` preserves those types. Such widths are rejected by runtime construction. |
| [`07_covariance.py`](cases/07_covariance.py) | P covariance (`SpecialPort` → `Port`), N covariance (`Literal[8]` → `int`), combined covariance, `DACPorts[Literal[8]]` → `DACPorts[int]`, `Block[DACPorts[Literal[8]]]` → `Block[DACPorts[int]]`/`Connectable[DACPorts[Literal[8]]]` → `Connectable[DACPorts[int]]`; generic `accepts_any_dac` still returns `Literal[8]` for an exact input. |

### 3.2 Negative fixtures and diagnostic reasons

There are 14 independent `# expect-error` markers across 13 files. Every tool
matched the marker line set exactly. The important part is that diagnostic
*reasons* match the intended rejection, not merely the location.

| File | Offending expression | mypy 2.4.1 | Pyright 1.1.414 | Informational equivalents |
|---|---|---|---|---|
| [`n01_literal8_to_literal4_consumer.py`](cases/n01_literal8_to_literal4_consumer.py) | `requires_4bits(block8)` | `arg-type`: `Block[DACPorts[Literal[8]]]` vs `Connectable[DACPorts[Literal[4]]]` | `reportArgumentType`: `N_co@DACPorts` is covariant, but `Literal[8]` is not a subtype of `Literal[4]` | ty `invalid-argument-type`; basedpyright same as Pyright; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n02_literal4_to_literal8_consumer.py`](cases/n02_literal4_to_literal8_consumer.py) | `requires_8bits(block4)` | `arg-type`: `Block[DACPorts[Literal[4]]]` vs `Literal[8]` consumer | `reportArgumentType`: covariant `N_co`, `Literal[4]` not subtype of `Literal[8]` | ty `invalid-argument-type`; basedpyright same; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n03_unknown_int_to_literal8_consumer.py`](cases/n03_unknown_int_to_literal8_consumer.py) | `requires_8bits(dac_unknown)` | `arg-type`: `Connectable[DACPorts[int]]` vs `Connectable[DACPorts[Literal[8]]]` | `reportArgumentType`: `Connectable` P covariance cannot make `DACPorts[int]` a subtype of `DACPorts[Literal[8]]`; `int` not subtype of `Literal[8]` | ty `invalid-argument-type`; basedpyright same; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n04_unknown_int_to_literal4_consumer.py`](cases/n04_unknown_int_to_literal4_consumer.py) | `requires_4bits(dac_unknown)` | `arg-type`: `Connectable[DACPorts[int]]` vs `Literal[4]` consumer | `reportArgumentType`: `int` not subtype of `Literal[4]` | ty `invalid-argument-type`; basedpyright same; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n05_bool_to_literal8_consumer.py`](cases/n05_bool_to_literal8_consumer.py) | `requires_8bits(block_bool)` | `arg-type`: `Block[DACPorts[bool]]` vs `Connectable[DACPorts[Literal[8]]]` | `reportArgumentType`: covariant `N_co`, `bool` not subtype of `Literal[8]` | ty `invalid-argument-type`; basedpyright same; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n06_literal_true_to_literal8_consumer.py`](cases/n06_literal_true_to_literal8_consumer.py) | `requires_8bits(block_true)` | `arg-type`: `Block[DACPorts[Literal[True]]]` vs `Literal[8]` consumer | `reportArgumentType`: `Literal[True]` not subtype of `Literal[8]` | ty `invalid-argument-type`; basedpyright same; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n07_literal_zero_to_literal8_consumer.py`](cases/n07_literal_zero_to_literal8_consumer.py) | `requires_8bits(block_zero)` | `arg-type`: `Block[DACPorts[Literal[0]]]` vs `Literal[8]` consumer | `reportArgumentType`: `Literal[0]` not subtype of `Literal[8]` | ty `invalid-argument-type`; basedpyright same; pyrefly `bad-argument-type`; zuban `arg-type` |
| [`n08_portvector_literal8_to_literal4.py`](cases/n08_portvector_literal8_to_literal4.py) | `target: PortVector[Port, Literal[4]] = value8` | `assignment`: `PortVector[Port, Literal[8]]` not assignable to `PortVector[Port, Literal[4]]` | `reportAssignmentType`: covariant `N_co`, `Literal[8]` not subtype of `Literal[4]` | ty `invalid-assignment`; basedpyright same; pyrefly `bad-assignment`; zuban `assignment` |
| [`n09_portvector_unknown_to_literal8.py`](cases/n09_portvector_unknown_to_literal8.py) | `target: PortVector[Port, Literal[8]] = value_unknown` | `assignment`: `PortVector[Port, int]` not assignable to `Literal[8]` vector | `reportAssignmentType`: covariant `N_co`, `int` not subtype of `Literal[8]` | ty `invalid-assignment`; basedpyright same; pyrefly `bad-assignment`; zuban `assignment` |
| [`n10_list_ports_constructor.py`](cases/n10_list_ports_constructor.py) | `PortVector(width=width8, ports=[p] * 8)` | `arg-type`: `list[Port]` not `tuple[Port, ...]` | `reportArgumentType`: `list[Port]` not `tuple[P_co@PortVector, ...]`; also reports `reportReturnType`/`reportUnknownVariableType` on the same line because the failed constructor inference leaves the return partially unknown | ty `invalid-argument-type`; basedpyright same as Pyright; pyrefly `bad-argument-type`; zuban `arg-type` (`expected tuple[Never, ...]`) |
| [`n11_tuple_element_type_mismatch.py`](cases/n11_tuple_element_type_mismatch.py) | `PortVector(width=width8, ports=("not-a-port",) * 8)` | `arg-type`: `tuple[str, ...]` not `tuple[Port, ...]` | `reportReturnType`: `PortVector[str, int]` not assignable to `PortVector[Port, Literal[8]]` (`str` not `Port`, `int` not `Literal[8]`) | ty `invalid-explicit-return`; basedpyright same; pyrefly `bad-return`; zuban `return-value` |
| [`n12_frozen_width_mutation.py`](cases/n12_frozen_width_mutation.py) | `value.width = 4` | two diagnostics on the line: `misc` ("Property 'width' ... is read-only") and `assignment` (`Literal[4]` vs `Literal[8]`) | `reportAttributeAccessIssue`: cannot assign to attribute `width` for `PortVector[Port, Literal[8]]` | ty `invalid-assignment` ("Property ... is read-only"); pyrefly `read-only`; zuban `assignment` + `misc` read-only |
| [`n13_non_int_width_type_argument.py`](cases/n13_non_int_width_type_argument.py) | `PortVector[Port, str]` and `DACPorts[str]` (two markers) | `type-var`: type argument `str` must be subtype of `int` | `reportInvalidTypeArguments`: `str` not assignable to upper bound `int` for `N_co@PortVector`/`N_co@DACPorts` | ty `invalid-type-arguments`; basedpyright same; pyrefly `bad-specialization`; zuban `type-var` |

Observations about the diagnostics themselves:

- Pyright explains covariance precisely: for `n01` it reports the protocol
  `Connectable` incompatibility, then `DACPorts` `N_co` covariance and the
  `Literal[8]`/`Literal[4]` mismatch. This confirms the negative fixtures reject
  for width reasons, not merely because of structural `Block`/`Connectable`
  mismatches.
- mypy and Zuban emit two diagnostics on `n12` (read-only property and type
  mismatch); Pyright emits one. Pyright emits secondary inference diagnostics on
  the same line for `n10`/`n11` because the constructor call fails inference.
  These are all on the marked offending line and have the expected primary
  cause; no extra diagnostic appears on another line.
- ty, Pyrefly and basedpyright use equivalent codes/reasons. Ty's
  `invalid-explicit-return` for `n11` and Pyrefly's `bad-return` are the
  `PortVector[str, int]` element/width mismatch, not an unrelated return error.
- `n13` confirms the `N: int` bound rejects non-integer width arguments in all
  six tools; this is the bound-side counterpart to the `bool`/zero admission
  observation.

### 3.3 Checker command, versions and six-tool outcome

Executed from the repository root:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  PYTHONPATH=docs/experiments/T03-literal-widths \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T03-literal-widths/cases/*.py \
  --json docs/experiments/T03-literal-widths/results/checkers.json
```

Versions reported by the installed tools (`docs/experiments/.tools/bin/<tool>
--version`):

| Tool | Version | Role | Outcome | Exit code |
|---|---|---|---|---|
| mypy | 2.4.1 (compiled: yes) | **required** | **PASS** — all 14 expected lines matched, no unexpected diagnostics | 1 (expected errors present) |
| Pyright | 1.1.414 | **required** | **PASS** — all 14 expected lines matched, no unexpected diagnostics | 1 (expected errors present) |
| ty | 1.5.0 | informational | **PASS** — all 14 expected lines matched | 1 (expected errors present) |
| basedpyright | 1.40.2 (based on Pyright 1.1.414) | informational | **PASS** — all 14 expected lines matched | 1 (expected errors present) |
| Pyrefly | 1.5.3 | informational | **PASS** — all 14 expected lines matched | 1 (expected errors present) |
| Zuban | 0.11.2 | informational | **PASS** — all 14 expected lines matched | 1 (expected errors present) |

The runner itself exited 0 (required gates satisfied) while each checker exits
1 because the negative files intentionally contain expected errors. "PASS"
means the tool's diagnostic line set exactly equals the `# expect-error` line
set; we separately inspected the reasons above. Raw output is in
[`evidence/checkers.json`](evidence/checkers.json) and
[`evidence/checkers.txt`](evidence/checkers.txt). Python runtime under `uv run`
was **Python 3.14.10**.

## 4. Observed checker behavior and strategies

These observations come from exploratory probes under
[`probes/`](probes/), with diagnostic snapshots in [`evidence/`](evidence/). They are evidence for the recommendations in §7, not
additional normative fixtures.

### 4.1 Literal preservation in a bare §14.9 factory vs literal overloads

[`probes/explore_bare_factory.py`](probes/explore_bare_factory.py) implements
exactly the single generic signature `def bare_r2r_ladder[N: int](n_bits: N,
resistance: Resistance) -> Block[DACPorts[N]]` without overloads. All six tools
type-check the implementation itself; the call-site `assert_type` results are:

| Call-site argument | mypy 2.4.1 | Pyright 1.1.414 | ty 1.5.0 | basedpyright 1.40.2 | Pyrefly 1.5.3 | Zuban 0.11.2 |
|---|---|---|---|---|---|---|
| typed `width4`/`width8: Literal[...]` | `Literal` | **`int`** | `Literal` | **`int`** | `Literal` | `Literal` |
| bare literal `8` | **`int`** | **`int`** | `Literal` | **`int`** | **`int`** | **`int`** |
| module `FINAL_WIDTH: Final = 8` | **`int`** | **`int`** | `Literal` | **`int`** | **`int`** | **`int`** |
| module `FINAL_LITERAL_WIDTH: Final[Literal[8]]` | `Literal` | **`int`** | `Literal` | **`int`** | `Literal` | `Literal` |
| local `local_final8: Final = 8` | **`int`** | **`int`** | `Literal` | **`int`** | **`int`** | **`int`** |
| dynamic `dynamic: int` | `int` | `int` | `int` | `int` | `int` | `int` |

(`Literal` means the expected `Block[DACPorts[Literal[8]]]`/`[Literal[4]]`
assertion passed; `int` means the tool reported `Block[DACPorts[int]]`.)

Findings:

- **Pyright 1.1.414 widens every literal form** in generic-function inference,
  including a variable explicitly annotated `Literal[8]` or
  `Final[Literal[8]]`. The bare §14.9 signature therefore does **not** satisfy
  the intended §11/§15.1 literal return in the required Pyright gate.
- **mypy 2.4.1** preserves a typed `Literal` variable and `Final[Literal[8]]`
  but widens bare literals and `Final = 8` (module or local) to `int`.
- ty 1.5.0 preserved all forms in this bare-factory probe; Pyrefly and Zuban
  matched mypy's pattern. This is checker-specific, not guaranteed by Python.
- `r2r_ladder` in the prototype adds literals for widths 1, 4 and 8 plus the
  generic fallback. With those overloads, **all six tools pass** exact
  `assert_type` assertions for typed `Literal`, bare `1/4/8`, module/local
  `Final`, and `Final[Literal[8]]` (`03_factory_r2r_ladder.py`), while dynamic
  `int` still selects the fallback and returns `Block[DACPorts[int]]`.
- Overload coverage is finite. For a width outside the enumerated overloads
  (`Literal[16]` in `explore_final_behavior.py`), mypy, ty, Pyrefly and Zuban
  preserved `Literal[16]` while Pyright and basedpyright widened to `int`.
  Arbitrary literal-width preservation in Pyright should therefore not be
  assumed unless a width is explicitly overloaded.

### 4.2 Constructor and helper inference

[`probes/explore_final_behavior.py`](probes/explore_final_behavior.py)
compares direct `PortVector` construction, contextual annotation, a plain
generic helper and the overloaded helper. With the required and informational
tools:

| Expression | mypy | Pyright | ty | basedpyright | Pyrefly | Zuban |
|---|---|---|---|---|---|---|
| Contextual `pv: PortVector[Port, Literal[8]] = PortVector(width=width8, ports=...)` | `Literal` | `Literal` | `Literal` | `Literal` | `Literal` | `Literal` |
| Bare `PortVector(width=width8, ports=...)` (no context) | `Literal` | **`int`** | `Literal` | **`int`** | `Literal` | `Literal` |
| Bare `PortVector(width=8, ports=...)` (no context) | **`int`** | **`int`** | `Literal` | **`int`** | **`int`** | **`int`** |
| Bare `PortVector(width=FINAL_LITERAL_WIDTH, ...)` | `Literal` | **`int`** | `Literal` | **`int`** | `Literal` | `Literal` |
| Bare `PortVector(width=local_final8, ...)` | **`int`** | **`int`** | `Literal` | **`int`** | **`int`** | **`int`** |
| Plain generic helper `make_port_vector(width8, ...)` | `Literal` | **`int`** | `Literal` | **`int`** | `Literal` | `Literal` |
| Dynamic `int` constructor/helper | `int` | `int` | `int` | `int` | `int` | `int` |

- A contextual annotation works in all six tools and is the simplest way to
  obtain exact literal constructor inference without new public API.
- A plain generic helper does not solve Pyright's widening: it returns
  `PortVector[Port, int]` for a typed `Literal[8]` argument in Pyright.
- The overloaded helper (`04_helper_overloads.py`) does preserve literals in
  all six when given a fixed-length inline tuple. However, `(p,) * 8` is
  inferred as variadic `tuple[Port, ...]`, which does not match the fixed
  `tuple[P, P, ...]` overloads in Pyright; Pyright then takes the fallback and
  widens to `int` (observed in `explore_final_behavior.py` lines 66-68).
- `DACPorts(bits=typed_vector, ...)` and `Block(ports=typed_dac)` infer exact
  literal widths in all six when `typed_vector`/`typed_dac` has an exact type
  (`02_dacports_block_inference.py`). Generic functions such as
  `accepts_any_dac`, `rebind`, `rebind_dac` and `width_of` preserve `Literal[8]`
  and return `int` only for dynamic inputs (`explore_final_behavior.py` lines
  79-87; cases 02/03). The pyright widening problem is specifically inference
  from a **value argument** into a fresh generic parameter, not propagation of
  an already-exact type.

### 4.3 Static tuple-length limits and finite overloads

- No checker proves tuple length from a `Literal` width. Width 8 with 7 or 2
  ports is accepted by all six when annotated
  (`05_static_tuple_length_not_proven.py`), and runtime validation is required.
- Element type and container type *are* statically checked:
  `list[Port]` (`n10`) and `tuple[str, ...]` (`n11`) are rejected by all six,
  independently of length.
- Exact-length overloads on a helper can select an exact literal for a fixed
  literal tuple, but a generic fallback is required to keep dynamic-width calls
  valid; that fallback accepts mismatched counts as well
  (`05_static_tuple_length_not_proven.py`, `explore_tuple.py`). There is no
  sound mechanism found to reject arbitrary tuple-length mismatches while
  keeping dynamic widths, so T03 does **not** require static length rejection.
- Tuple-length proofs were not attempted with dependent types or arithmetic;
  §16.3 defers those, and §5.3 explicitly states the type system does not prove
  tuple length.

### 4.4 Covariance: reference syntax versus explicit declaration

[`probes/explore_variance2.py`](probes/explore_variance2.py) tested P and N
widening for three representations (and corresponding `DACPorts` N widening):

| Representation | mypy | Pyright | ty | basedpyright | Pyrefly | Zuban |
|---|---|---|---|---|---|---|
| PEP 695 `@dataclass(frozen=True)` fields (`RefPortVector`, `RefDACPorts`) | covariant | **invariant** | **invariant** | **invariant** | covariant | covariant |
| Explicit `Generic[P_co, N_co]` covariant TypeVars on frozen dataclass fields (`ExplicitPortVector`, `ExplicitDACPorts`) | covariant | covariant | covariant | covariant | covariant | covariant |
| PEP 695 read-only `@property` classes (`PropPortVector`, `PropDACPorts`) | covariant | covariant | covariant | covariant | covariant | covariant |

Details:

- The required tools disagree on the reference PEP 695 dataclass shape: mypy
  infers covariance, while Pyright 1.1.414 treats the frozen dataclass fields
  as invariant. Relying on PEP 695 auto-variance for the normative §8.6
  covariance intent therefore fails the required Pyright gate.
- Declaring explicit covariant type variables makes covariance consistent in
  all six tools while keeping the reference dataclass fields and constructor
  names. All six tools reject writes to the frozen `width` field
  (`explore_variance2.py` lines 125/129/133; negative `n12`), and runtime raises
  `FrozenInstanceError`, so the read-only surface assumed by covariance is
  enforced at both levels.
- A PEP 695 class with read-only properties also yields covariance in all six,
  but requires private storage/custom construction and does not automatically
  provide the dataclass equality/repr/constructor ergonomics. It is a viable
  alternative if the owner wants to avoid `Generic[...]` syntax.
- Covariance in integer literals is sound and useful here: `Literal[8] <: int`,
  so a known 8-bit interface can flow to a width-agnostic consumer
  (`DACPorts[int]`, `Connectable[DACPorts[int]]`), while literal consumers still
  reject `Literal[4]`, unknown `int`, `bool`, `Literal[True]` and `Literal[0]`
  (n01-n09). Covariance does **not** create `Literal[4] <: Literal[8]`,
  ordering, arithmetic or shape equality. It assumes read-only `width`/`ports`;
  a mutable class with covariant parameters would be unsound.

### 4.5 `N: int` upper bound, bool and runtime-invalid widths

- All six tools accept `PortVector[Port, bool]`,
  `PortVector[Port, Literal[True]]`, `PortVector[Port, Literal[0]]`,
  `PortVector[Port, Literal[-1]]`, and the corresponding `DACPorts[...]`
  annotations (`06_static_bound_admits_runtime_invalid.py`;
  `explore_final_behavior.py` lines 93-112).
- For `Block[DACPorts[bool]]` and `Block[DACPorts[Literal[True]]]`, all six
  tools infer `accepts_any_dac(...)` as `bool`/`Literal[True]`; for
  `Literal[0]` they infer `Literal[0]`.
- Literal-width consumers still reject those values because none is a subtype
  of `Literal[8]` (`n05`-`n07`). `N: str` is rejected by the `int` bound in all
  six (`n13`).
- Python's typing `int` includes `bool`; the type system cannot express
  `type(width) is int`, positivity or `width == len(ports)`. Those are
  deliberately runtime rules, and the runtime probe verifies that bool, zero,
  negative, non-int and int-subclass values are rejected even though some are
  statically admissible. Likewise `DACPorts[Literal[0]]` is a statically
  expressible but runtime-unconstructible type through the validated constructor.

## 5. Runtime results

Executed from the repository root:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T03-literal-widths \
  uv run python docs/experiments/T03-literal-widths/runtime_probe.py
```

Output: **Python 3.14.10**, **159 checks passed** (environment 1, portvector 69,
dacports 12, ladder 61, alias 16). Raw output is in
[`evidence/runtime.txt`](evidence/runtime.txt).

| Area | Verified behavior |
|---|---|
| `type(width) is int` | Valid widths 1, 4, 8 are built-in `int`. `True`, `False`, `0`, `-1`, `-8`, `8.0`, `"8"`, `None`, an `int` subclass and an `IntEnum` member are all rejected with `ValueError("Width must be a positive integer")`. Bool rejection works because the check is `type(width) is int`, not `isinstance`. |
| Known width/type | Widths 1, 4 and 8 produce `width` of exact type `int`; `width == len(ports)` and count is exact. |
| Tuple storage and count | `type(ports) is tuple`; width 8/count 7, width 8/count 9, width 1/count 0, width 1/count 2, width 4/count 3, width 0/count 0 and width 0/count 1 are rejected (`ValueError`; width errors for zero width, `"Port-vector cardinality mismatch"` for positive-width count mismatches). |
| Container rejection | Correct-count `list[Port]` and a `tuple` subclass are rejected with `TypeError("PortVector.ports must be an immutable tuple")`. Exact built-in tuple is required; this is stricter than `isinstance(..., tuple)` and deliberately rejects tuple subclasses/namedtuples. |
| Order | Reversing port names preserves the input tuple order; no sorting/rearrangement. |
| Immutability | `PortVector` and `DACPorts` are frozen dataclasses; assigning `width`, `ports`, `bits`, `out` or `Block.ports` raises `FrozenInstanceError`; tuple ports have no mutating methods. |
| `DACPorts`/`Block` | `bits`/`out`/`gnd` preserved; `accepts_any_dac` returns 8/4 for valid blocks; block `occurrence_names` defaults to `()`. |
| Ladder (n=1, 4, 8) | Returns `Block`/`DACPorts`/`PortVector` with exact width/count, tuple ports, `BIT_0..BIT_{n-1}` in order (MSB first), `out="LADDER_0"`, `gnd="gnd"`. Occurrence names are deterministic: n-1 `R_i`, n `2R_i`, one `TERM`, total 2n (n=1 → 2, n=4 → 8, n=8 → 16). Repeated builds produce equal values. All invalid n values (zero, negative, bool, float, string, int subclass, IntEnum) raise `ValueError("At least one bit is required")`. |
| Generic alias | `PortVector[Port, Literal[8]]` works; `get_origin` is `PortVector`, `get_args` is `(Port, Literal[8])`. Frozen instances have **no** `__orig_class__`; assigning it raises `FrozenInstanceError`. Unfrozen explicit-`Generic` and PEP 695 instances in the same probe do receive `__orig_class__` after construction, showing it is a post-construction CPython/typing implementation artifact, not a validation input. |
| Alias vs static width | `PortVector[Port, Literal[8]](width=7, ports=<7 ports>)` succeeds at runtime: the alias type argument is erased and the constructor only validates `width` (7) against `len(ports)` (7). Count/width validation is not bypassed: `width=8` with 7 ports and `width=True` both raise. Runtime cannot enforce that a `Literal[N]` alias matches the actual `width`; static checking must enforce the literal contract. |

The probe uses assertions with independently written expected names, counts,
types and exception classes/messages, and prints a summary. It does not use
`__orig_class__` for any validation decision.

### Static/runtime responsibility boundary

| Rule | Static type system | Runtime validation |
|---|---|---|
| Known width `Literal[8]` through factory | Factory overloads preserve it in all six required tools; bare generic signature fails Pyright | Not needed beyond actual value (`width`) |
| Consumer width requirements (`requires_8bits` vs 4/int/bool/0) | Rejected/exact by covariance and literal subtyping (n01-n09) | — |
| `type(width) is int`, positivity | Impossible to state in ordinary Python typing; `N: int` admits bool/0/negative | `_require_positive_width`: exact `type(...) is int` and `>= 1` |
| Tuple storage, immutability, exact count/order | `tuple[P, ...]` checks container/element type; does **not** prove length or order relative to `N` | `_require_exact_tuple`, `len(ports) == width`, frozen dataclass, tuple storage; order preserved |
| `width == len(ports)` | Impossible to prove from `Literal[N]` alone | Enforced in `PortVector.__post_init__` |
| Covariance in P/N | Static; explicit covariant parameters give consistent results; frozen fields make it sound | Types erased; runtime validates values |
| Ladder occurrence formula/n=1,4,8 | Not expressible (no dependent counts); only interfaces are typed | Checked by runtime probe; prototype stores deterministic names |
| Pairing of a static alias argument with actual value | Only the static annotation/overloads enforce it | Cannot inspect `Literal[N]`; `__orig_class__` absent/unreliable; not trusted |
| Port element types inside vector | Static (`n11` rejects `str` elements) | Not checked per element; runtime checks only container/count/width |
| Scope/name/net invariants (other tasks) | Not T03 | Out of scope; T07/T08 own runtime graph behavior |

## 6. Recommended public signatures and strategy

Recommended normative shape, based on the evidence above:

```python
P_co = TypeVar("P_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)

@dataclass(frozen=True)
class PortVector(Generic[P_co, N_co]):
    width: N_co
    ports: tuple[P_co, ...]

    def __post_init__(self) -> None:
        # type(width) is int; width >= 1; exact tuple; len(ports) == width
        ...

@dataclass(frozen=True)
class DACPorts(Generic[N_co]):
    bits: PortVector[Port, N_co]
    out: Port
    gnd: Port

class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

def accepts_any_dac[N: int](dac: Connectable[DACPorts[N]]) -> N:
    return dac.ports.bits.width

@overload
def r2r_ladder(n_bits: Literal[1], resistance: Resistance) -> Block[DACPorts[Literal[1]]]: ...
@overload
def r2r_ladder(n_bits: Literal[4], resistance: Resistance) -> Block[DACPorts[Literal[4]]]: ...
@overload
def r2r_ladder(n_bits: Literal[8], resistance: Resistance) -> Block[DACPorts[Literal[8]]]: ...
@overload
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]: ...
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    ...
```

Recommendations:

1. **Declare `PortVector`/`DACPorts` covariance explicitly** with `Generic` and
   `TypeVar(..., covariant=True)` (or use PEP 695 classes with read-only
   properties). Do not make the PEP 695 frozen-dataclass field auto-variance
   the normative covariance mechanism: mypy and Pyright 1.1.414 disagree.
   Explicit covariance is sound because the published surface is read-only:
   all six tools reject field writes and runtime raises `FrozenInstanceError`.
2. **Keep `accepts_any_dac` and `requires_8bits` signatures from §8.7/§15.1.**
   They work in all six tools for exact literal-typed inputs and dynamic
   widths; no helper or cast is needed. The negative literal/unknown rejection
   is achieved through `N_co` covariance and exact literal checking.
3. **Add literal overloads for `r2r_ladder` at widths 1, 4 and 8 plus the
   generic `[N: int]` fallback.** This is the smallest checker workaround for
   §11/§14.9/§15.1 exact literal return in both required tools. The generic
   fallback preserves dynamic `DACPorts[int]` and avoids false literal claims.
   Cost: the overload list is finite and must be extended if other widths become
   literal-contract examples; widths outside it may widen to `int` in Pyright
   (document this). Do not add overloads that would disable dynamic widths.
4. **Keep the `PortVector` constructor generic and runtime validated; use
   contextual annotation for literal constructor results.** Do not overload
   `__init__` per width or add tuple-length overloads as a normative
   requirement. `bits: PortVector[Port, Literal[8]] = PortVector(...)` works in
   all six tools; the §14.9 factory does not require raw constructor inference.
   If the owner later wants literal inference for standalone constructors, the
   optional `make_checked_port_vector` helper is a tested candidate, but it
   must be documented as finite-width and not a tuple-length proof.
5. **Enforce the runtime invariants in `PortVector.__post_init__`:**
   `type(width) is int`, `width >= 1`, exact tuple storage, `width ==
   len(ports)`, order preservation and frozen published fields. This is the
   only place bool, zero, negative, non-int, int subclasses and mismatched
   counts are practically enforceable. Keep the documented error mapping
   (`ValueError` for width/count per §5.3's reference snippet; `TypeError` for
   non-tuple container) or unify on `ValueError` if the public API prefers one
   exception class; do not silently coerce mutable lists.
6. **Treat covariance in `N` as useful and sound for read-only interfaces.**
   It permits known-width values to feed width-agnostic consumers while
   preserving exact literal rejection. It does not provide arithmetic, width
   ordering or equality; runtime still checks actual consistency.
7. **Do not use `__orig_class__` for validation or trust generic alias
   arguments.** Frozen instances do not receive it, unfrozen ones receive it
   only after construction, and aliases can claim `Literal[8]` while the
   constructor is invoked with width 7. The enforceable runtime invariant is
   `width == len(ports)` with exact width type/positivity; literal claims are a
   static contract.
8. **Amend §5.3's reference snippet if exact tuple storage is normative:** add
   the container check (`type(ports) is tuple`, or an explicitly documented
   acceptance policy for tuple subclasses) alongside the width/count checks.
   The prose says "immutable typed port vector" and §15.3 requires rejecting
   mutable/unknown containers, but the shown `__post_init__` only validates
   width and count. A small spec addition makes the runtime rule explicit.
   Similarly, document that Pyright 1.1.414 requires literal overloads (or a
   helper) for exact literal factory return in §11/§14.9.

### Classification of gaps (README taxonomy)

- **(a) Impossible in ordinary Python typing:** proving tuple length from
  `Literal[N]`, proving `width >= 1`, excluding `bool`/`0`/negative from
  `N: int`, dependent arithmetic/shape equality, runtime discovery of an
  erased generic alias argument, and making runtime `type(width) is int`
  expressible statically. These are runtime rules or deferred features
  (§16.3).
- **(b) Unsupported by a particular checker:** Pyright 1.1.414 widens literal
  value arguments in generic function inference (even typed `Literal` and
  `Final[Literal]`), so the bare §14.9 signature fails exact literal returns;
  mypy widens bare literals and `Final = 8`; ty preserved all tested literal
  forms in the bare-factory probe. Pyright/ty/basedpyright also treat PEP 695
  frozen-dataclass field auto-variance as invariant, unlike mypy/Pyrefly/Zuban.
  These are checker-capability differences, not unsound tests; overloads and
  explicit covariance are the verified workarounds.
- **(c) Inconsistent or under-specified specification examples:** the §5.3
  reference declaration combines §8.6 covariance intent with PEP 695 frozen
  dataclass fields whose auto-variance Pyright/ty treat as invariant, and its
  `__post_init__` does not enforce the immutable-tuple container rule required
  by the prose/SCOPE; §11/§15.1's exact literal factory result is not produced
  by the bare §14.9 signature in Pyright. These are not prose contradictions,
  and §8.7/§15.4 anticipated checking this; the smallest adjustments are
  explicit covariance, factory overloads and explicit container validation.
- **(d) Deliberately runtime-only rules:** `type(width) is int` (including bool
  and int-subclass rejection), positive width, exact immutable tuple storage,
  exact count/order, `width == len(ports)`, ladder n>=1 validation and runtime
  occurrence-count/name determinism. Static fixtures cannot prove these; T03
  does not require static tuple-length proofs or dependent arithmetic.

## 7. Compromises, limitations and unresolved questions

Compromises adopted in the prototype:

- Explicit `Generic`/covariant `TypeVar` syntax instead of PEP 695 class
  auto-variance, to satisfy §8.6 covariance in both required tools.
- Literal overloads for widths 1, 4 and 8 only; arbitrary literal widths may
  widen in Pyright. Overloads are a checker workaround, not a conceptual
  arithmetic mechanism.
- Exact built-in tuple required at runtime; `list` and tuple subclasses are
  both rejected. Accepting immutable tuple subclasses via `isinstance` would be
  less strict and is an open API choice.
- `TypeError` for non-tuple ports versus `ValueError` for width/count; this
  follows the §5.3 snippet for width/count and distinguishes a container type
  error. A single `ValueError` policy is also defensible if callers prefer one
  exception class.
- `Block.occurrence_names` and the minimal `Block`/`Connectable` are T03
  scaffolding, not proposed production fields; `DACPorts` does not
  independently validate `bits`/`out`/`gnd` types or re-run width checks beyond
  the validated `PortVector`. Static element checks and `PortVector` validation
  carry that contract in T03; builder-level pairing is T07/T08 work.
- The runtime probe does not verify element types in `ports` (Python types are
  erased); only the static checker rejects non-`Port` elements (n11).
- `resistance` in `r2r_ladder` is accepted for signature compatibility but not
  modeled; no graph or net semantics are attempted.

Genuine limits and unresolved questions for the owner:

1. **Covariance syntax choice:** explicit `Generic` covariant TypeVars versus
   PEP 695 read-only property classes. T03 recommends the former for the
   prototype; the latter is viable but changes constructor/equality ergonomics
   and should be decided with T06's PEP 695 findings.
2. **Overload policy:** whether `r2r_ladder` overloads for 1/4/8 should be part
   of the normative public contract, and how future literal widths should be
   added. Without them, Pyright cannot satisfy the literal return examples.
3. **Standalone constructor literal inference:** contextual annotation solves
   it; whether to expose an optional overloaded helper for ergonomics remains
   open. A plain generic helper is insufficient in Pyright.
4. **Runtime container policy:** exact tuple only, or accept immutable tuple
   subclasses/namedtuples? T03 rejects exact non-tuples; if namedtuple support
   is desired, the container check and docs must change.
5. **Exception policy:** split `TypeError`/`ValueError` as implemented, or
   unify on `ValueError` per the reference snippet style.
6. **`DACPorts` runtime validation:** should `DACPorts` enforce that `bits` is
   a `PortVector` and `out`/`gnd` are `Port` at runtime, or rely on typed
   construction? T03 leaves it minimal; the builder may own pairing checks.
7. **Static alias enforcement:** no trusted runtime check exists for a
   `Literal[N]` alias versus actual width; confirm that static checks plus
   constructor width validation are the intended split.
8. **`py.typed` packaging for experiments:** T03 needed the task-local marker
   for Pyright under the final config; decide whether experiment modules should
   carry `py.typed` or `.pyi` stubs or whether the harness should add task
   paths to Pyright search paths. T03 did not edit shared configuration.

## 8. Evidence and environment

- Static raw results: [`evidence/checkers.json`](evidence/checkers.json) and
  [`evidence/checkers.txt`](evidence/checkers.txt).
- Runtime raw results: [`evidence/runtime.txt`](evidence/runtime.txt).
- Explanatory probes (not normative fixtures):
  [`probes/explore_bare_factory.py`](probes/explore_bare_factory.py),
  [`probes/explore_final_behavior.py`](probes/explore_final_behavior.py),
  [`probes/explore_tuple.py`](probes/explore_tuple.py),
  [`probes/explore_variance2.py`](probes/explore_variance2.py) and their
  `.json` outputs.
- Python: `uv run python --version` → `Python 3.14.10`; checker tool Python is
  `docs/experiments/.tools/bin/python` → `Python 3.14.10`.
- Required tools: mypy 2.4.1, Pyright 1.1.414. Informational: ty 1.5.0,
  basedpyright 1.40.2, Pyrefly 1.5.3, Zuban 0.11.2. The runner uses
  `--config-file /dev/null --python-version 3.14 --strict` for mypy/Zuban and
  `docs/experiments/pyrightconfig.json` (`strict`, Python 3.14) for
  Pyright/basedpyright.
- Environment note: `git fetch --prune origin` failed with
  `Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`;
  no remote update could be fetched. The working branch was `main` at
  `8fc0746`, tracked files were unmodified, and only the untracked
  `docs/experiments/` tree (shared experiments plus this task directory) was
  present. No push or PR was attempted.
