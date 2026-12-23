# T02 — Interface nominality, structural protocols and variance

Experiment report for `docs/experiments/T02-interfaces-protocols/SCOPE.md`.
All artifacts in this directory are disposable typing/runtime experiments for
`docs/circuit-dsl-spec-v0.1.md`; none is a proposed production implementation.
No files outside `docs/experiments/T02-interfaces-protocols/` were modified, and
no dependency, harness or checker configuration was changed.

## 1. Scope, requirement sources and environment

### 1.1 Requirement sources

Primary requirements are in `docs/circuit-dsl-spec-v0.1.md`:

| Topic | Citation |
|---|---|
| Typed interface values, `TwoTerminalPorts`, nominality | §5.1 (`docs/circuit-dsl-spec-v0.1.md:196–245`) |
| Interface entries / definition vs occurrence | §5.2 (`:246–276`), §7 (`:358–391`) |
| `Connectable[P]`, `Definition[I]`, `Reified[D,P]` | §8.1 (`:399–418`), §8.2 (`:419–443`), §8.3 (`:444–491`) |
| Nominal interface compatibility | §8.4 (`:492–514`) |
| Structural interface constraints and independent D/P constraints | §8.5 (`:515–555`) |
| Variance and type preservation, one-TypeVar inference limits | §8.6 (`:556–574`) |
| Positive/negative typing contracts, runtime conformance, prototype gate | §15.1 (`:1439–1503`), §15.2 (`:1504–1543`), §15.3 (`:1544–1578`), §15.4 (`:1579–1592`) |
| Locked decision on hybrid aliases and nominal+structural requirements | §16.1(8) (`:1604`) |

The task scope is `SCOPE.md`. This report separates:
- **specification requirements** (what §§5.1, 7, 8.1, 8.4–8.6, 15 require),
- **observed checker behavior** (what the six tools actually accept/reject),
- **viable strategies** (declarations that work in required tools),
- **API/spec compromises** (what cannot be claimed or needs adjustment),
- **genuine impossibility** (what ordinary Python 3.14 typing cannot express).

### 1.2 Environment and tool versions

- Python 3.14.10; `uv` 0.13.13; all tools installed only in ignored
  `docs/experiments/.tools/`; no repository dependency changed.
- Required gates: **mypy 2.4.1** and **Pyright 1.1.414**.
- Informational gates: **ty 1.5.0**, **basedpyright 1.40.2**, **pyrefly 1.5.3**,
  **zuban 0.11.2**.

### 1.3 Experiment layout and harness notes

- `prototype/` is a local typed package (`prototype/__init__.py` plus
  `prototype/py.typed`). Cases use `from prototype import ...`.
- The earlier partial work had `prototype.py` as a single module outside
  `cases/`. With the current strict Pyright config (no
  `reportMissingTypeStubs` suppression) and the shared runner's absolute
  `PYTHONPATH`, Pyright reports
  `Stub file not found for "prototype" (reportMissingTypeStubs)` for that
  layout. A local package carrying `py.typed` resolves cleanly in all six tools
  under the documented command and uses no suppression. This was verified with
  temporary modules before adopting it.
- Runner diagnostic extraction uses an unanchored case basename when scanning
  ty/pyrefly error-header continuation lines. A file named
  `coupled_definition.py` therefore received false locations from
  `negative_coupled_definition.py` under ty/pyrefly. The positive fixture was
  renamed `coupled_definition_positive.py`; no harness code was edited.
  Filenames in `cases/` were checked so no case name is a suffix of another.
- The runner now preserves caller `PYTHONPATH` and sets `MYPYPATH`; the exact
  documented command below was used for the final result.
- Prior partial artifacts are preserved as
  `results/previous_partial_full_initial.json`. They were inspected and
  superseded: that run passed the prototype as an explicit mypy/Pyright source
  and still failed Pyright on `automatic_reified.py` and `inference_bounds.py`
  because those fixtures assumed checker-invariant behavior (PEP 695 frozen
  dataclass covariance and `Dog`/`Cat` common-supertype inference). Those two
  assumptions were false and were replaced by location-sensitive fixtures for
  agreed behavior plus explicit exploratory probes for the disagreements.

### 1.4 Commands actually executed

Final cases (exact documented command):

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T02-interfaces-protocols \
uv run python docs/experiments/run_checkers.py \
  docs/experiments/T02-interfaces-protocols/cases/*.py \
  --json docs/experiments/T02-interfaces-protocols/results/checkers.json
```

- Runner exit code: **0** (required gates passed). Raw six-tool JSON:
  `results/checkers.json`; console summary: `results/checkers_console.txt`.
- Each checker process exits `1` because 26 intentionally expected diagnostics
  exist; the runner judges required gates by exact location-set equality, not
  by checker exit code.

Runtime probe:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T02-interfaces-protocols \
uv run python docs/experiments/T02-interfaces-protocols/runtime_probe.py
```

- Exit code **0**; 61 assertions passed on Python 3.14.10
  (`results/runtime.txt`).

Exploratory probes (one invocation per file; these intentionally produce
diagnostics and are not acceptance suites):

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T02-interfaces-protocols \
uv run python docs/experiments/run_checkers.py \
  docs/experiments/T02-interfaces-protocols/probes/explore_NAME.py \
  --json docs/experiments/T02-interfaces-protocols/results/explore_NAME.json
```

The six `explore_NAME.py`/`.json` pairs are listed in §8.

## 2. Prototype declarations

Full declarations are in `prototype/__init__.py`. Core declarations:

```python
# Nominal interface values; all frozen dataclasses.
@dataclass(frozen=True)
class NonPolarizedPorts:
    a: Port
    b: Port
    @property
    def terminals(self) -> tuple[Port, Port]: return self.a, self.b

@dataclass(frozen=True)
class PolarizedPorts:
    positive: Port
    negative: Port
    @property
    def terminals(self) -> tuple[Port, Port]: return self.positive, self.negative

@dataclass(frozen=True)
class DiodePorts:
    anode: Port
    cathode: Port
    @property
    def terminals(self) -> tuple[Port, Port]: return self.anode, self.cathode

@dataclass(frozen=True)
class VoltageRegulatorPorts:
    vin: Port; out: Port; gnd: Port

@dataclass(frozen=True)
class DividerPorts:          # structurally identical, nominally distinct
    vin: Port; out: Port; gnd: Port

@dataclass(frozen=True)
class SignalSourcePorts:     # structurally identical, nominally distinct
    vin: Port; out: Port; gnd: Port

@dataclass(frozen=True)
class ThirdPartyPorts:       # third-party shape without inheritance
    vin: Port; out: Port; gnd: Port

@runtime_checkable
class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...

@runtime_checkable
class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...
    @property
    def out(self) -> Port: ...
    @property
    def gnd(self) -> Port: ...

class MutablePoweredSignalSource(Protocol):  # writable members
    vin: Port
    out: Port
    gnd: Port
```

Exploratory PEP 695 declarations (lines 165–202):

```python
class AutoConnectable[P](Protocol):
    @property
    def ports(self) -> P: ...

class AutoDefinition[I](Protocol):
    def instantiate(self, name: str) -> I: ...

@dataclass(frozen=True)
class AutoReified[D, P]:
    name: str; definition: D; ports: P

class AutoReifiedReadOnly[D, P]:   # read-only properties -> auto covariance
    @property
    def definition(self) -> D: ...
    @property
    def ports(self) -> P: ...
```

Explicit covariant declarations (lines 204–242):

```python
P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)

@runtime_checkable
class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...

@dataclass(frozen=True)
class Reified(Generic[D_co, P_co]):
    name: str; definition: D_co; ports: P_co

class AnyConnectable(Protocol):       # variance-independent builder fallback
    @property
    def ports(self) -> object: ...

class CoupledDefinition[D, P](Protocol):  # D and P observed jointly
    def instantiate(self, name: str) -> Reified[D, P]: ...
```

Occurrence aliases and builder bound (lines 245–305, 375, 391):

```python
type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type Diode = Reified[DiodeSpec, DiodePorts]
type Inductor = Reified[InductorSpec, NonPolarizedPorts]
type PoweredOccurrence = Reified[PoweredSpec, SignalSourcePorts]
type ThirdPartyOccurrence = Reified[ThirdPartySpec, ThirdPartyPorts]
type SpecializedThirdPartyOccurrence = Reified[
    SpecializedThirdPartySpec, SpecializedThirdPartyPorts
]

def extract_ports[P](value: Connectable[P]) -> P:
    return value.ports

def make_instance[I: Connectable[object]](
    name: str, definition: Definition[I]
) -> I:
    return definition.instantiate(name)

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I:
        return definition.instantiate(name)
```

Independent constraints (lines 451–465):

```python
def requires_resistance[D: HasResistance, P](value: Reified[D, P]) -> float:
    return value.definition.resistance

def requires_two_terminal_resistive[D: HasResistance](
    value: Reified[D, TwoTerminalPorts],
) -> float:
    return value.definition.resistance

def terminal_ports[D: HasResistance, P: TwoTerminalPorts](
    value: Reified[D, P],
) -> P:
    return value.ports
```

No `Any`, `cast`, `# type: ignore` or checker suppression is used in prototypes
or acceptance cases. `assert_type` in `cases/` is used only for positive
inference contracts. The exploration `explore_common_supertype.py` deliberately
passes a wrong expected type to reveal inferred types; it is not an acceptance
case.

## 3. Positive and negative experiments

`cases/` contains 39 files: **14 positive/observational** files and **25 negative**
files with **26** independently marked expected-error lines. No positive file
has markers. Each negative expression is in its own function or file with
`# expect-error` on the offending line.

### 3.1 Positive and observational cases

| File | What it establishes |
|---|---|
| `interfaces_structural.py` | `NonPolarizedPorts`, `PolarizedPorts`, `DiodePorts` structurally satisfy `TwoTerminalPorts` through the read-only `terminals` property; `DiodePorts` is not treated as a polarized interface at the occurrence level; occurrence aliases and `make_instance` results satisfy `Connectable[P]`; positive consumers for `VoltageRegulatorPorts`, `PolarizedPorts`, `NonPolarizedPorts`, `DiodePorts`. |
| `structural_powered.py` | `PoweredSignalSource` structural success for `PoweredSpec`, third-party, `DividerPorts`, `VoltageRegulatorPorts`, `SignalSourcePorts`, specialized and erased definitions; `requires_powered_erased`; `require_and_return` preserves P; builder `[I: Connectable[object]]` bound; `AnyConnectable` bound alternative; mutable and property-only implementations; third-party covariance; `Connectable` covariance to `Connectable[object]`. |
| `explicit_connectable.py` | Explicit `Connectable[P_co]` covariance (`SpecializedThirdPartyPorts` → `ThirdPartyPorts` → `object`). |
| `explicit_definition.py` | Explicit `Definition[I_co]` covariance (`DerivedOccurrence` → `BaseOccurrence`). |
| `explicit_reified.py` | Explicit `Reified[D_co, P_co]` covariance (`DerivedDefinition` → `BaseDefinition`, `SpecializedThirdPartyPorts` → `ThirdPartyPorts`) with `assert_type` on fields. |
| `automatic_connectable.py` | PEP 695 `AutoConnectable[P]` protocol infers covariance. |
| `automatic_definition.py` | PEP 695 `AutoDefinition[I]` protocol infers covariance. |
| `automatic_reified_fields.py` | PEP 695 frozen `AutoReified` fields are typed and the occurrence structurally satisfies `Connectable[P]`; this does not assert variance. |
| `automatic_reified_readonly.py` | PEP 695 `AutoReifiedReadOnly[D,P]` with read-only properties infers covariance and structurally satisfies `Connectable[P]`/`TwoTerminalPorts`/`PoweredSignalSource`. |
| `covariance_safe_alternatives.py` | Explicit covariant frozen generic and read-only protocol alternatives are accepted by all six tools. |
| `independent_constraints.py` | Independent D and P constraints; inconsistent `Reified[ResistorSpec, PolarizedPorts]` etc. satisfy both D and P bounds, proving the constraints do not couple D's produced interface to P. |
| `coupled_definition_positive.py` | `CoupledDefinition[D, P]` protocol couples D and P for `Reified`-returning definitions and preserves the alias. |
| `same_type_positive.py` | Shared-`T` inference agrees for comparable arguments: `Dog,Dog → Dog`, `Dog,Animal → Animal`, same alias → alias. |
| `unsafe_mutable_dataclass.py` | Observational negative result: both required tools accept a covariant mutable dataclass and a write through a base-typed function parameter; `assert_type(value.value, Derived)` still reports `Derived` even though the object can now hold `Base`. This file records unsound acceptance, not a sound contract. |

### 3.2 Negative cases

All six tools agree on the expected location for every case except the single
informational Pyrefly mismatch noted in §4. The intended rejected property is:

| File | Rejected expression | Requirement basis |
|---|---|---|
| `negative_nominal_divider.py` | `Connectable[DividerPorts]` → `requires_regulator` | §8.4 nominal interface mismatch |
| `negative_nominal_signal_source.py` | `Connectable[SignalSourcePorts]` → `requires_regulator` | §8.4/§8.5 nominal vs structural |
| `negative_nominal_third_party.py` | `Connectable[ThirdPartyPorts]` → `requires_regulator` | §8.4/§8.5 structurally matching is not nominally accepted |
| `negative_nominal_two_terminal.py` | `Connectable[PolarizedPorts]` → `requires_nonpolarized` | §8.4/§5.1 polarity nominality |
| `negative_nominal_diode_nonpolarized.py` | `Connectable[DiodePorts]` → `requires_nonpolarized` | §5.1 diode ≠ non-polarized |
| `negative_nominal_diode_polarized.py` | `Connectable[DiodePorts]` → `requires_polarized_ports` | §5.1 distinguishable terminals do not make a polarized capacitor |
| `negative_nominal_component.py` | `Inductor` → `requires_resistor` | §8.3 same P, different D |
| `negative_definition_not_occurrence.py` | `ResistorSpec` → `requires_two_terminals` | §8.1/§8.3 definition is not `Connectable` |
| `negative_missing_member.py` | `Reified[ResistorSpec, NonPolarizedPorts]` → `requires_powered` | §8.5 missing `vin`/`out`/`gnd` |
| `negative_partial_member.py` | `Reified[ThirdPartySpec, TwoOfThreePorts]` → `requires_powered` | §8.5 missing `gnd` alone is enough to fail |
| `negative_wrong_member_type.py` | `Reified[ThirdPartySpec, WrongPoweredPorts]` → `requires_powered` | §8.5 `gnd: str` is wrong type |
| `negative_wrong_terminals_type.py` | `WrongTerminalsPorts` (3-tuple) → `accept_two_terminal_interface` | §5.1 `terminals` must be `tuple[Port, Port]` |
| `negative_three_terminal_not_two_terminal.py` | `Connectable[VoltageRegulatorPorts]` → `requires_two_terminals` | §5.1/§8.1 three-terminal interface lacks `terminals` |
| `negative_mutable_member.py` | `PropertyOnlyPorts` → `requires_mutable_powered` | §8.5 read-only property is not a mutable member |
| `negative_frozen_not_mutable.py` | frozen `SignalSourcePorts` → `requires_mutable_powered` | §8.5 frozen interface is read-only |
| `negative_definition_bound.py` | `Reified[DiodeSpec, DiodePorts]` → `requires_resistance` | §8.5 D bound `HasResistance` missing |
| `negative_interface_upper_bound.py` | `Reified[ResistorSpec, VoltageRegulatorPorts]` → `terminal_ports` | §8.5 P upper bound `TwoTerminalPorts` fails |
| `negative_two_terminal_definition_bound.py` | `Reified[DiodeSpec, NonPolarizedPorts]` → `requires_two_terminal_resistive` | §8.5 D bound fails even though P is two-terminal |
| `negative_builder_narrow_bound.py` | `ThirdPartySpec` → `[I: Connectable[TwoTerminalPorts]]` builder | §8.2 narrow builder bound blocks valid powered third-party definition |
| `negative_any_bound_non_connectable.py` | `PlainDefinition` (returns `int`) → `[I: AnyConnectable]` builder | Alternative builder bound still enforces connectability |
| `negative_coupled_definition.py` | `ResistorSpec` → `CoupledDefinition[D, PolarizedPorts/ThirdPartyPorts]` | Coupled protocol rejects mismatched produced interface |
| `negative_same_type_needs_dog.py` | `needs_dog(same_type(dog, cat))` | §8.6 repeated TypeVar does not establish exact type |
| `negative_same_type_component.py` | `requires_resistor(same_type(resistor, inductor))` | §8.6 repeated TypeVar does not establish identical definition/behavior |
| `negative_auto_mutable_invariance.py` | PEP 695 mutable dataclass widened covariantly | §8.6 inferred variance follows fields; mutable field is invariant |
| `negative_covariant_mutable_protocol.py` | covariant `T_co` in Protocol with mutable `value` | §8.6 unsafe covariance declaration |

## 4. Six-checker results and diagnostic verification

### 4.1 Location-sensitive case results

| Tool | Version | Gate | Expected | Actual | Result |
|---|---|---|---|---|---|
| mypy | 2.4.1 | **required** | 26 | 26 | **PASS** |
| Pyright | 1.1.414 | **required** | 26 | 26 | **PASS** |
| ty | 1.5.0 | informational | 26 | 26 | PASS |
| basedpyright | 1.40.2 | informational | 26 | 26 | PASS |
| pyrefly | 1.5.3 | informational | 26 | 25 | **MISMATCH** |
| zuban | 0.11.2 | informational | 26 | 26 | PASS |

**Required gates passed.** The runner process exited 0. The only mismatch is
informational: Pyrefly 1.5.3 emitted no diagnostic for the covariant mutable
`Protocol` declaration at `negative_covariant_mutable_protocol.py:6`; the other
five tools all reported that line. Pyrefly did report the other 25 expected
diagnostics, including `AutoMutable` invariance, mutable-vs-read-only member
incompatibility, and coupled-definition mismatch. The mismatch is retained
rather than forcing Pyrefly via a suppression or weakened fixture.

No unexpected diagnostics occurred in positive files, no imports/stubs failed
to resolve, and Pyright's strict `reportUnusedImport`/`reportUnusedVariable`
checks were clean. Pyrefly's environment warnings about `PYTHONPATH` and
`typings` are tool notices, not fixture diagnostics.

### 4.2 Representative diagnostic codes and reasons (checked manually)

Location equality is not sufficient; messages/codes were inspected for every
negative case. Representative findings:

| Case | mypy 2.4.1 | Pyright 1.1.414 | Notes |
|---|---|---|---|
| nominal divider | `Argument 1 to "requires_regulator" has incompatible type "Connectable[DividerPorts]"; expected "Connectable[VoltageRegulatorPorts]" [arg-type]` | `reportArgumentType`: `Type parameter "P_co@Connectable" is covariant, but "DividerPorts" is not a subtype of "VoltageRegulatorPorts"` | ty/basedpyright report the structural-nominal read-type mismatch; all agree on nominal rejection. |
| third-party vs regulator | same shape, `Connectable[ThirdPartyPorts]` | same shape, `"ThirdPartyPorts" is not assignable to "VoltageRegulatorPorts"` | Structurally satisfies `PoweredSignalSource` (positive), nominally rejected by regulator. |
| missing/partial powered | `Value of type variable "P" of "requires_powered" cannot be "NonPolarizedPorts"` / `"TwoOfThreePorts"` `[type-var]` | `reportArgumentType`: `"vin" is not present`, `"out" is not present`, `"gnd" is not present` (partial case reports only `"gnd" is not present`) | Reasons confirm member-level structural checking. |
| wrong member type | `[type-var]` `P` cannot be `WrongPoweredPorts` | `reportArgumentType`: `"gnd" is an incompatible type` | ty/pyrefly also identify `gnd: str`. |
| wrong terminals type | `[arg-type]` `WrongTerminalsPorts` expected `TwoTerminalPorts` | `reportArgumentType`: return type `tuple[Port, Port, Port]` incompatible with `tuple[Port, Port]` | ty adds `tuple of length 3 is not assignable to tuple of length 2`. |
| frozen/property not mutable | `[arg-type]` `SignalSourcePorts`/`PropertyOnlyPorts` incompatible with `MutablePoweredSignalSource` | `"vin" is writable in protocol` for frozen fields; `"vin" is invariant because it is mutable` and `"property" is not assignable to "Port"` for properties | ty: `does not accept writes of type Port`; pyrefly: read-only / property is not writable. |
| definition/interface bounds | `Value of type variable "D" ... cannot be "DiodeSpec" [type-var]`; `"P" ... cannot be "VoltageRegulatorPorts"` | `DiodeSpec` missing `resistance`; `VoltageRegulatorPorts` missing `terminals`; both trace the covariant parameter | Confirms independent D/P checking. |
| builder narrow / Any bound | `[type-var]` `I` cannot be `Reified[ThirdPartySpec, ThirdPartyPorts]` / `int` | `ThirdPartyOccurrence` not assignable to `Connectable[TwoTerminalPorts]`; `int` lacks `ports` | Narrow bound blocks valid third-party powered interface; `AnyConnectable` still rejects non-connectable results. |
| coupled definition | `Argument 1 ... has incompatible type "ResistorSpec"; expected "CoupledDefinition[Never, PolarizedPorts]" [arg-type]` | `reportArgumentType`: protocol member `instantiate` return `Reified[ResistorSpec, NonPolarizedPorts]` incompatible with `Reified[D, P]` | ty/pyrefly/zuban also report the produced-interface mismatch. |
| same-type (`Dog`/`Cat`) | `Argument 1 to "needs_dog" has incompatible type "Animal"; expected "Dog" [arg-type]` | `reportArgumentType`: `Dog \| Cat` not assignable to `Dog` | ty/pyrefly report union; zuban reports `Argument 2 to "same_type" has incompatible type "Cat"; expected "Dog"` — different inference path, same rejected line. |
| same-type components | `Argument 2 to "same_type" has incompatible type "Reified[InductorSpec, NonPolarizedPorts]"; expected "Reified[ResistorSpec, NonPolarizedPorts]" [arg-type]` | `reportArgumentType`: `Resistor \| Inductor` not assignable to `Resistor` | Again consumer context affects mypy's inference; ty/pyrefly report union. |
| covariant mutable protocol | `Covariant type variable "T_co" used in protocol where invariant one is expected [misc]` | `reportInvalidTypeVarUse`: `Type variable "T_co" used in generic Protocol "MutableBoxProtocol" should be invariant` | ty `invalid-protocol`; zuban `[misc]`; **pyrefly silent**. |
| auto-mutable invariance | `[arg-type]` `AutoMutable[Derived]` vs `AutoMutable[Base]` | `reportArgumentType`: `Type parameter "T@AutoMutable" is invariant` | All six reject; PEP 695 mutable dataclass invariance is portable. |

The complete raw output of every tool is in `results/checkers.json`.

## 5. Variance table: explicit TypeVars vs PEP 695 inference

`COV` = covariance accepted in the indicated direction; `INV` = widened
assignment rejected as invariant; `UNSAFE-ACCEPT` = checker accepts a conversion
that is unsound for mutable state; `—` = tool silent on the unsafe diagnostic.

| Declaration | mypy | Pyright | ty | basedpyright | pyrefly | zuban |
|---|---|---|---|---|---|---|
| `Connectable[P_co]` explicit covariant, read-only property (case) | COV | COV | COV | COV | COV | COV |
| `AutoConnectable[P]` PEP 695 Protocol, read-only property (case) | COV | COV | COV | COV | COV | COV |
| `Definition[I_co]` explicit covariant, instantiate result (case) | COV | COV | COV | COV | COV | COV |
| `AutoDefinition[I]` PEP 695 Protocol (case) | COV | COV | COV | COV | COV | COV |
| `Reified[D_co, P_co]` explicit covariant + frozen dataclass (case) | COV | COV | COV | COV | COV | COV |
| `AutoReifiedReadOnly[D,P]` PEP 695 class with read-only properties | COV | COV | COV | COV | COV | COV |
| `AutoReified[D,P]` PEP 695 `@dataclass(frozen=True)` | **COV** | **INV** | **INV** | **INV** | **COV** | **COV** |
| `AutoFrozen[T]` PEP 695 `@dataclass(frozen=True)` | **COV** | **INV** | **INV** | **INV** | **COV** | **COV** |
| `AutoMutable[T]` PEP 695 mutable dataclass | INV | INV | INV | INV | INV | INV |
| `LegacyFrozen[T_co]` explicit covariant frozen dataclass | COV | COV | COV | COV | COV | COV |
| `LegacyMutable[T_co]` explicit covariant mutable dataclass | UNSAFE-ACCEPT | UNSAFE-ACCEPT | UNSAFE-ACCEPT | UNSAFE-ACCEPT | UNSAFE-ACCEPT | UNSAFE-ACCEPT |
| `MutableProtocol(Protocol[T_co])` covariant `T_co` + mutable attribute | declaration error `[misc]` | declaration error `reportInvalidTypeVarUse` | `invalid-protocol` | `reportInvalidTypeVarUse` | — | declaration error `[misc]` |
| `AutoReadOnly[T]` PEP 695 property-only class | COV | COV | COV | COV | COV | COV |
| `AutoProtocol[T]` PEP 695 read-only Protocol | COV | COV | COV | COV | COV | COV |

Evidence: cases `explicit_*`, `automatic_*`, `covariance_safe_alternatives.py`,
`unsafe_mutable_dataclass.py`, `negative_auto_mutable_invariance.py`,
`negative_covariant_mutable_protocol.py`; explorations
`explore_variance.py`, `explore_automatic_reified.py`, `explore_mutable.py`.

### 5.1 Observed behavior and conclusions

1. **Explicit covariance is portable.** `Connectable`, `Definition` and
   `Reified` with explicit covariant `TypeVar`s and read-only properties/frozen
   fields pass in all six tools. Explicit covariance declarations work with
   frozen fields; freezing fields alone does **not** make PEP 695 auto-variance
   for a generic dataclass portable.
2. **PEP 695 auto-variance is portable for protocols and read-only property
   classes, but not for frozen dataclasses.** `AutoConnectable`,
   `AutoDefinition`, `AutoReadOnly` and `AutoReifiedReadOnly` infer covariance
   everywhere. PEP 695 `AutoReified`/`AutoFrozen` (`@dataclass(frozen=True)`)
   are invariant in Pyright, ty and basedpyright, but covariant in mypy, pyrefly
   and zuban. Required tools therefore disagree; no shared acceptance fixture
   can claim covariance for that declaration. `AutoReifiedReadOnly` and
   explicit `Generic[D_co, P_co]` are the portable alternatives.
3. **Do not claim covariance merely because runtime values are frozen.** The
   frozen dataclass disagreement is a static-inference disagreement; runtime
   immutability does not settle it.
4. **Mutable fields** make a covariant Protocol declaration invalid in
   mypy/Pyright/ty/basedpyright/zuban (Pyrefly misses it). For a mutable
   generic dataclass, both required tools accept unsafe widening and a write
   through a base-typed function parameter; Pyright's only local diagnostic on
   a direct write is an assignment-narrowing artifact (`reportAttributeAccessIssue`),
   not a sound covariance rejection, and mypy/pyrefly/zuban are silent there.
   Frozen/read-only declarations are the sound choice.

## 6. Common-supertype widening and `same_type`

`same_type[T](first: T, second: T) -> T` is the one-TypeVar-in-two-arguments
probe. In `explore_common_supertype.py` the expected type `int` is deliberately
wrong so each tool prints its inferred type:

| Expression | mypy | Pyright | ty | basedpyright | pyrefly | zuban |
|---|---|---|---|---|---|---|
| `same_type(dog: Dog, cat: Cat)` | `Animal` | `Dog \| Cat` | `Dog \| Cat` | `Dog \| Cat` | `Cat \| Dog` | `Dog \| Cat` |
| `same_type(dog, Dog())` | `Dog` | `Dog` | `Dog` | `Dog` | `Dog` | `Dog` |
| `same_type(dog, animal: Animal)` | `Animal` | `Animal` | `Animal` | `Animal` | `Animal` | `Animal` |
| `same_with_bound[T: Animal](dog, cat)` | `Animal` | `Dog \| Cat` | `Dog \| Cat` | `Dog \| Cat` | `Cat \| Dog` | `Dog \| Cat` |
| `same_type(1, "one")` | `object` | `int \| str` | `Literal[1, "one"]` | `int \| str` | `int \| str` | `int \| str` |
| `same_type(resistor, inductor)` | `Reified[object, NonPolarizedPorts]` | `Resistor \| Inductor` | `Resistor \| Inductor` | `Resistor \| Inductor` | `Inductor \| Resistor` | `Resistor \| Inductor` |

Observations:

- **Comparable arguments agree and pass:** `same_type(dog, dog) → Dog` and
  `same_type(dog, animal) → Animal` in all six. `same_type_positive.py` passes
  all six, including the component alias case.
- **Incomparable arguments diverge:** mypy computes a common supertype
  (`Animal`, `object`, `Reified[object, NonPolarizedPorts]`); Pyright, ty,
  basedpyright and zuban produce a union; pyrefly produces a union (with a
  different ordering). Adding an explicit upper bound `T: Animal` does not
  force a join in five tools; only mypy infers `Animal`. **Required tools
  disagree**, so an `assert_type(..., Animal)` fixture for `Dog`/`Cat` cannot be
  included in the shared location-suite; it was moved to the exploration.
- **Exactness is not established:** all six reject both negative fixtures
  `needs_dog(same_type(dog, cat))` and
  `requires_resistor(same_type(resistor, inductor))`, but for different
  reasons: mypy sometimes fixes `T` from an argument or consumer expected type
  and rejects the other argument (e.g. `Argument 2 to "same_type" ...`), zuban
  rejects the second argument, and the union-producing tools reject at the
  consumer. Either way, a repeated TypeVar does not prove exact type equality,
  identical implementation, orientation, width or behavior (§7, §8.6).
- **Runtime `same_type` performs no validation:** it returns the first argument
  (`same_type(1, 2) == 1`, `same_type("one", 1) == "one"`,
  `same_type(Dog(), Cat()) is dog`). Any equality/orientation guarantee must be
  nominal or explicitly validated.

## 7. Independent D/P constraints, coupling, and the `Connectable[object]` bound

### 7.1 Independent constraints do not couple D and P

`independent_constraints.py` passes in all six tools. In particular:
- `requires_resistance(Reified[ResistorSpec, DividerPorts])` and
  `requires_resistance(Reified[ResistorSpec, VoltageRegulatorPorts])` pass
  because only D is constrained.
- `requires_two_terminal_resistive(Reified[ResistorSpec, PolarizedPorts])` and
  `terminal_ports(...)` pass because `ResistorSpec` satisfies `HasResistance`
  and `PolarizedPorts` structurally satisfies `TwoTerminalPorts` — even though
  `ResistorSpec.instantiate` produces `NonPolarizedPorts`.
- Negative cases show the bounds still work independently: missing
  `HasResistance` fails at D; non-two-terminal P fails at P.

This matches §8.3's statement that no dependent type relationship between D and
P is assumed. `Reified` and the independent constraints cannot statically prove
that a pair is the one D would actually construct; the trusted definition hook
and runtime construction validation must enforce that (§8.3, §16.2).

### 7.2 Conditional bounds cannot couple D's produced instance to P

`explore_conditional_bounds.py` attempts:

```python
def definition_bound[I: Connectable[object], D: Instantiable[I]](
    definition: D,
) -> I:
    return definition.instantiate("x")
```

All six tools reject the conditional bound, in different ways:

- mypy: `Name "I" is not defined [name-defined]` at the bound; then
  `A function returning TypeVar should receive at least one argument containing the same TypeVar [type-var]`.
- Pyright: `TypeVar constraint type cannot be generic (reportGeneralTypeIssues)`;
  `TypeVar "D" appears only once...` / `TypeVar "I" appears only once...` (`reportInvalidTypeVarUse`).
- ty: `invalid-type-variable-bound: TypeVar upper bound cannot be generic`; then
  `Object of type D@definition_bound has no attribute instantiate` because the
  bound is not usable.
- basedpyright: same as Pyright.
- pyrefly: `invalid-annotation: Type variable bounds and constraints must be concrete`.
- zuban: `Name "I" is not defined [name-defined]`; then `Returning Any ... [no-any-return]`.

**Conclusion:** a PEP 695 TypeVar bound cannot reference another type parameter
across these checkers. The conditional-bound route explored here for coupling D's
produced instance to P is not expressible in ordinary Python typing supported
by the required tools.

### 7.3 A separate structural protocol can couple D and P for `Reified` definitions

`CoupledDefinition[D, P](Protocol)` with
`def instantiate(self, name: str) -> Reified[D, P]: ...` is a viable
consumer-side alternative, not a conditional bound:

- Positive (`coupled_definition_positive.py`) passes all six:
  `instantiate_coupled(ResistorSpec(...))` is inferred as `Resistor`;
  `instantiate_coupled(ThirdPartySpec())` as `ThirdPartyOccurrence`;
  `requires_nonpolarized_coupled`/`requires_third_party_coupled` accept matching
  definitions.
- Negative (`negative_coupled_definition.py`) rejects
  `ResistorSpec` where `PolarizedPorts` or `ThirdPartyPorts` is required; all
  six report the protocol's `instantiate` return-type mismatch (mypy reports
  `CoupledDefinition[Never, ...]`; Pyright/ty/pyrefly show the incompatible
  `Resistor` return; zuban reports the exact `CoupledDefinition[ResistorSpec, ...]`).

Limitation: this works because `instantiate` is annotated to return the
parameterized `Reified[D, P]` alias, the spec's intended hybrid convention
(§8.3, §16.1(8)). A nominal occurrence class with a different shape (for example
a `BlockInstance[P]` that is not `Reified[D, P]`) would not match this
protocol; a general associated-type mechanism is not available. This is an
optional consumer-side constraint, not a replacement for the independent
`Definition[I]`/`Reified[D, P]` public declarations or for construction-time
validation.

### 7.4 `Connectable[object]` builder bound

- `make_instance[I: Connectable[object]]` and
  `BlockBuilder.instantiate[I: Connectable[object]]` accept:
  - third-party `ThirdPartySpec` → exact `ThirdPartyOccurrence`;
  - specialized third-party and aliases;
  - an erased `Definition[Connectable[ThirdPartyPorts]]` (`ErasedThirdPartyDefinition`),
    preserving availability of `ports`/`vin` in the erased annotation.
- All positive builder cases pass in all six tools (`structural_powered.py`).
- A narrower `[I: Connectable[TwoTerminalPorts]]` builder bound rejects a valid
  powered third-party definition (`negative_builder_narrow_bound.py`), so it is
  not a sound general builder bound.
- `AnyConnectable` (`ports -> object`) is a variance-independent fallback bound.
  `make_instance_any`/`BlockBuilder.instantiate_any` accept the same valid
  definitions and preserve `I`; `negative_any_bound_non_connectable.py` shows it
  still rejects non-connectable results. In the tested configuration
  `Connectable[object]` itself did not block any valid third-party interface,
  so it remains the primary recommendation; `AnyConnectable` is a sound
  alternative if a checker or future variance change makes `Connectable`
  unusable as a bound.

## 8. Exploratory probes and checker disagreements

These probes were originally executed from `results/`. Their source is
archived in `probes/` and their JSON diagnostics in `evidence/`.
They intentionally include exploratory failures. Each JSON records the
original tool commands and outputs.

| Probe | Purpose | Key observation |
|---|---|---|
| `explore_variance.py/.json` | PEP 695 auto variance for read-only, frozen, mutable and legacy explicit declarations | `AutoFrozen` covariant in mypy/pyrefly/zuban but invariant in Pyright/ty/basedpyright; `AutoMutable` invariant everywhere; `AutoReadOnly`/`AutoProtocol`/`LegacyFrozen`/`LegacyMutable` conversions accepted everywhere. |
| `explore_automatic_reified.py/.json` | PEP 695 `AutoReified` vs `AutoReifiedReadOnly` | Frozen dataclass `AutoReified` split (required tools disagree); read-only property class covariant in all six; structural checks pass. |
| `explore_common_supertype.py/.json` | Inferred type of one TypeVar in two argument positions | Table in §6; mypy join vs union in five tools; consumer context changes mypy's rejection reason. |
| `explore_conditional_bounds.py/.json` | Conditional TypeVar bound `D: Instantiable[I]` | All six reject; codes quoted in §7.2. |
| `explore_builder_bounds.py/.json` | `Connectable[object]`, `AnyConnectable`, `CoupledDefinition` | Positive bounds accepted all six; mismatched coupled calls rejected all six. |
| `explore_mutable.py/.json` | Unsafe covariance of mutable fields and where diagnostics appear | Both required tools accept writing `Base` through a `LegacyMutable[Base]` parameter; Pyright/ty/basedpyright diagnose only the narrowed local write; mypy/zuban/pyrefly are silent on the write; Pyrefly has no declaration error for `MutableProtocol`; mypy/ty/Pyright/basedpyright/zuban reject the covariant mutable protocol declaration. |

### 8.1 Classification of disagreements and failures

- **Specification route not uniformly supported by checkers:** if PEP 695
  syntax is used for `Reified[D,P]`, automatic variance of a frozen dataclass
  is not portable (§8.6 intent to make D and P covariant). Required tools
  disagree; the spec must not rely on that inference. Explicit covariant
  TypeVars with frozen fields, or read-only properties, meet the intent.
- **Specification wording not universal (observed behavior):** §8.6 says
  inference "may select a common supertype." For incomparable arguments,
  Pyright/ty/basedpyright/pyrefly/zuban select a union; only mypy selects a
  join. The important invariant (repeated TypeVar is not exact equality, width
  equality or behavior equivalence) still holds in every tool, but the exact
  widened type is checker-dependent and must not be used as a public contract.
- **Checker limitation / bug (informational):**
  - Pyrefly 1.5.3 does not diagnose a covariant TypeVar in a mutable Protocol
    declaration (and reports zero errors for `explore_mutable.py`).
  - Pyright/ty/basedpyright infer invariance for PEP 695 frozen dataclasses
    despite runtime immutability; mypy/pyrefly/zuban infer covariance.
  - Pyright's local mutable-write diagnostic is a narrowing artifact and does
    not prevent the interprocedural unsafe write; it must not be mistaken for a
    soundness check.
- **Genuine impossibility in ordinary Python typing (for these tools):**
  - Conditional TypeVar bounds referencing another TypeVar (coupling D's
    produced instance to P through a bound).
  - Expressing D↔P dependency generically without a nominal `Reified` return
    annotation; no associated types/higher-kinded types.
  - Proving exact equality, identical implementation, orientation, width or
    electrical equivalence from a repeated TypeVar.
  - Making `isinstance(..., Protocol)` validate member types/signatures or
    mutability; runtime-checkable protocols check presence only.
  - Enforcing immutable interface containers/tuple lengths or electrical
    semantics statically through these declarations without additional
    runtime validation or explicit nominal types.
- **Harness observations (not spec findings, reported to lead):**
  - Local typed-stub package requirement under strict Pyright with no
    `reportMissingTypeStubs` suppression.
  - Runner diagnostic-extraction suffix collision between
    `coupled_definition.py` and `negative_coupled_definition.py` under
    ty/pyrefly; avoided by renaming. Recommend boundary-aware matching if the
    runner is revisited.

## 9. Recommended public signatures and representation

### 9.1 Recommended declarations

```python
# Nominal interface values: frozen dataclasses, distinct classes even when
# shapes coincide.
@dataclass(frozen=True)
class VoltageRegulatorPorts:
    vin: Port
    out: Port
    gnd: Port

@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port

# Structural connectivity requirement: read-only terminals property.
@runtime_checkable                      # optional; only for isinstance dispatch
class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...

# Structural minimum requirements defined by consumers.
class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...
    @property
    def out(self) -> Port: ...
    @property
    def gnd(self) -> Port: ...

# Public variance-critical types: explicit covariant TypeVars, read-only
# properties/frozen fields. Do not rely on PEP 695 frozen-dataclass inference.
P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)

@runtime_checkable
class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...

@dataclass(frozen=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co

type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type ThirdPartyOccurrence = Reified[ThirdPartySpec, ThirdPartyPorts]

# Builder preserves I; no narrower bound is sound for all connectables.
class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...

# Independent constraints remain as specified; they do not couple D and P.
def requires_resistance[D: HasResistance, P](
    c: Reified[D, P],
) -> float: ...

def requires_two_terminal_resistive[D: HasResistance](
    c: Reified[D, TwoTerminalPorts],
) -> float: ...

# Optional consumer-side coupling for Reified-returning definitions; not a
# conditional bound and not a substitute for construction-time validation.
class CoupledDefinition[D, P](Protocol):
    def instantiate(self, name: str) -> Reified[D, P]: ...
```

Rationale:
- Explicit covariant `TypeVar`s are the only representation that passed
  covariance in both required tools and all informational tools for
  `Connectable`, `Definition` and `Reified`.
- Frozen interfaces + read-only protocol properties provide the read-only
  shape used by covariance and structural checks; mutable declarations are
  rejected or unsound.
- Keep `TwoTerminalPorts`/`PoweredSignalSource` structural for shape-only
  minimums; use nominal interfaces (or explicitly documented structural
  constraints) where electrical meaning matters. Structural satisfaction is not
  evidence of polarities, ratings or behavior.
- `runtime_checkable` is optional. If exposed, document that `isinstance`
  checks member presence only (see §10), not types or semantics.
- Keep `[I: Connectable[object]]`; do not narrow it. `AnyConnectable` is the
  fallback if `Connectable` variance is ever unavailable.
- Use `CoupledDefinition[D,P]` only as an optional consumer-side constraint for
  `Reified`-shaped returns; keep independent `Definition[I]`/`Reified[D,P]` as
  the public API and validate the D/P pair at construction.

### 9.2 Recommended API/spec compromises

1. **`Reified` variance wording:** retain "D and P are covariant" (verified with
   explicit `Generic` covariant TypeVars), but note that PEP 695 auto-variance
   on frozen dataclasses is checker-dependent; either use explicit `Generic`
   declarations or read-only properties for any PEP 695 alternative. If
   read-only properties replace frozen fields, note that private backing storage
   is not runtime-frozen (verified in §10); use frozen fields or explicit
   runtime encapsulation when runtime immutability is required.
2. **`same_type` / repeated-TypeVar wording:** state that repeated TypeVars
   widen to a union or common supertype depending on the checker and never prove
   exact type equality, identical implementation, orientation, width or
   behavior. Require nominal aliases or explicit checks where exactness matters.
3. **D/P coupling:** state that `Definition[I]` and `Reified[D,P]` have no
   dependent type relation; construction-time validation is mandatory. Offer
   `CoupledDefinition[D,P]` as an optional protocol-level convenience only for
   definitions whose `instantiate` exposes `Reified[D,P]`.
4. **Runtime protocol checks:** if public protocols are `runtime_checkable`,
   document presence-only semantics and do not use `isinstance` for electrical
   or signature validation.
5. **Mutable fields:** freeze public interface and occurrence values; avoid
   covariant mutable declarations. Do not use the mutable-dataclass acceptance
   as evidence of sound covariance.

## 10. Runtime results

Command and output are in §1.4 and `results/runtime.txt`; **61 checks passed on
Python 3.14.10**.

Confirmed:
- **Frozen interfaces:** `Port`, all nominal interface dataclasses,
  `Reified`, `ResistorSpec`, and `SpecializedThirdPartyPorts` reject field
  mutation; the `terminals` property cannot be replaced. Mutable comparison
  types (`MutableThirdPartyPorts`) allow writes; `PropertyOnlyPorts` and
  `AutoReifiedReadOnly` reject direct writes to their public properties.
  However, `AutoReifiedReadOnly` is a plain class, not a frozen dataclass:
  writing its private `_ports` storage changes what `ports` returns at runtime.
  Its immutability is therefore static/conventional, unlike frozen `Reified`.
- **Independent nominal identity:** `VoltageRegulatorPorts`, `DividerPorts`,
  `SignalSourcePorts` and `ThirdPartyPorts` are four distinct classes with the
  same `vin/out/gnd` fields; `isinstance` does not equate them, dataclass
  equality is nominal (equal-shaped values compare unequal), and
  `NonPolarizedPorts`/`PolarizedPorts`/`DiodePorts` are mutually distinct.
  Explicit dataclass inheritance (`SpecializedThirdPartyPorts`) does establish
  subclass identity directionally.
- **Aliases are not runtime classes:** `Resistor` is a PEP 695 alias, not a
  class; `isinstance(value, Resistor)` raises `TypeError`; occurrences have
  runtime class `Reified`, and runtime discrimination must use specification
  types, not `isinstance(value, Resistor)`.
- **Runtime-checkable `isinstance` is presence-only:** `TwoTerminalPorts`
  accepts `WrongTerminalsPorts` (wrong tuple length); `PoweredSignalSource`
  accepts `WrongPoweredPorts` (`gnd: str`); it accepts read-only property,
  mutable attribute and frozen implementations equally and cannot distinguish
  mutability; a non-runtime-checkable mutable protocol raises `TypeError` for
  `isinstance`. The occurrence wrapper `Reified` is not itself a
  `PoweredSignalSource` (it exposes `ports`, not `vin/out/gnd`), while its
  `.ports` is; `Connectable` isinstance accepts occurrences and rejects
  `ResistorSpec`/`PropertyOnlyPorts`.
- **`same_type` runtime:** returns its first argument without type or equality
  checks (`same_type(1, 2) == 1`; `same_type("one", 1) == "one"`;
  `same_type(Dog(), Cat()) is dog`).

Runtime protocol inspection cannot prove valid electrical semantics, member
types, variance, orientation, ratings or safe substitution; static
assignability remains the main experiment.

## 11. Limitations and unresolved questions

1. **Required-tool disagreement on PEP 695 frozen dataclass variance** (mypy
   covariant vs Pyright invariant) is the main unresolved spec risk. Adopting
   explicit `Generic[D_co, P_co]` for `Reified` resolves it; adopting PEP 695
   syntax for public `Reified` would require read-only properties instead of
   dataclass fields. The owner/spec must choose; this report recommends explicit
   covariant TypeVars with frozen fields.
2. **Repeated-TypeVar inference contract.** Whether the spec should require a
   join, permit a union, or remain checker-agnostic is unsettled. Since both
   forms reject unsound exact uses, the sound contract is "not exact equality";
   exact type equality should be expressed with nominal aliases or runtime
   checks, not inference.
3. **D/P coupling:** `CoupledDefinition[D,P]` works only when the definition
   returns a parameterized `Reified[D,P]`. A nominal `BlockInstance[P]` or other
   occurrence representation may require an explicit public occurrence protocol
   or per-consumer signature. Construction-time validation remains the only
   complete guard for arbitrary `Reified[D,P]` pairs.
4. **Mutable covariance:** the unsound acceptance of covariant mutable
   dataclasses in both required tools is a language/checker limitation, not a
   pattern to rely on. The public representation should be frozen/read-only;
   whether to add runtime guards against mutation of custom occurrence classes
   is an implementation decision.
5. **`runtime_checkable` policy:** presence-only checks can mislead if used for
   validation. Whether public protocols should be runtime-checkable at all, or
   checked only through explicit structural helpers, remains open.
6. **Scope limits:** this experiment does not test electrical equivalence,
   port-vector cardinality (T03/T08), graph identity/occurrence scoping
   (T01/T07), builder lifecycle (T05), generic defaults/recursive aliases (T06),
   nor any platform/checker version other than those pinned in §1.2.
7. **Informational checker gaps:** Pyrefly misses the covariant mutable
   Protocol declaration; Pyright-family and mypy-family differ on PEP 695
   frozen dataclass variance and on the exact widened type for incomparable
   same-TypeVar arguments. Required gates are mypy and Pyright; these
   disagreements are reported rather than hidden.

## 12. Deliverables

- Prototype package: `prototype/__init__.py`, `prototype/py.typed`.
- Location-sensitive fixtures: `cases/*.py` (39 files; 26 expected error lines).
- Runtime probe: `runtime_probe.py`.
- Six-tool results: `results/checkers.json`, `results/checkers_console.txt`.
- Exploratory evidence: `probes/explore_*.py` and `results/explore_*.json`.
- Runtime output: `results/runtime.txt`.
- Superseded partial baseline: `results/previous_partial_full_initial.json`.
