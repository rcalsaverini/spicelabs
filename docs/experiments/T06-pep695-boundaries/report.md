# T06 — PEP 695 syntax, defaults, bounds, and recursive aliases

Disposable typing/runtime experiment for `docs/circuit-dsl-spec-v0.1.md`
(§§3.1, 8.1–8.3, 8.5–8.7, 14.9, 15.1–15.4, 16.2–16.3), governed by
[`SCOPE.md`](SCOPE.md) and the [experiment contract](../README.md). All work is
inside `docs/experiments/T06-pep695-boundaries/`; `circuit/`, `dimensional/`,
project dependencies, shared harness and other task directories were not
modified. The shared runner/Pyright config changes were made by the lead, not by
this task.

## 1. Requirements, method, and evidence types

The specification's typing contracts are targets, not verified facts: v0.1
explicitly says its API syntax and type inference "have not been independently
executed or type-checked" (§15 intro, lines 1437; status note line 1643). This
task exercises the small language/checker surface those targets depend on.

| Requirement / question | Specification source | T06 evidence |
|---|---|---|
| Ordinary Python 3.14 typing, mypy + Pyright without plugins; report limitations rather than erase types | §8 intro (395–397), §15 intro (1437), §15.4 (1579–1591) | all `cases/`, `probes/`, `results/` |
| PEP 695 generic class/protocol/function/type-alias syntax; lazy recursive `BlockInstance[P]`; aliases with definition and port parameters | §3.1 (102–124), §8.3 (444–490) | `syntax_pep695.py`, `recursive_aliases.py`, `runtime_probe.py` |
| `Connectable[P]`, `Definition[I]`, candidate `[I: Connectable[object]]` builder bound | §8.1 (399–417), §8.2 (419–442) | `bounds_connectable.py`, `bounds_negative.py`, `variance_pep695.py`, `recursive_aliases.py` |
| `Reified[D, P]` covariance, public aliases, runtime aliases are not classes | §8.3 (444–490), §8.6 (556–573) | `variance_reified.py`, `recursive_aliases.py`, `runtime_probe.py` |
| Bounds involving `PoweredSignalSource`, nominal `Connectable[PoweredSignalSource]`, independent D/P parameters | §8.5 (515–554) | `bounds_connectable.py`, `bounds_independent*.py` |
| Whether a bound can depend on another TypeVar or express a same-type argument relationship | §8.2 (428–433), §8.5 (536–554), §8.6 (573), §16.3 (1623–1633) | `bounds_dependent.py`, `bounds_same_type.py`, `probes/expose_relationship.py`, `probes/same_type_inference.py`, runtime probe |
| `DACPorts[N: int = Literal[8]]`: omitted parameter, `int`, literals, wrong type/default, alias defaults; class default vs runtime constructor default | T06 scope; §5.3 (279–310), §8.7 (575–594), §14.9 (1170–1231), §15.1 (1487–1492), §15.2 (1532–1537) | `defaults_positive.py`, `defaults_invalid_default.py`, `defaults_wrong_specialization.py`, `literal_width_context.py`, `probes/alias_default_bare.py`, `probes/literal_generic_inference.py`, runtime probe |
| Automatic PEP 695 variance vs explicit `Generic` covariant TypeVars; recursive aliases; property-based alternatives; runtime introspection | §8.1 (409), §8.3 (457), §8.6 (556–573), §5.3 (300), §16.2 (1615, 1621) | `variance_pep695.py`, `variance_legacy.py`, `variance_recursive.py`, `variance_reified.py`, `variance_invariant_negative.py`, `probes/reified_frozen_variance.py`, `probes/portvector_variance.py`, runtime probe |
| Literal-width preservation through `r2r_ladder[N: int]`; typed literal inputs; bare-literal caveat | §5.3 (300, 310), §8.7 (587–594), §11 (785–791), §14.9 (1215–1231), §15.1 (1487–1492), §15.4 (1591) | `literal_width_context.py`, `inference_bare_literals.py`, `probes/literal_generic_inference.py` |
| Runtime syntax/introspection and runtime-vs-static distinction | T06 scope; §15.3 (1544–1577), §15.4 (1581–1589) | `runtime_probe.py` |

Evidence types are kept distinct below: **spec requirement** (what the
specification asks for), **observed runtime behavior** (Python 3.14.10),
**observed static behavior** (each checker, by location *and* reason), **viable
strategy** (works across required checkers), **compromise** (works with a
declaration or fixture adjustment), and **genuine impossibility / limitation**
of Python typing or a specific checker.

## 2. Environment, exact commands, and harness notes

Runtime: Python **3.14.10** (`uv 0.13.13`). Checkers from ignored
`docs/experiments/.tools/bin`:

| Tool | Version | Gate |
|---|---|---|
| mypy | **2.4.1** (compiled: yes) | required |
| Pyright | **1.1.414** | required |
| ty | **1.5.0** | informational |
| basedpyright | **1.40.2** (based on Pyright 1.1.414) | informational |
| Pyrefly | **1.5.3** | informational |
| Zuban | **0.11.2** | informational |

Commands actually executed from the repository root:

```bash
# Final required-gate fixture suite (19 files)
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T06-pep695-boundaries \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T06-pep695-boundaries/cases/*.py \
  --json docs/experiments/T06-pep695-boundaries/results/checkers.json

# Checker-divergence probes (deliberately outside the required gate)
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T06-pep695-boundaries \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T06-pep695-boundaries/probes/*.py \
  --json docs/experiments/T06-pep695-boundaries/results/probes.json

# Runtime introspection probe
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T06-pep695-boundaries \
  uv run python docs/experiments/T06-pep695-boundaries/runtime_probe.py
```

Results: the cases command exited **0**; required mypy 2.4.1 and Pyright 1.1.414
matched every expected location with no unexpected diagnostics. The probes
command exited **1** by design (they contain assertions required checkers are
known to fail). The runtime probe exited **0** with all independent assertions
succeeding. Raw outputs are in ignored `results/checkers.json`,
`results/probes.json`, `results/runner.log`, `results/probes.log`, and
`results/runtime_probe.log`.

Harness notes:

- Tool processes exit non-zero when a fixture intentionally contains errors
  (`mypy`, `pyright`, `basedpyright`, `pyrefly`, `zuban`), even when the runner
  reports PASS. The runner passes a required gate only by exact marked-location
  equality; reasons were inspected manually as required by the README. All 19
  marked negative lines matched for required tools; ty/Zuban also report the two
  unmarked informational divergence lines in `inference_bare_literals.py`.
- After the lead's final cleanup removed the blanket `reportMissingTypeStubs`
  suppression, Pyright/basedpyright report `reportMissingTypeStubs` for sibling
  fixture modules resolved through `PYTHONPATH` when the module is outside the
  project's `extraPaths` (the shared `pyrightconfig.json` lists only
  `circuit/src` and `dimensional/src`). This is a harness interaction, not a
  PEP 695 result. To avoid editing shared config, every fixture here is
  self-contained; minimal declarations are repeated instead of imported from
  sibling modules. If shared local stubs are desired later, the task directory
  would need to be in Pyright's `extraPaths` (an owner/lead harness decision).
- Mypy's raw output includes the harmless harness note
  `/dev/null: No [mypy] section in config file` because the runner uses
  `--config-file /dev/null`.
- No `Any`, `cast`, `ignore`, plugins, blanket ignores or type-assertion tricks
  were used. `assert_type` is used only for positive inference contracts.
  `r2r_ladder` has a typing-only `raise NotImplementedError` body; it is not a
  production implementation.

## 3. Prototype declarations

The declarations below are the smallest forms that exercised the T06 features
(full files in `cases/` and `probes/`). The spec's frozen-dataclass alternatives
and legacy explicit-variance alternatives were tested separately; see §4.4.

```python
class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...

class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...

class Reified[D, P]:                     # property-based covariance form
    def __init__(self, name: str, definition: D, ports: P) -> None: ...
    @property
    def name(self) -> str: ...
    @property
    def definition(self) -> D: ...
    @property
    def ports(self) -> P: ...

type BlockInstance[P] = Reified[Block[P], P]   # lazy recursive alias
type Component[D, P] = Reified[D, P]           # alias with D and P parameters

class Block[P]:
    def instantiate(self, name: str) -> BlockInstance[P]: ...

class Builder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...

class PoweredSignalSource(Protocol):     # vin/out/gnd read-only properties
    @property
    def vin(self) -> Port: ...

def requires_powered_source[P: PoweredSignalSource](
    source: Connectable[P],
) -> P: ...

def requires_resistance[D: HasResistance, P](c: Reified[D, P]) -> Resistance: ...
def requires_two_terminal_resistive[D: HasResistance](
    c: Reified[D, TwoTerminalPorts],
) -> Resistance: ...

class DACPorts[N: int = Literal[8]]:
    def __init__(self, width: int = 8) -> None: ...

type DACAlias[N: int = Literal[8]] = DACPorts[N]

def r2r_ladder[N: int](
    n_bits: N, resistance: int
) -> Block[DACPorts[N]]: ...
```

Positive/negative fixtures are in `cases/`; probes that intentionally fail a
required checker are in `probes/` and are documented in §5.3.

## 4. Experiments and observed behavior

### 4.1 PEP 695 syntax, aliases, and lazy recursion

**Positive (`cases/syntax_pep695.py`, `cases/recursive_aliases.py`,
`cases/variance_reified.py`, `variance_recursive.py`)** — all six checkers pass:

- Generic class, Protocol, function and `type` alias syntax; explicit class
  specialization `Box[Marker](Marker())`; inferred class/function results.
- `type BlockInstance[P] = Reified[Block[P], P]` is declared *before* `Reified`
  and `Block`; all six resolve it and infer `BlockInstance[Ports]` from
  `Builder().instantiate("grandchild", block)` where `[I: Connectable[object]]`.
- `BlockInstance[Ports]` is assignable to `Connectable[Ports]` and
  `BlockInstance[DogPorts]` (with property-based `Reified`/`Block`) is
  assignable to `BlockInstance[Ports]`; `assert_type` confirms
  `definition`/`ports` inference. `type Component[D, P] = Reified[D, P]` and the
  named `type Resistor = Reified[ResistorSpec, ResistorPorts]` work.
- `recursive_aliases_negative.py` rejects a mismatched `Component` return, a
  mismatched `BlockInstance` return and `Block[Ports](OtherPorts())`; all six
  flag the marked lines. mypy/Zuban point at the offending `Reified`/`Block`
  argument on all three; Pyright/ty/Pyrefly point at the return expression for
  the two return checks and at the constructor argument for the `Block` check.
- Runtime probe confirms aliases are `typing.TypeAliasType`; accessing
  `BlockInstance.__value__` before `Reified`/`Block` exist raises `NameError`,
  and it resolves afterwards. Named/reified aliases are not callable
  (`TypeError`) and cannot be used with `isinstance` (`TypeError`).
  `Connectable` as a Protocol is not runtime-checkable, so `isinstance` raises
  `TypeError` unless decorated `@runtime_checkable` (not required by spec).

**Explicit function type arguments are not supported
(`probes/function_specialization.py`, runtime probe).** `identity[int](1)`
raises `TypeError: 'function' object is not subscriptable` on Python 3.14, and
all six checkers reject it at line 13: mypy and Zuban report `Type application
is only supported for generic classes [misc]`; Pyright and basedpyright report
`Object of type "(value: T@identity) -> T@identity" is not subscriptable
(reportIndexIssue)`; ty reports `not-subscriptable`; Pyrefly reports
`unsupported-operation`. This is a limitation of PEP 695/Python 3.14, not a
checker disagreement: generic functions are inferred or contextually typed, not
explicitly specialized. (Class and alias specialization do work.)

**Static/runtime distinction:** static checkers validate PEP 695 syntax and
types; runtime introspection exposes `__type_params__`, `__orig_class__`,
`__value__`, defaults/bounds and variance flags, but does not enforce bounds.
See §7.

### 4.2 Generic defaults, class vs constructor defaults, and alias defaults

**Uniformly supported by all six:**

- `cases/defaults_positive.py`: `class DACPorts[N: int = Literal[8]]` omitted
  parameter infers `DACPorts[Literal[8]]`; `DACPorts[int]()` gives
  `DACPorts[int]`; `DACPorts[Literal[8]]()` and `DACPorts[Literal[16]]()` are
  preserved.
- The runtime constructor argument is independent of the generic default:
  `defaults_positive.py` asserts that `DACPorts(16)` still has static type
  `DACPorts[Literal[8]]`; the constructor default is merely `width: int = 8`.
  The runtime probe asserts `DACPorts().width == 8` and
  `DACPorts(16).width == 16`.
- Explicit alias specializations and fixed aliases:
  `DACAlias[Literal[8]]`, `DACAlias[int]`, `type DefaultDAC = DACPorts`,
  `type SixteenDAC = DACPorts[Literal[16]]`, `type FixedAlias = DACAlias[Literal[8]]`
  all pass.
- Generic defaults also work on Protocols (`DefaultReader[T = Literal[8]]`),
  functions (`empty_list[T = Literal[8]]`) and frozen dataclasses
  (`FrozenDAC[N: int = Literal[8]]`) in all six.
- Runtime introspection: `DACPorts.__type_params__[0]` has `__bound__ is int`,
  `has_default() is True`, `__default__ == Literal[8]`,
  `evaluate_default() == Literal[8]`; `DACAlias` reports the same default and
  its `__value__` is `DACPorts[N]`. `DACPorts[str]()` is accepted by Python at
  runtime (`__orig_class__ == DACPorts[str]`); static checkers reject it.

**Negative (`cases/defaults_invalid_default.py`,
`cases/defaults_wrong_specialization.py`):** all six reject a bound-incompatible
default `Literal["8"]` and both `DACPorts[str]()` and
`DACPorts[Literal["8"]]()`. Reasons differ by checker but the locations match;
see §6.

**Checker divergence — bare generic-alias defaults
(`probes/alias_default_bare.py`):** all six accept the class default and
explicit alias specialization, but when a generic alias with its *own* parameter
default is used unparameterized:

- mypy, ty, Pyrefly and Zuban apply the default: `alias_default`/return has
  `DACPorts[Literal[8]]`.
- Pyright 1.1.414 and basedpyright 1.40.2 substitute the bound: they report
  `assert_type` mismatches "expected `DACPorts[Literal[8]]` but received
  `DACPorts[int]`" (probe lines 19 and 26). This occurs for both a variable
  annotated `DACAlias` and a function returning `DACAlias`.

This is a Pyright/basedpyright limitation/bug relative to PEP 696, not a reason
to avoid the class default. The required-gate fixture therefore uses the class
default and explicit alias specialization, and the bare-alias case is isolated
in `probes/`.

**Runtime compiler rule:** default ordering is enforced by the Python compiler:
`class Bad[T = int, U]: pass` raises `SyntaxError: non-default type parameter
'U' follows default type parameter`, while `class Good[T, U = int]: pass`
compiles. A default that violates a bound is *not* rejected at runtime; only
the static checkers reject it.

**Smallest adjustment (defaults):** keep
`class DACPorts[N: int = Literal[8]]` — it is uniformly supported at class level
and preserves explicit literal widths. If an alias default is introduced, do
not rely on bare `DACAlias` under required Pyright; require explicit
specialization (`DACAlias[Literal[8]]`) or use the class default (`DACPorts`) as
the fallback. Omitting an alias default while keeping explicit specializations
preserves everything the fixtures need.

### 4.3 Bounds and dependent constraints

**Viable, uniform across all six:**

- Candidate builder bound: `def instantiate[I: Connectable[object]](name,
  definition: Definition[I]) -> I` accepts `ResistorDefinition` and infers
  `Resistor`; applied to the recursive `Block[P]` it infers
  `BlockInstance[Ports]` (`bounds_connectable.py`, `recursive_aliases.py`).
- Structural bound preserving the concrete interface:
  `requires_powered_source[P: PoweredSignalSource](source: Connectable[P]) -> P`
  accepts `Divider` and returns `DividerPorts`; nominal
  `Connectable[PoweredSignalSource]` also accepts `Divider`. `TwoTerminal` and
  `BadSource` are rejected by both forms (`bounds_negative.py`; all six flag the
  six marked lines).
- Independent D/P bounds: `requires_resistance[D: HasResistance, P](c:
  Reified[D, P])` and `requires_two_terminal_resistive[D: HasResistance](c:
  Reified[D, TwoTerminalPorts])` accept a positive `Resistor` and reject wrong
  port type / missing resistance (`bounds_independent*.py`; all six flag both
  marked lines). `Definition[I]` covariance in I is also accepted by all six
  (`variance_pep695.py`).
- Alternative upper bounds available: `[I: Connectable[object]]` (candidate),
  `[P: PoweredSignalSource]` on `Connectable[P]` (preserves P and checks the
  interface structurally), nominal `Connectable[PoweredSignalSource]`
  (intentionally forgets the concrete interface), and independent
  `[D: HasResistance, P]` / `[D: HasResistance]` bounds.

**Genuine impossibility — bound conditional on another TypeVar
(`cases/bounds_dependent.py`, runtime probe):**

- `def expose[P, I: Connectable[P]](...)` is rejected by every checker at the
  signature line (26), and quoting the bound (`I: "Connectable[P]"`) does not
  help (line 30).
- The reasons split into two families: mypy/Zuban `Name "P" is not defined
  [name-defined]`; Pyright/basedpyright `TypeVar constraint type cannot be
  generic (reportGeneralTypeIssues)`; ty `invalid-type-variable-bound: TypeVar
  upper bound cannot be generic`; Pyrefly `Type variable bounds and constraints must be concrete
  [invalid-annotation]`.
- Python runtime compiles and executes the unquoted signature, and
  `f.__type_params__[1].__bound__` is `C[P]`. Runtime acceptance is therefore not
  evidence of static expressibility; the typing specification requires
  concrete bounds.

**Same-TypeVar limitation and the workaround that does not work
(`cases/bounds_same_type.py`, `probes/expose_relationship.py`,
`probes/same_type_inference.py`):**

- `def same_type[T](left: T, right: T) -> tuple[T, T]` accepts
  `same_type(Dog(), Animal())`, `same_type(Dog(), Cat())` and
  `same_type(Dog(), Rock())`. It unifies to a common supertype rather than
  requiring equality: mypy infers `Animal`/`object`; Pyright, basedpyright, ty,
  Pyrefly and Zuban infer `Dog | Cat` / `Dog | Rock`. The probes record the
  mypy reading via `assert_type`; the other five report the union. There is no
  static error, so a negative fixture expecting rejection would be wrong.
- Using `Connectable[P]` as an ordinary parameter type does not enforce the
  relationship either: `expose[P](instance: Connectable[P], ports: P)` accepts
  `expose(Spec(), OtherPorts())`. mypy widens P to `object`; the other five
  infer `Ports | OtherPorts` (probe line 41). This is exactly the §8.6 warning:
  one generic parameter in two argument positions is not proof of type equality.
- Consequence for the DSL: where an actual width/interface relationship must be
  enforced (e.g., two `PortVector[P, N]` values as in §5.3 line 310), it must be
  runtime-validated. Static type-level exact equality or dependent bounds are
  not expressible in Python 3.14 typing. This aligns with §8.7 and §16.3
  (no dependent arithmetic/range proofs).

### 4.4 Variance: automatic PEP 695, explicit legacy, properties, and frozen data

**Positive, uniform across all six:**

- `cases/variance_pep695.py`: read-only `ReadOnly[T]` (property getter only)
  and `ReadProtocol[T]` are covariant; a `Sink[T]` that only consumes `T` is
  contravariant (`Sink[Animal]` accepted where `Sink[Dog]` is expected);
  `Definition[Dog]` is accepted where `Definition[Animal]` is expected.
- `cases/variance_legacy.py`: legacy `Generic[T_co]`, `Protocol[T_co]` and
  `Generic[D_co, P_co]` with explicit covariant `TypeVar`s pass in all six.
- `cases/variance_recursive.py`: recursive `type Nested[T] = T |
  tuple[Nested[T], ...]` is covariant in all six.
- `cases/variance_reified.py`: `Reified[D, P]` implemented with private storage
  and read-only properties is covariant in D and P; through
  `type PropsInstance[P] = Reified[Spec, P]`, `PropsInstance[DogPorts]` is
  accepted as `PropsInstance[Ports]` by all six. `cases/recursive_aliases.py`
  similarly passes `BlockInstance[DogPorts]` to `BlockInstance[Ports]`.

**Negative, uniform across all six:** `cases/variance_invariant_negative.py`
shows automatic inference is invariant when T is consumed by a mutating method
(`MutableBox.replace`), a property setter (`SetterBox`) or a public writable
attribute (`PublicAttr`). All six reject covariance at the three marked lines
with "invariant" reasons (see §6). A `PublicAttr`/`Attrs` public attribute is
invariant in every checker in the probes as well.

**Checker divergence — frozen dataclasses (`probes/reified_frozen_variance.py`,
`probes/portvector_variance.py`):**

- `Reified` with public attributes: invariant in all six (mypy/Pyright/ty/
  basedpyright/Pyrefly/Zuban all report the attribute-form mismatch).
- `Reified` with read-only properties: covariant in all six.
- `@dataclass(frozen=True)` `Reified`, and the spec-shaped frozen dataclasses
  `PortVector[P, N]` and `DACPorts[N]` from §5.3, are treated as covariant by
  **mypy, Pyrefly and Zuban**, but as **invariant by Pyright 1.1.414,
  basedpyright 1.40.2 and ty 1.5.0** under PEP 695 automatic variance.
  - `portvector_variance.py`: Pyright/basedpyright/ty reject
    `PortVector[Port, Literal[8]] -> PortVector[Port, int]` (line 90) and
    `DACPorts[Literal[8]] -> DACPorts[int]` (line 93), reporting the second
    parameter/type parameter as invariant. mypy/Pyrefly/Zuban accept both.
  - The same probe includes a read-only-property `PropsPortVector[P, N]` and a
    legacy `@dataclass(frozen=True) class LegacyPortVector(Generic[P_co, N_co])`;
    those covariance checks pass in all six (no errors on their lines).
  - `reified_frozen_variance.py`: Pyright/basedpyright/ty reject `Frozen`
    covariance (line 73); mypy/Pyrefly/Zuban accept it. All six reject the
    public-attribute `Attrs` form (line 70).
- Therefore the spec's `@dataclass(frozen=True)` declarations for `Reified`
  (§8.3), `PortVector` and `DACPorts` (§5.3) do **not** provide the intended
  covariance under required Pyright/ty with PEP 695 auto inference. This is a
  checker limitation (explicit `Generic` covariant TypeVars work in all six),
  not a Python impossibility. §8.3's "Read-only fields or properties are
  necessary" should be sharpened: frozen dataclass fields are read-only at
  runtime but are not recognized as covariant by Pyright/ty; use private
  fields + read-only properties, or explicit legacy covariant TypeVars.

**Runtime introspection:** `typing` exposes `__infer_variance__`,
`__covariant__`, `__contravariant__`, `has_default()`, `__default__` and
`evaluate_default()`. Auto PEP 695 type parameters report
`__infer_variance__ is True` and explicit flags `False`; legacy covariant
`TypeVar`s report `__infer_variance__ is False`, `__covariant__ is True`,
`has_default() is False` and `__default__ is NoDefault`. Runtime does **not**
record the inferred direction (covariant/contravariant/invariant) for
`__infer_variance__` parameters; that can only be observed through static
assignability. Legacy `Generic` classes expose `__parameters__` and empty
`__type_params__`; PEP 695 classes expose `__type_params__`.

### 4.5 Literal-width preservation and `r2r_ladder`

**Portable strategy (`cases/literal_width_context.py`, all six pass):** give the
call-site binding an explicit expected type:

```python
width8: Literal[8] = 8
dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10)
assert_type(dac8, Block[DACPorts[Literal[8]]])
requires_8bits(dac8)
```

**Checker divergence under unconstrained inference
(`probes/literal_generic_inference.py`):**

| Expression | mypy | Pyright | ty | basedpyright | Pyrefly | Zuban |
|---|---|---|---|---|---|---|
| `dac8 = r2r_ladder(width8, 10)` where `width8: Literal[8]` | `Block[DACPorts[Literal[8]]]` | `Block[DACPorts[int]]` | `Literal[8]` preserved | `int` | `Literal[8]` preserved | `Literal[8]` preserved |
| `assert_type(dac8, Block[DACPorts[Literal[8]]])` (line 43) | passes | **fails** | passes | **fails** | passes | passes |
| `requires_8bits(dac8)` (line 44) | passes | **fails** | passes | **fails** | passes | passes |
| `dac4 = r2r_ladder(width4, 10)`; `assert_type(...Literal[4])` (line 47) | passes | **fails** (`int`) | passes | **fails** (`int`) | passes | passes |
| `bare8 = r2r_ladder(8, 10)`; `assert_type(bare8, Block[DACPorts[int]])` (line 53) | passes (`int`) | passes (`int`) | **fails** (`Literal[8]`) | passes (`int`) | passes (`int`) | passes (`int`) |
| `context_typed: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10)` | passes | passes | passes | passes | passes | passes |

**Bare literal inference (`cases/inference_bare_literals.py`):**
`identity("port")`/`identity(8)` produce `str`/`int` in mypy, Pyright,
basedpyright and Pyrefly, but preserve `Literal["port"]`/`Literal[8]` in ty and
Zuban. That is why the required-gate fixture uses marker class values and
explicit types rather than bare literal `assert_type`s; the divergence is kept
visible as an informational runner mismatch.

**Implication for §8.7 / §14.9 / §15.1:** the specification's warning about bare
literal widening is real, but a typed-literal input is not sufficient for
Pyright when the generic call is unconstrained: even
`width8: Literal[8]` is widened to `int` when inferring `r2r_ladder(width8, ...)`
outside an expected-type context. The spec's `assert_type(dac8, ...)` at lines
1227–1228 would fail required Pyright if retained literally at that call site.
The smallest fix is an explicit expected type at the call site
(`dac8: Block[DACPorts[Literal[8]]] = ...`), as in
`literal_width_context.py`, or a fixed-width helper/overload; explicit function
type arguments (`r2r_ladder[Literal[8]](...)`) are not supported. The
specification already permits an explicit result inside the factory
(`ports: DACPorts[N] = ...`, §14.9 line 1216) and a typed helper (§8.7 line
594, §15.4 line 1591); this evidence extends that recommendation to the call
site for Pyright.

## 5. Six-tool result matrices

### 5.1 Required-gate fixture suite (`cases/*.py`, 19 files, 19 marked lines)

| Tool | Version | Gate | Result (location equality) | Actual error lines | Notes |
|---|---|---|---|---|---|
| mypy | 2.4.1 | required | **PASS** | 19/19 expected | reasons inspected; concise messages |
| Pyright | 1.1.414 | required | **PASS** | 19/19 expected | reasons inspected; verbose reasons |
| ty | 1.5.0 | informational | MISMATCH (informational) | 21 (19 + `inference_bare_literals.py:16,17`) | extra literal-preservation assertions |
| basedpyright | 1.40.2 | informational | **PASS** | 19/19 expected | matches Pyright 1.1.414 |
| Pyrefly | 1.5.3 | informational | **PASS** | 19/19 expected | environment warnings only |
| Zuban | 0.11.2 | informational | MISMATCH (informational) | 21 (19 + `inference_bare_literals.py:16,17`) | literal-preservation assertions |

The required gate **passes**: both mypy 2.4.1 and Pyright 1.1.414 record exactly
the marked diagnostic lines and no others. The runner exited 0. The only
informational mismatches are the two deliberate bare-literal assertions; no
negative marker was missed, no import was unresolved, and no diagnostic landed
on another line. All 19 negative lines also match for basedpyright and Pyrefly;
ty and Zuban match all 19 marked lines plus the two informational lines.

### 5.2 Feature support summary (observed across all six)

| Feature / contract | mypy 2.4.1 | Pyright 1.1.414 | ty 1.5.0 | basedpyright 1.40.2 | Pyrefly 1.5.3 | Zuban 0.11.2 | T06 judgement |
|---|---|---|---|---|---|---|---|
| PEP 695 class/protocol/function/`type` alias syntax; explicit class specialization | yes | yes | yes | yes | yes | yes | viable |
| Lazy recursive `BlockInstance[P]`; named / D+P aliases; builder inference | yes | yes | yes | yes | yes | yes | viable |
| Explicit function type arguments (`f[T](...)`) | rejects | rejects | rejects | rejects | rejects | rejects | impossible (runtime `TypeError`) |
| Class/Protocol/function/frozen-dataclass generic defaults | yes | yes | yes | yes | yes | yes | viable |
| Bare generic-alias default (`DACAlias` unparameterized) | yes | **no** (`int`) | yes | **no** (`int`) | yes | yes | compromise / checker bug |
| Bound-incompatible default; wrong specialization (`str`, `Literal["8"]`) | rejects | rejects | rejects | rejects | rejects | rejects | viable |
| `[I: Connectable[object]]` builder bound; `Definition[I]` covariance | yes | yes | yes | yes | yes | yes | viable |
| `[P: PoweredSignalSource]` structural bound; nominal `Connectable[PoweredSignalSource]` | yes | yes | yes | yes | yes | yes | viable |
| Independent `[D: HasResistance, P]` / fixed-port `[D: HasResistance]` bounds | yes | yes | yes | yes | yes | yes | viable |
| Dependent bound `[P, I: Connectable[P]]` (quoted or not) | rejects | rejects | rejects | rejects | rejects | rejects | impossible statically |
| Exact same-type equality via repeated `T` | widens | widens | widens | widens | widens | widens | impossible statically |
| Auto covariance: read-only class, Protocol, property `Reified`, recursive alias | yes | yes | yes | yes | yes | yes | viable |
| Auto covariance: frozen dataclass (`Reified`, `PortVector`, `DACPorts`) | yes | **no** (invariant) | **no** | **no** | yes | yes | compromise / checker limitation |
| Explicit legacy covariant `Generic` TypeVars | yes | yes | yes | yes | yes | yes | viable fallback |
| Constructor/method/setter/public-attribute invariance | rejects | rejects | rejects | rejects | rejects | rejects | viable |
| Literal preserved through unconstrained generic call (`Literal[8]` arg) | yes | **no** (`int`) | yes | **no** (`int`) | yes | yes | compromise |
| Bare literal call inference (`"port"`, `8`) | `str`/`int` | `str`/`int` | `Literal` | `str`/`int` | `str`/`int` | `Literal` | checker divergence |
| Explicit expected-type context preserves literal | yes | yes | yes | yes | yes | yes | viable strategy |

Legend: "yes" means the behavior was accepted/consistent with the intended
contract; "no" means the checker produced a divergence (documented in §5.3);
"rejects" means the checker reported the expected negative diagnostic; "widens"
means mismatched same-TypeVar arguments are accepted and unified to a common
supertype/union.

### 5.3 Divergence probes (`probes/*.py`; deliberately outside the required gate)

The probes use the same runner command but record only the errors each tool
emits (`probes.json`). Error lines below are the observed diagnostic locations;
probes have no `# expect-error` markers because the tools disagree. Some files
pass in one tool and fail in another by design.

| Probe | mypy errors | Pyright errors | ty errors | basedpyright errors | Pyrefly errors | Zuban errors |
|---|---|---|---|---|---|---|
| `alias_default_bare.py` | none | 19, 26 | none | 19, 26 | none | none |
| `literal_generic_inference.py` | none | 43, 44, 47 | 53 | 43, 44, 47 | none | none |
| `reified_frozen_variance.py` | 70 | 70, 73 | 70, 73 | 70, 73 | 70 | 70 |
| `portvector_variance.py` | none | 90, 93 | 90, 93 | 90, 93 | none | none |
| `expose_relationship.py` | none | 41 | 41 | 41 | 41 | 41 |
| `same_type_inference.py` | none | 36, 39 | 36, 39 | 36, 39 | 36, 39 | 36, 39 |
| `function_specialization.py` | 13 | 13 | 13 | 13 | 13 | 13 |

Readings:

- **mypy** is the permissive outlier for frozen-dataclass covariance (accepts
  both `Reified`/`PortVector`/`DACPorts` frozen covariance) and uses common-base
  unification (`object`/`Animal`) for mismatched same-TypeVar arguments; it
  preserves annotated literals through generic calls.
- **Pyright and basedpyright** agree everywhere in this experiment. They
  substitute the bound for bare alias defaults, infer invariance for frozen
  dataclasses under PEP 695 auto variance, and widen annotated literals through
  unconstrained generic calls.
- **ty** shares Pyright's frozen-dataclass invariance and union inference, but
  preserves literals (including bare literals) and applies alias defaults.
- **Pyrefly and Zuban** produce identical error-line sets across all seven
  probes: they infer unions for mismatched same-TypeVar arguments, preserve
  annotated literals and alias defaults, auto-infer covariance for frozen
  dataclasses (while reporting public attributes as invariant), and accept the
  property/legacy covariance forms. See the table for exact error lines.
- The `probes` command exits 1 because required tools fail some probes; this is
  expected and is why they are not part of the required-gate suite. The cases
  suite remains the gate; probes isolate the known checker differences so they
  are not hidden by fixture choices.

## 6. Representative diagnostics and reasons

Locations alone are not sufficient: the same marked line can be rejected for
different reasons. Representative actual diagnostics (all quoted from
`results/checkers.json` and `results/probes.json`):

### 6.1 Defaults and specialization

| Case | mypy 2.4.1 | Pyright 1.1.414 / basedpyright | ty 1.5.0 | Pyrefly 1.5.3 | Zuban 0.11.2 |
|---|---|---|---|---|---|
| `InvalidDACPorts[N: int = Literal["8"]]` (`defaults_invalid_default.py:4`) | `TypeVar default must be a subtype of the bound type [misc]` | `TypeVar default type must be a subtype of the bound type (reportGeneralTypeIssues)` | `invalid-type-variable-default: TypeVar default is not assignable to the TypeVar's upper bound` | `Expected default Literal['8'] of N to be assignable to the upper bound of int [invalid-type-var]` | `TypeVar default must be a subtype of the bound type [misc]` |
| `DACPorts[str]()` (`defaults_wrong_specialization.py:9`) | `Value of type variable "N" of "DACPorts" cannot be "str" [type-var]` | `Type "str" cannot be assigned to type variable "N@DACPorts"` / `upper bound "int"` (`reportInvalidTypeArguments`) | `invalid-type-arguments: Type str is not assignable to upper bound int of type variable N@DACPorts` | `str is not assignable to upper bound int ... [bad-specialization]` | `Type argument "str" of "DACPorts" must be a subtype of "int" [type-var]` |
| `DACPorts[Literal["8"]]()` (`defaults_wrong_specialization.py:13`) | analogous `Literal['8']` / `[type-var]` | analogous `Literal['8']` / `reportInvalidTypeArguments` | analogous `invalid-type-arguments` | analogous `[bad-specialization]` | analogous `[type-var]` |
| bare `DACAlias` (`probes/alias_default_bare.py:19,26`) | no error (`Literal[8]`) | `assert_type mismatch: expected DACPorts[Literal[8]] but received DACPorts[int] (reportAssertTypeFailure)` | no error (`Literal[8]`) | no error (`Literal[8]`) | no error (`Literal[8]`) |

### 6.2 Bounds

| Case | Representative diagnostics |
|---|---|
| Dependent bound, unquoted (`bounds_dependent.py:26`) | mypy/Zuban: `Name "P" is not defined [name-defined]`; Pyright/basedpyright: `TypeVar constraint type cannot be generic (reportGeneralTypeIssues)`; ty: `invalid-type-variable-bound: TypeVar upper bound cannot be generic`; Pyrefly: `Type variable bounds and constraints must be concrete [invalid-annotation]` |
| Dependent bound, quoted (`bounds_dependent.py:30`) | same families as above; quoting does not change the rejection. |
| `requires_powered_source(TwoTerminal())` (`bounds_negative.py:102`) | mypy: `Value of type variable "P" of "requires_powered_source" cannot be "TwoTerminalPorts" [type-var]`; Pyright/basedpyright: `Argument of type "TwoTerminal" cannot be assigned ... "vin"/"out"/"gnd" is not present (reportArgumentType)`; ty: `invalid-argument-type: Argument type TwoTerminalPorts does not satisfy upper bound PoweredSignalSource`; Pyrefly: `TwoTerminalPorts is not assignable to upper bound PoweredSignalSource [bad-specialization]`; Zuban: `Argument 1 ... expected "Connectable[PoweredSignalSource]" [arg-type]` |
| `requires_powered_source(BadSource())` (`bounds_negative.py:106`) | same pattern; bad `vin: int` vs `Port` field type is reported (`"vin" is an incompatible type` in Pyright; `read type int is not assignable to Port` in ty). |
| `requires_powered_nominal(...)` (`bounds_negative.py:110,114`) | all six report argument-type mismatch against `Connectable[PoweredSignalSource]`; Pyright/ty detail the protocol `ports` member conflict. |
| `instantiate("bad", object())` / `instantiate("bad", Divider())` (`bounds_negative.py:94,98`) | all six reject; inferred expected Definition argument differs in text: mypy `Definition[Never]`, Pyright `Definition[I@instantiate]`, ty `Definition[Unknown]`, Pyrefly `Definition[@_]`, Zuban `Definition[Connectable[object]]` (`arg-type` / `invalid-argument-type` / `bad-argument-type`). |
| Independent D/P negatives (`bounds_independent_negative.py:63,67`) | mypy: `Argument 2 to "Reified" has incompatible type "PlainPorts"; expected "TwoTerminalPorts" [arg-type]` and `Value of type variable "D" ... cannot be "PlainSpec" [type-var]`; Pyright/ty/Pyrefly/Zuban report the corresponding `Reified` port/definition mismatch and bound violation (e.g., Pyright: `P@Reified is covariant, but "PlainPorts" is not a subtype of "TwoTerminalPorts"`). |
| Same-TypeVar mismatch (`probes/same_type_inference.py:36,39`) | No checker rejects the call. mypy passes the asserted `Animal`/`object` expectations; Pyright/basedpyright/ty/Pyrefly/Zuban report `assert_type` mismatches showing `Dog \| Cat` and `Dog \| Rock`. |
| `expose(Spec(), OtherPorts())` (`probes/expose_relationship.py:41`) | No checker rejects the call. mypy passes the `tuple[Connectable[object], object]` expectation; the other five report the `Ports \| OtherPorts` union. |

### 6.3 Recursive aliases and variance

| Case | Representative diagnostics |
|---|---|
| `recursive_aliases_negative.py:53,57,61` | mypy/Zuban: argument to `Reified`/`Block` has incompatible type (`OtherPorts` vs expected `ResistorPorts`/`Ports`) `[arg-type]`; Pyright: `Type "Reified[ResistorSpec, OtherPorts]" is not assignable to return type "Component[ResistorSpec, ResistorPorts]"` (`reportReturnType`, with `P@Reified is covariant` explanation); ty/Pyrefly similarly locate the return expression (line 53/57) or constructor argument (line 61). |
| `variance_invariant_negative.py:63,70,77` | mypy/Zuban: `Argument 1 ... has incompatible type "MutableBox[Dog]"; expected "MutableBox[Animal]" [arg-type]`; Pyright/basedpyright: `Type parameter "T@MutableBox" is invariant, but "Dog" is not the same as "Animal" (reportArgumentType)`; ty: `MutableBox is invariant in its type parameter` (`invalid-argument-type`); Pyrefly: `[bad-argument-type]`. Same for `SetterBox` and `PublicAttr`. |
| `probes/reified_frozen_variance.py:70,73` | Public attributes (`Attrs`) invariant in all six (mypy errors at 70; Pyright/ty/Pyrefly/Zuban likewise; ty says "invariant in its first and second type parameters"). Frozen dataclass `Frozen` covariance rejected at 73 by Pyright/basedpyright/ty (`reportArgumentType` / `invalid-argument-type`), accepted by mypy/Pyrefly/Zuban. |
| `probes/portvector_variance.py:90,93` | Pyright/basedpyright: `Type parameter "N@PortVector" is invariant, but "Literal[8]" is not the same as "int"` and `N@DACPorts` invariant (`reportArgumentType`); ty: `PortVector is invariant in its second type parameter` and `DACPorts is invariant in its type parameter`; mypy/Pyrefly/Zuban report no errors for frozen, property or legacy forms. |

### 6.4 Literal inference

| Case | Representative diagnostics |
|---|---|
| `inference_bare_literals.py:16,17` | ty: `type-assertion-failure: Argument does not have asserted type str` / `int`; inferred `Literal["port"]` / `Literal[8]`. Zuban: `Expression is of type "Literal['port']", not "str" [assert-type]` and `Literal[8]` vs `int`. mypy/Pyright/basedpyright/Pyrefly pass (they widen). |
| `probes/literal_generic_inference.py:43,44,47` (Pyright/basedpyright) | `assert_type` expected `Block[DACPorts[Literal[8]]]` (or `Literal[4]`) but received `Block[DACPorts[int]]` (`reportAssertTypeFailure`); `requires_8bits(dac8)` reports `Block[DACPorts[int]]` not assignable to `Connectable[DACPorts[Literal[8]]]` (`reportArgumentType`). |
| `probes/literal_generic_inference.py:53` (ty) | `type-assertion-failure: Argument does not have asserted type Block[DACPorts[int]]`; inferred `Block[DACPorts[Literal[8]]]`. |
| `literal_width_context.py` | No errors in any checker; explicit expected type preserves the literal. |

## 7. Runtime probe results

`runtime_probe.py` runs on Python 3.14.10, uses independent assertions and
prints a JSON summary plus a PASS line (exit 0). Key observed facts (full JSON
in `results/runtime_probe.log`):

**Aliases and lazy recursion**

- `BlockInstance`, `Component`, `Pair`, `Resistor` and `DACAlias` are
  `typing.TypeAliasType`; `BlockInstance.__type_params__` is
  `(P,)`, `Component.__type_params__` is `(D, P)`, `Resistor.__type_params__`
  is `()`, `BlockInstance[Ports]` is a specialization with origin
  `BlockInstance` and args `(Ports,)`.
- Accessing `BlockInstance.__value__` / `Component.__value__` before their
  referenced classes are defined raises `NameError`; after definitions their
  values are `Reified[Block[P], P]` / `Reified[D, P]`, with origins `Reified`
  and `Block` as expected. The alias is genuinely lazy, not a deferred
  declaration-time failure.
- Aliases are not callable constructors (`TypeError: 'typing.TypeAliasType'
  object is not callable`) and are not runtime classes (`isinstance` raises
  `TypeError: isinstance() arg 2 must be a type...`). `Component[...]`
  specialization is also not callable. This supports §8.3's prohibition on
  using `isinstance(value, Resistor)` for component discrimination.
- A non-runtime-checkable `Protocol` (`Connectable`) cannot be used with
  `isinstance` (`TypeError: Instance and class checks can only be used with
  @runtime_checkable protocols`). Runtime type discrimination must use explicit
  domain contracts or nominal classes, as §8.3 implies.
- `Block(Ports()).instantiate("child")` returns a `Reified` whose `definition`
  is the `Block` and whose `ports` is the same runtime object; `Builder` returns
  the same.

**Defaults and constructors**

- `DACPorts`'s `N` parameter: bound `int`, default `Literal[8]`,
  `has_default() True`, `evaluate_default() == Literal[8]`,
  `__infer_variance__ True`, explicit variance flags `False`.
- `DACPorts()` has no `__orig_class__` and `width == 8`; `DACPorts(16)` has
  `width == 16` and no `__orig_class__`. Explicit `DACPorts[int]()` and
  `DACPorts[Literal[8]]()` set `__orig_class__`; `DACPorts[Literal[8]](16)` has
  width 16. The static generic default and the runtime constructor default are
  independent.
- Runtime does not enforce the generic bound: `DACPorts[str]()` succeeds and
  records `__orig_class__ == DACPorts[str]`. Static checkers reject it.
- `DACAlias.__type_params__[0]` has the same bound/default; `DACAlias.__value__`
  has origin `DACPorts` and arg the alias TypeVar; `DACAlias[Literal[4]]` is a
  `types.GenericAlias` with origin `DACAlias` (not expanded to `DACPorts`),
  while `DACPorts[Literal[8]]` is a `typing._GenericAlias`; `FixedAlias.__value__`
  has origin `DACAlias`; `DefaultDAC.__value__ is DACPorts`; `SixteenDAC.__value__`
  is `DACPorts[Literal[16]]`. Runtime does not normalize alias specialization.
- Python compiler rejects non-default after default
  (`non-default type parameter 'U' follows default type parameter`), and accepts
  default after non-default (`class Good[T, U = int]`).

**Generic rules and limitations**

- A dependent bound `def f[P, I: C[P]](...)` compiles and executes; the runtime
  bound object's repr is `C[P]`, while all six static checkers reject the
  signature. Runtime syntax acceptance is not static expressibility.
- `identity[int](1)` raises `TypeError: 'function' object is not subscriptable`;
  explicit function specialization is unsupported.

**Variance introspection**

- Auto PEP 695 parameters on `ReadOnly`, `Reader` (Protocol), `Sink` and
  `DACPorts` report `__infer_variance__ True`, explicit `__covariant__`/
  `__contravariant__` `False`; legacy `T_co` reports `infer_variance False`,
  `covariant True`, `default NoDefault`; `T_default = TypeVar(...,
  bound=int, default=Literal[8])` reports `has_default True` and default
  `Literal[8]`. Legacy `Generic` class `LegacyReadOnly` reports
  `__type_params__ == ()` and `__parameters__ == (T_co,)`.
- Runtime introspection does not reveal the inferred direction for auto
  parameters; static assignability tests do.

The runtime probe does not replace §15.3's full runtime conformance suite
(duplicate names, scope identity, topology, width validation). Those remain in
T01/T05/T07/T08 scope.

## 8. Independent conclusions and recommendations

### 8.1 Recommended public declarations for Python 3.14

The declarations below were exercised by the fixtures/probes referenced in this
report and by `runtime_probe.py`; `BlockBuilder.build` is shown for context
(builder lifecycle is T05 scope). Core declarations were checked against both
required checkers, with informational results recorded:

```python
class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...

class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...

class Reified[D, P]:                       # use properties, not public fields
    def __init__(self, name: str, definition: D, ports: P) -> None: ...
    @property
    def name(self) -> str: ...
    @property
    def definition(self) -> D: ...
    @property
    def ports(self) -> P: ...

type BlockInstance[P] = Reified[Block[P], P]
type Component[D, P] = Reified[D, P]

class Block[P]:
    def instantiate(self, name: str) -> BlockInstance[P]: ...

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
    def build[P](self, *, ports: P) -> Block[P]: ...

class PoweredSignalSource(Protocol):       # read-only vin/out/gnd properties
    ...

def requires_powered_source[P: PoweredSignalSource](
    source: Connectable[P],
) -> P: ...

def requires_resistance[D: HasResistance, P](c: Reified[D, P]) -> Resistance: ...
def requires_two_terminal_resistive[D: HasResistance](
    c: Reified[D, TwoTerminalPorts],
) -> Resistance: ...

class DACPorts[N: int = Literal[8]]:
    # Keep the class-level default; it is uniformly supported.
    ...

def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]: ...

# Call-site strategy for literal width under required Pyright:
width8: Literal[8] = 8
dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10)
```

- For `Reified`, `PortVector` and `DACPorts`, if `@dataclass(frozen=True)` is
  retained for immutability/runtime validation, either (a) use explicit legacy
  `Generic[D_co, P_co]` / `Generic[P_co, N_co]` covariant `TypeVar`s (cannot be
  combined with the PEP 695 parameter list) or (b) keep PEP 695 syntax and use
  private storage with read-only properties. Both pass all six checkers.
  Do not assume a frozen dataclass field alone yields covariance in required
  Pyright or ty.
- `type BlockInstance[P] = Reified[Block[P], P]` is viable as written (lazy,
  recursive, works with the property-based `Reified`). A nominal
  `BlockInstance[P]` class remains an allowed alternative if runtime
  discrimination is needed (§8.3 lines 490); type aliases are not runtime
  classes.
- Prefer `[P: PoweredSignalSource]` when the concrete interface should be
  preserved, and nominal `Connectable[PoweredSignalSource]` when it should be
  erased. Keep independent D/P bounds; they are portable.
- Keep `DACPorts`'s class default. For any generic alias with its own default,
  either require explicit specialization or accept that Pyright/basedpyright
  will not apply it. If the class default is unavailable, `DACPorts[Literal[8]]`
  is the literal-preserving fallback.

### 8.2 Checker-dependent compromises

| Issue | Required-checker behavior | Smallest portable compromise |
|---|---|---|
| Bare generic-alias default (`DACAlias`) | Pyright/basedpyright substitute `int` for `Literal[8]` | Use explicit `DACAlias[Literal[8]]`, or the class default `DACPorts`; avoid unparameterized alias defaults in contracts. |
| Unconstrained literal-width generic call | Pyright/basedpyright widen annotated `Literal[8]` to `int`; mypy/Pyrefly/Zuban preserve annotated literals but widen bare literals; ty preserves both | Give the binding an explicit expected type (`dac8: Block[DACPorts[Literal[8]]] = ...`) or use a fixed-width helper/overload. Do not rely on unconstrained `assert_type` at call sites. |
| Frozen-dataclass covariance (`Reified`, `PortVector`, `DACPorts`) | Pyright/basedpyright/ty infer invariance; mypy/Pyrefly/Zuban infer covariance | Use private fields + read-only properties, or legacy explicit covariant `Generic` TypeVars. |
| `assert_type` on explicitly annotated variables initialized with a narrower type | Pyright/ty report the initializer/narrowed type; mypy/Pyrefly/Zuban report the declared type | Assert on function results/expressions and use assignability calls for widening; avoid `assert_type` on such variables. This affected fixture design, not the PEP 695 surface. |
| Same-TypeVar / `Connectable[P]` relationship | No static equality; mypy unifies to base, others to union; all accept mismatch | Do not promise static equality; validate width/interface relationships at runtime (§5.3 line 310; §8.7). |
| Sibling fixture imports under final Pyright config | `reportMissingTypeStubs` for modules found via `PYTHONPATH` outside `extraPaths` | Fixtures here are self-contained; if shared stubs are wanted, add the task directory to Pyright `extraPaths` at harness level (not done here). |

### 8.3 Viable strategies vs genuine impossibility / checker limitation

**Viable now (observed across required mypy/Pyright and informational tools):**

- PEP 695 classes, Protocols, functions, and type aliases; explicit class/alias
  specialization.
- Lazy recursive `BlockInstance[P]` and aliases with definition/port parameters;
  builder inference through `[I: Connectable[object]]`.
- Class/Protocol/function/frozen-dataclass generic defaults; explicit alias
  specializations.
- Concrete structural and nominal bounds; independent D/P bounds.
- Auto covariance for read-only classes, Protocols and property-based `Reified`;
  recursive-alias covariance; legacy explicit covariant TypeVars as fallback.
- Runtime validation for widths/relationships and runtime introspection of
  defaults/bounds/aliases.

**Genuine static impossibility or Python limitation:**

- A bound that refers to another TypeVar (`[P, I: Connectable[P]]`): rejected by
  all six; quoting does not help. Python runtime accepts the syntax but does not
  make it statically expressible (and runtime does not validate bounds).
- Exact same-type argument equality via a repeated TypeVar: all checkers unify
  to a common supertype/union and accept mismatches; runtime validation would
  be required for actual equality.
- Explicit function type arguments (`f[T](...)`): runtime `TypeError` and all six
  reject; PEP 695 does not add this syntax.
- Dependent D/P or width arithmetic, static length/range proofs: explicitly
  deferred by §16.3; §5.3/§8.7 rely on runtime validation.
- Runtime enforcement of generic bounds/defaults as static errors: Python
  accepts `DACPorts[str]()`; only default ordering is compiler-checked. Static
  checkers are required.

**Checker limitations, not language impossibilities:**

- Pyright 1.1.414/basedpyright 1.40.2 bare generic-alias default substitution
  and literal widening in unconstrained generic calls; mypy/ty/Pyrefly/Zuban
  differ in their treatment of literals.
- Pyright/basedpyright/ty frozen-dataclass invariance under PEP 695 auto
  variance; properties or explicit legacy covariance work in all six.
- ty/Zuban literal preservation vs mypy/Pyright/Pyrefly widening; ty differs on
  bare-literal inference; `assert_type` behavior on annotated variables differs
  (Pyright/ty narrow; mypy/Pyrefly/Zuban use declared types).
- Error-location/reason presentation differs substantially (e.g., dependent
  bound is "Name not defined" in mypy/Zuban but "generic/non-concrete bound" in
  Pyright/ty/Pyrefly), even when all six reject the same construct.

### 8.4 Proposed smallest specification adjustments

1. **§8.3 (`Reified`) and §5.3 (`PortVector`, `DACPorts`)**: annotate the
   frozen-dataclass covariance caveat. The current snippets use
   `@dataclass(frozen=True)` and §8.6 intends covariance. Under required
   Pyright and ty, PEP 695 auto variance makes those parameters invariant. Use
   private fields with read-only properties (PEP 695 form) or explicit legacy
   covariant `Generic` TypeVars (frozen-dataclass form), or explicitly state
   invariance where covariance is not required.
2. **§14.9 and §15.1 (`r2r_ladder` literal width)**: in the call-site fixtures,
   bind with an explicit expected type (or introduce a small fixed-width helper/
   overload). Do not assert unconstrained inference of
   `r2r_ladder(width, ...)` under required Pyright; the factory's internal
   `ports: DACPorts[N] = ...` annotation is not enough at the caller. Keep the
   typed literal input and runtime validation.
3. **§8.7 (typed literal input / bare literal caveat)**: clarify that a typed
   literal input alone does not preserve the literal in Pyright when the generic
   call is unconstrained; recommend explicit expected-type context or a helper.
4. **§8.6 / §16.2 (variance verification)**: require verifying the covariance
   declarations against both required checkers; retain explicit `Generic`
   covariant TypeVars as the portable fallback; do not use `@dataclass(frozen=True)`
   alone as evidence of covariance.
5. **Generic defaults (T06 proposal)**: keep `DACPorts[N: int = Literal[8]]` at
   class level; if a defaulted generic alias is added, require explicit
   specialization (or omit the alias default) unless/until Pyright applies
   alias defaults. The no-default alias fallback preserves explicit literal
   widths via `DACAlias[Literal[8]]` or `DACPorts`.
6. **§8.2/§3.1 builder bound**: keep `[I: Connectable[object]]`; it is uniform.
   Do not attempt a dependent bound; keep concrete bounds plus runtime
   validation for relationships. Keep independent D/P bounds as written.
7. **No spec change needed for** `BlockInstance[P]`, alias-with-parameters, or
   the `Definition[I]` builder hook; the nominal-class alternative in §8.3
   remains available if runtime `isinstance`/identity discrimination is needed.

## 9. Limitations and unresolved questions

- This is a minimal language/checker experiment, not the full DSL model.
  `DACPorts` here has a `width` constructor argument rather than `bits/out/gnd`;
  `PortVector` runtime cardinality validation and `r2r_ladder` topology are not
  implemented or exercised here (they belong to T03/T05/T07/T08). The
  `r2r_ladder` bodies are typing-only stubs.
- Exact checker results are version-specific: Python 3.14.10, mypy 2.4.1,
  Pyright 1.1.414, ty 1.5.0, basedpyright 1.40.2, Pyrefly 1.5.3, Zuban 0.11.2.
  Future versions may change frozen-dataclass variance, alias-default
  application, or literal widening; re-run before fixing public declarations.
- The runner's required gate checks diagnostic locations; reasons were inspected
  manually and representative reasons are recorded in §6. The probes are the
  evidence for checker differences; they are outside the required gate by
  design.
- Not tested: TypeVarTuple/ParamSpec, higher-kinded/type-level functions,
  overloads or fixed-width helper implementations, `typing.get_type_hints`,
  stubs/`py.typed`, third-party plugins, runtime validation of `PortVector`
  cardinality, full §15.3 conformance table, cross-scope identity, or the
  interaction of `r2r_ladder` with `BlockBuilder.instantiate` contextual
  inference (T05/T08). Whether a call-site expected type propagates through
  `instantiate("DAC", r2r_ladder(width, ...))` in every checker remains to be
  verified in the builder task.
- The spec's `DACPorts` (§5.3) currently has no generic default; T06's default
  is an extension requested by the task scope. The class default itself works
  uniformly; the only default-related divergence found is bare generic-alias
  default application.
- Remote synchronization could not be performed in this session:
  `git fetch --prune origin` failed with
  `Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`
  / `Could not read from remote repository`. No remote branch, PR, or
  mergeability check was possible; all work is local to the untracked
  `docs/experiments/T06-pep695-boundaries/` directory. This should be rechecked
  by the lead before integration.
- The shared harness `pyrightconfig.json` no longer suppresses
  `reportMissingTypeStubs`; sibling fixture imports through `PYTHONPATH` trigger
  that diagnostic under the project config (see §2). Fixtures were made
  self-contained rather than editing shared config; if future tasks place shared
  stubs in the task directory, the harness's `extraPaths` will need a deliberate
  adjustment.
- `assert_type` was not applied to explicitly annotated variables initialized
  with narrower values (Pyright/ty narrow those variables while mypy/Pyrefly/
  Zuban use the declared type). This is a fixture-methodology limitation, not a
  PEP 695 finding, but fixture authors should be aware of it.
- We did not verify whether mypy/Pyright's reported `Definition[Never]` /
  `Definition[Unknown]` on failed `instantiate` calls differs in any
  consequential way; all six rejected the calls, but the expected-argument
  display differs.
- No code was added to `circuit/` or `dimensional/`; no production typing
  surface has been committed. The T06 conclusions are recommendations for the
  owner/lead to approve.

## 10. Evidence inventory

| Path | Purpose |
|---|---|
| `cases/syntax_pep695.py` | PEP 695 class, Protocol, function, alias, explicit class specialization |
| `cases/inference_bare_literals.py` | intended informational divergence: bare literal widening (ty/Zuban) vs widening (others) |
| `cases/defaults_positive.py`, `defaults_invalid_default.py`, `defaults_wrong_specialization.py` | class/Protocol/function/frozen-dataclass defaults, explicit aliases, invalid default, wrong specialization |
| `cases/literal_width_context.py` | portable call-site expected-type literal preservation |
| `cases/bounds_connectable.py`, `bounds_negative.py` | `[I: Connectable[object]]`, structural/nominal `PoweredSignalSource` bounds |
| `cases/bounds_independent.py`, `bounds_independent_negative.py` | independent D/P `Reified` bounds |
| `cases/bounds_dependent.py` | dependent-bound rejection (unquoted and quoted) |
| `cases/bounds_same_type.py` | repeated TypeVar unifies to common supertype |
| `cases/recursive_aliases.py`, `recursive_aliases_negative.py` | lazy `BlockInstance[P]`, `Component[D, P]`, named `Resistor`, builder inference and negatives |
| `cases/variance_pep695.py`, `variance_legacy.py`, `variance_recursive.py`, `variance_reified.py`, `variance_invariant_negative.py` | auto/legacy/recursive/property variance and invariance negatives |
| `probes/alias_default_bare.py` | Pyright/basedpyright bare generic-alias default divergence |
| `probes/literal_generic_inference.py` | literal preservation through `r2r_ladder`/generic calls |
| `probes/reified_frozen_variance.py` | properties vs attributes vs frozen dataclass variance |
| `probes/portvector_variance.py` | spec-shaped `PortVector`/`DACPorts` covariance under frozen/property/legacy forms |
| `probes/expose_relationship.py` | `Connectable[P]` + `P` relation does not enforce equality |
| `probes/same_type_inference.py` | base-class vs union inference for mismatched repeated TypeVar |
| `probes/function_specialization.py` | explicit `f[T](...)` is unsupported statically and at runtime |
| `runtime_probe.py` | Python 3.14.10 syntax, lazy aliases, defaults, introspection, variance flags, compile rules |
| `results/checkers.json`, `results/probes.json`, `results/runner.log`, `results/probes.log`, `results/runtime_probe.log` | ignored raw evidence; commands and complete outputs |
| `SCOPE.md` | task scope (read-only) |
