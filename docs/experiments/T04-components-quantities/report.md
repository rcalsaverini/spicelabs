# T04 — Component specification inheritance, aliases, and dimensional inputs

Disposable typing/runtime experiment for `docs/circuit-dsl-spec-v0.1.md`. This
directory is the only T04 write scope; no `circuit/`, `dimensional/`, shared
harness, dependency, or other experiment file was modified. All static
fixtures target Python 3.14.10.

## 1. Scope, requirements, and files

Requirements read and exercised:

- §8.3 (`Reified[D, P]`, aliases, definition/instance pairing, no unchecked
  occurrence factory), §8.4 (nominal interfaces), §8.5 (structural consumers),
  §8.6 (variance and type preservation).
- §9.1 (independent technology/interface axes, capacitor specification family,
  aliases, `requires_electrolytic[P: TwoTerminalPorts]`), §9.2 (shared
  component vocabulary, real dimensional properties, tolerance/rating rules).
- §12 (layered validation; specification construction rejects invalid
  dimensions/magnitudes; static typing is not validation of electrical
  behavior).
- §14.2–14.3 (RC/RLC `NonPolarizedCapacitorDef`), §14.5–14.6
  (`PolarizedCapacitorDef` reservoir), §14.7 (NPN-only common-emitter input),
  §14.8 (`OpAmpDef`), §14.9 (resistor vocabulary), §14.10 (non-polarized
  flying capacitor versus polarized reservoir), §14.11 (functional timer and
  composite substitutions), §14.12 (`Timer555Def` interchangeability).
- §15.1 positive fixtures, §15.2 negative fixtures, §15.3 runtime conformance
  principles, §15.4 typing prototype gate, and `../README.md` checker contract.

Cross-reference note: `SCOPE.md` cites `§§9.1–9.3`, but v0.1 has only §9.1 and
§9.2 (no §9.3). The requested component vocabulary was treated as an extension
of §9.2; no requirement was inferred from a nonexistent section.

Artifacts in this directory:

| Path | Purpose |
|---|---|
| `prototype.py` | Disposable component/quantity declarations, aliases, validators, consumers, factories |
| `py.typed` | Inline-typing marker inside the task directory; see §5 |
| `cases/positive*.py` | Seven positive static fixtures, no `# expect-error` markers |
| `cases/negative_*.py` | Six negative static fixtures, 116 marked offending lines |
| `runtime_probe.py` | 339 asserted runtime checks in six probe groups |
| `results/checkers.json`, `results/checkers.txt` | Raw six-checker results for the final gate |
| `results/prototype-checkers.*` | All-six-tool check of `prototype.py` alone |
| `results/runtime.txt`, `results/versions.txt` | Runtime summary and exact versions |

`cases/positive.py` is the extended legacy combined fixture; the other positive
files split the claims by topic so each inference claim has a focused file.

## 2. Prototype declarations

`prototype.py` is a probe, not production code. Graph scope, builder lifecycle
and electrical behavior are intentionally absent.

### 2.1 Interfaces, protocols, and trusted occurrence pairing

```python
@dataclass(frozen=True, slots=True, eq=False)
class Port: ...

@runtime_checkable
class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...

@dataclass(frozen=True, slots=True)
class NonPolarizedPorts:
    a: Port
    b: Port
    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.a, self.b

@dataclass(frozen=True, slots=True)
class PolarizedPorts:
    positive: Port
    negative: Port
    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.positive, self.negative

class Connectable(Protocol[P_co]):
    @property
    def ports(self) -> P_co: ...

class Definition(Protocol[I_co]):
    def instantiate(self, name: str) -> I_co: ...

@dataclass(frozen=True, slots=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co

    def __post_init__(self) -> None:
        expected = _declared_port_type(self.definition)
        if expected is None:
            raise TypeError("no declared occurrence interface")
        if type(self.ports) is not expected:
            raise TypeError("declaration requires another nominal interface")
```

`D_co`, `P_co`, `I_co` are explicitly covariant `TypeVar`s. `_declared_port_type`
is a probe-only registry/explicit mapping from definition types to nominal
interface types; it is also the trusted-hook pairing rule. A base family spec
with no committed interface (`CapacitorSpec`, `ElectrolyticCapacitorSpec`)
returns `None`, so it cannot become an authoritative occurrence.

Also modelled nominal interfaces: `DiodePorts(anode, cathode)`,
`BJTPorts(base, collector, emitter)`, `OpAmpPorts(non_inverting, inverting, out,
vplus, vminus)`, `ComparatorPorts(non_inverting, inverting, out, vcc, gnd)`, and
`Timer555Ports(vcc, gnd, trigger, threshold, reset, control, discharge, out)`.
`HasResistance` is a read-only structural protocol used by the §8.5
`requires_two_terminal_resistive[D: HasResistance]` consumer.

### 2.2 Capacitor family and aliases

```python
@dataclass(frozen=True, slots=True)
class CapacitorSpec:
    capacitance: Capacitance
    rated_voltage: Voltage | None = None
    tolerance: float | None = None

    def __post_init__(self) -> None:
        _positive_finite(_require_capacitance(self.capacitance), "capacitance")
        _positive_finite_optional(
            _require_optional_voltage(self.rated_voltage, "rated_voltage"),
            "rated_voltage",
        )
        _validate_tolerance(self.tolerance)

@dataclass(frozen=True, slots=True)
class CeramicCapacitorSpec(CapacitorSpec):
    dielectric: str | None = None
    def instantiate(self, name: str) -> CeramicCapacitor: ...

@dataclass(frozen=True, slots=True)
class FilmCapacitorSpec(CapacitorSpec):
    def instantiate(self, name: str) -> FilmCapacitor: ...

@dataclass(frozen=True, slots=True)
class ElectrolyticCapacitorSpec(CapacitorSpec):
    """Nominal family; deliberately does not commit to one interface."""

@dataclass(frozen=True, slots=True)
class PolarizedElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> PolarizedElectrolyticCapacitor: ...

@dataclass(frozen=True, slots=True)
class BipolarElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> BipolarElectrolyticCapacitor: ...

type Capacitor = Reified[CapacitorSpec, TwoTerminalPorts]
type PolarizedCapacitor = Reified[CapacitorSpec, PolarizedPorts]
type NonPolarizedCapacitor = Reified[CapacitorSpec, NonPolarizedPorts]
type CeramicCapacitor = Reified[CeramicCapacitorSpec, NonPolarizedPorts]
type FilmCapacitor = Reified[FilmCapacitorSpec, NonPolarizedPorts]
type PolarizedElectrolyticCapacitor = Reified[
    PolarizedElectrolyticCapacitorSpec, PolarizedPorts
]
type BipolarElectrolyticCapacitor = Reified[
    BipolarElectrolyticCapacitorSpec, NonPolarizedPorts
]
type NonPolarizedCapacitorDef = Definition[NonPolarizedCapacitor]
type PolarizedCapacitorDef = Definition[PolarizedCapacitor]
```

`CapacitorSpec` and `ElectrolyticCapacitorSpec` are constructible specification
values (common metadata, `isinstance` participation) but expose no `instantiate`
hook. Only the concrete technology/variant classes are definitions. The
polarized/bipolar electrolytic aliases expose different nominal interfaces;
technology alone does not determine polarity.

### 2.3 Other component vocabulary and active definitions

```python
@dataclass(frozen=True, slots=True)
class ResistorSpec:
    resistance: Resistance
    tolerance: float | None = None
    rated_power: Power | None = None

@dataclass(frozen=True, slots=True)
class InductorSpec:
    inductance: Inductance
    tolerance: float | None = None

@dataclass(frozen=True, slots=True)
class DiodeSpec:
    part: str | None = None
    max_reverse_voltage: Voltage | None = None
    max_forward_current: Current | None = None

@dataclass(frozen=True, slots=True)
class BJTSpec:
    part: str | None = None
    def instantiate(self, name: str) -> BJT: ...
@dataclass(frozen=True, slots=True)
class NPNTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> NPNTransistor: ...
@dataclass(frozen=True, slots=True)
class PNPTransistorSpec(BJTSpec):
    def instantiate(self, name: str) -> PNPTransistor: ...

@dataclass(frozen=True, slots=True)
class IdealOpAmpSpec: ...
@dataclass(frozen=True, slots=True)
class OpAmpSpec: part: str
@dataclass(frozen=True, slots=True)
class CompositeOpAmpSpec: ...       # stand-in, no internals
@dataclass(frozen=True, slots=True)
class IdealComparatorSpec: ...
@dataclass(frozen=True, slots=True)
class ComparatorSpec: part: str
@dataclass(frozen=True, slots=True)
class CompositeComparatorSpec: ...  # stand-in, no internals
@dataclass(frozen=True, slots=True)
class NE555Spec: part: str = "NE555"
@dataclass(frozen=True, slots=True)
class NE555Functional: ...          # §14.11 stand-in, no internals

type Diode = Reified[DiodeSpec, DiodePorts]
type BJT = Reified[BJTSpec, BJTPorts]
type NPNTransistor = Reified[NPNTransistorSpec, BJTPorts]
type PNPTransistor = Reified[PNPTransistorSpec, BJTPorts]
type IdealOpAmp = Reified[IdealOpAmpSpec, OpAmpPorts]
type PhysicalOpAmp = Reified[OpAmpSpec, OpAmpPorts]
type CompositeOpAmp = Reified[CompositeOpAmpSpec, OpAmpPorts]
type OpAmpDef = Definition[Connectable[OpAmpPorts]]
# Comparator equivalents and:
type NE555 = Reified[NE555Spec, Timer555Ports]
type FunctionalTimer555 = Reified[NE555Functional, Timer555Ports]
type Timer555Def = Definition[Connectable[Timer555Ports]]
```

`CompositeOpAmpSpec`, `CompositeComparatorSpec` and `NE555Functional` are
interface/substitution stand-ins only. They do not model §14.11 internals,
timer logic, comparator hysteresis, or any electrical behavior.

### 2.4 Validation and consumers

Runtime specification validation is immediate in `__post_init__`:

- Wrong physical quantity type: `TypeError` naming the parameter (for example
  `resistance must be Resistance`). Guards are written as helpers accepting
  `object`, so they are real runtime checks and do not trigger Pyright's
  `reportUnnecessaryIsInstance` for statically typed fields.
- Non-positive magnitudes: `ValueError` (`resistance must be positive and
  finite`, etc.). `dimensional.Quantity` independently rejects non-finite,
  `bool` and non-real magnitudes.
- Tolerance: finite fraction in `[0, 1)`; `bool` and non-numeric values are
  `TypeError`; out-of-range/non-finite values are `ValueError`.
- Optional ratings (`rated_voltage`, `rated_power`, `max_reverse_voltage`,
  `max_forward_current`): absent remains `None`; present values are positive and
  finite.

Consumer/factory probes mirror the normative signatures:

```python
def rc_lowpass_design(
    resistor: ResistorSpec, capacitor: NonPolarizedCapacitorDef
) -> FilterParts: ...
def rlc_lowpass_design(
    resistor: ResistorSpec, inductor: InductorSpec,
    capacitor: NonPolarizedCapacitorDef
) -> RlcParts: ...
def half_wave_reservoir(reservoir: PolarizedCapacitorDef) -> PolarizedCapacitor: ...
def npn_stage(transistor: NPNTransistorSpec) -> NPNTransistor: ...
def pnp_stage(transistor: PNPTransistorSpec) -> PNPTransistor: ...
def timer555_astable_parts(
    timer: Timer555Def, ra: ResistorSpec, rb: ResistorSpec,
    timing_cap: PolarizedCapacitorDef, control_cap: NonPolarizedCapacitorDef
) -> AstableParts: ...
def nominal_parallel_capacitance(c1: Capacitor, c2: Capacitor) -> Capacitance: ...
```

Exact and structural consumers:

```python
def requires_resistor(r: Resistor) -> ResistorSpec: ...
def requires_capacitor(c: Capacitor) -> CapacitorSpec: ...
def requires_polarized(c: PolarizedCapacitor) -> PolarizedPorts: ...
def requires_nonpolarized(c: NonPolarizedCapacitor) -> NonPolarizedPorts: ...
def requires_nonpolarized_interface(c: Connectable[NonPolarizedPorts]) -> NonPolarizedPorts: ...
def requires_polarized_interface(c: Connectable[PolarizedPorts]) -> PolarizedPorts: ...
def requires_two_terminals(c: Connectable[TwoTerminalPorts]) -> tuple[Port, Port]: ...
def requires_two_terminal_resistive[D: HasResistance](
    component: Reified[D, TwoTerminalPorts]
) -> Resistance: ...
def requires_electrolytic[P: TwoTerminalPorts](
    capacitor: Reified[ElectrolyticCapacitorSpec, P]
) -> ElectrolyticCapacitorSpec: ...
def requires_bjt(t: BJT) -> BJTSpec: ...
def requires_npn(t: NPNTransistor) -> NPNTransistorSpec: ...
def requires_pnp(t: PNPTransistor) -> PNPTransistorSpec: ...
def requires_ideal_opamp(d: Definition[IdealOpAmp]) -> None: ...
def requires_opamp(d: OpAmpDef) -> None: ...
def requires_ideal_comparator(d: Definition[IdealComparator]) -> None: ...
def requires_comparator(d: ComparatorDef) -> None: ...
def requires_timer555(d: Timer555Def) -> None: ...
```

`accept_non_polarized` / `accept_polarized` instantiate the definition and then
re-check runtime definition/interface pairing. The `rc`/`rlc`/reservoir/astable
factories route through those guarded acceptance helpers.

## 3. Assignability matrix

### 3.1 Occurrences and interface consumers

Legend: Y = statically accepted, N = rejected by all six checkers.
`TT` = `Connectable[TwoTerminalPorts]`; `NP` = `Connectable[NonPolarizedPorts]`;
`P` = `Connectable[PolarizedPorts]`. `requires_electrolytic` is shown separately
because its D parameter is `ElectrolyticCapacitorSpec`.

| Concrete occurrence alias | D | Nominal P | `TT` | `NP` | `P` | `requires_resistor` | `requires_capacitor` | `requires_polarized` | `requires_nonpolarized` | `requires_electrolytic` |
|---|---|---|---|---|---|---|---|---|---|---|
| `Resistor` | `ResistorSpec` | `NonPolarizedPorts` | Y | Y | N | Y | N | N | N | N |
| `Inductor` | `InductorSpec` | `NonPolarizedPorts` | Y | Y | N | N | N | N | N | N |
| `CeramicCapacitor` | `CeramicCapacitorSpec` | `NonPolarizedPorts` | Y | Y | N | N | Y | N | Y | N |
| `FilmCapacitor` | `FilmCapacitorSpec` | `NonPolarizedPorts` | Y | Y | N | N | Y | N | Y | N |
| `PolarizedElectrolyticCapacitor` | `PolarizedElectrolyticCapacitorSpec` | `PolarizedPorts` | Y | N | Y | N | Y | Y | N | Y |
| `BipolarElectrolyticCapacitor` | `BipolarElectrolyticCapacitorSpec` | `NonPolarizedPorts` | Y | Y | N | N | Y | N | Y | Y |
| `Diode` | `DiodeSpec` | `DiodePorts` | Y | N | N | N | N | N | N | N |
| `NPNTransistor` / `PNPTransistor` / `BJT` | corresponding spec | `BJTPorts` | N | N | N | N | N | N | N | N |
| `IdealOpAmp` / `PhysicalOpAmp` / `CompositeOpAmp` | corresponding spec | `OpAmpPorts` | N | N | N | N | N | N | N | N |
| `IdealComparator` / `PhysicalComparator` / `CompositeComparator` | corresponding spec | `ComparatorPorts` | N | N | N | N | N | N | N | N |
| `NE555` / `FunctionalTimer555` | `NE555Spec` / `NE555Functional` | `Timer555Ports` | N | N | N | N | N | N | N | N |

Exact capacitor consumers require both the nominal capacitor specification
family and the interface: `requires_nonpolarized` accepts ceramic/film/bipolar
but rejects resistor, inductor, diode and polarized; `requires_polarized`
accepts polarized but rejects ceramic, film, bipolar, resistor, inductor and
diode. The separate structural consumers `requires_nonpolarized_interface` and
`requires_polarized_interface` check only `Connectable[P]` and therefore accept
resistor/inductor/ceramic/film/bipolar or polarized respectively.

`requires_two_terminal_resistive` accepts `Resistor` (and any `Reified[D,
TwoTerminalPorts]` where `D: HasResistance`) and rejects ceramic/film/polarized/
bipolar capacitors and diodes; `reject_inconsistent_resistor_pair_for_resistive`
shows a `Reified[ResistorSpec, BJTPorts]` annotated value is rejected.

### 3.2 Definitions and exact/interface consumers

| Definition | `NonPolarizedCapacitorDef` | `PolarizedCapacitorDef` | `Definition[IdealOpAmp]` | `OpAmpDef` | `Definition[IdealComparator]` | `ComparatorDef` | `Timer555Def` |
|---|---|---|---|---|---|---|---|
| `CeramicCapacitorSpec` | Y | N | N | N | N | N | N |
| `FilmCapacitorSpec` | Y | N | N | N | N | N | N |
| `BipolarElectrolyticCapacitorSpec` | Y | N | N | N | N | N | N |
| `PolarizedElectrolyticCapacitorSpec` | N | Y | N | N | N | N | N |
| `CapacitorSpec` / `ElectrolyticCapacitorSpec` (no `instantiate`) | N | N | N | N | N | N | N |
| Occurrence (`Reified[...]`, no `instantiate`) | N | N | N | N | N | N | N |
| `IdealOpAmpSpec` | N | N | Y | Y | N | N | N |
| `OpAmpSpec` | N | N | N | Y | N | N | N |
| `CompositeOpAmpSpec` | N | N | N | Y | N | N | N |
| `IdealComparatorSpec` | N | N | N | N | Y | Y | N |
| `ComparatorSpec` | N | N | N | N | N | Y | N |
| `CompositeComparatorSpec` | N | N | N | N | N | Y | N |
| `NE555Spec` | N | N | N | N | N | N | Y |
| `NE555Functional` | N | N | N | N | N | N | Y |

Broad alias covariance (all accepted): `CeramicCapacitor`, `FilmCapacitor` and
`BipolarElectrolyticCapacitor` -> `NonPolarizedCapacitor` -> `Capacitor`;
`PolarizedElectrolyticCapacitor` -> `PolarizedCapacitor` -> `Capacitor`;
`NPNTransistor`/`PNPTransistor` -> `BJT`. Exact consumers reject the reverse
directions (e.g., `Capacitor`/`NonPolarizedCapacitor` -> `CeramicCapacitor` is
not claimed; similarly `BJT` -> `NPNTransistor` is rejected).

`requires_electrolytic[P: TwoTerminalPorts]` accepts `PolarizedPorts` and
`NonPolarizedPorts` through the structural `terminals` property; it rejects
ceramic, film and resistor definitions through the D parameter. Its fixed
return type `ElectrolyticCapacitorSpec` deliberately forgets P; a consumer that
must preserve P or the occurrence can use a generic wrapper.

## 4. Positive static experiments

All positive files have no `# expect-error` markers and pass all six tools.

| File | Claims exercised |
|---|---|
| `cases/positive.py` | Extended combined smoke matrix: concrete aliases, covariance, `requires_electrolytic`, two-terminal consumers, `assert_type` checks |
| `cases/positive_capacitors.py` | All capacitor variants' `.definition`, `.ports`, common fields; `Capacitor`/`NonPolarizedCapacitor`/`PolarizedCapacitor` covariance; `rc`/`rlc` factories; ceramic/film/bipolar acceptance; polarized acceptance; nominal parallel sum; `assert_type` |
| `cases/positive_structural.py` | `requires_two_terminals` accepts resistor, inductor, ceramic, film, polarized, bipolar, diode; nominal nonpolarized/polarized interface consumers; `requires_two_terminal_resistive`; direct `Connectable[TwoTerminalPorts]` consumer |
| `cases/positive_active.py` | NPN/PNP -> `BJT` covariance; `npn_stage`/`pnp_stage`; ideal/physical/composite op-amp and comparator definitions; generic `OpAmpDef`/`ComparatorDef`; `NE555Spec`/`NE555Functional`; §14.12 astable substitution with ceramic/film/bipolar control caps; port inference |
| `cases/positive_dimensions.py` | Real `Resistance`, `Capacitance`, `Inductance`, `Voltage`, `Power`, `Current` annotations; arithmetic inference; constructor positional/keyword forms across components |
| `cases/positive_dataclass_extension.py` | A subclass adding a required keyword-only field (`field(kw_only=True)`) while preserving base positional forms |
| `cases/positive_alias_limits.py` | Static limits: `Reified[ResistorSpec, BJTPorts]` and `Reified[ResistorSpec, PolarizedPorts]` are expressible; the latter is accepted by `requires_two_terminals`; a mismatch construction expression is statically accepted (runtime rejects it); generic `Definition[I]` inference |

Notable static findings:

- `assert_type` on aliases works when the expression has the declared alias
  type (e.g., `ceramic_spec.instantiate("C1")` -> `CeramicCapacitor`).
- Pyright 1.1.414 and ty 1.5.0 **narrow annotated locals and tuple elements to
  assigned concrete types**, so `broad: tuple[Capacitor, ...] = (ceramic, ...);
  assert_type(broad[0], Capacitor)` fails in those tools with the concrete
  `Reified[CeramicCapacitorSpec, NonPolarizedPorts]`, while mypy accepts the
  annotation. Passing the values to functions declared over the broad alias
  (e.g., `common_capacitor_fields(c: Capacitor)`) makes all six tools agree on
  the declared view and proves assignability without fighting narrowing.
- Pyright strict reports unused imports as errors. Every positive fixture keeps
  all imports consumed.

## 5. Negative static experiments

Each independently rejected expression is on one line with `# expect-error` at
the actual offending source line. There are **116 marked lines** across six
files; no `type: ignore`, `cast`, `Any`, or assertion is used. Files:

| File | Marked lines | Rejections |
|---|---:|---|
| `cases/negative_capacitors.py` | 35 | Polarized into RC/RLC/`NonPolarizedCapacitorDef`; ceramic/film/bipolar into polarized reservoir/factory; exact `requires_nonpolarized`/`requires_polarized` rejects resistor, inductor, polarized/bipolar and diode; cross-assignment of `PolarizedCapacitor`/`NonPolarizedCapacitor`; wrong nominal interfaces; resistor vs capacitor; non-electrolytic vs `requires_electrolytic`; base specs without hooks; occurrences used as definitions; spec vs occurrence confusion |
| `cases/negative_structural.py` | 17 | BJT/op-amp/comparator/timer and specifications rejected by `requires_two_terminals`; capacitor/diode for `requires_two_terminal_resistive`; inconsistent pair for resistive consumer; polarized/BJT for nominal nonpolarized; film/resistor/inductor/diode for nominal polarized |
| `cases/negative_active.py` | 28 | NPN vs PNP (specs and occurrences); generic `BJT` -> NPN; resistor -> BJT; ideal vs physical/physical vs ideal aliases; physical/composite op-amp or comparator rejected by `Definition[Ideal...]`; op-amp vs comparator vs timer consumer mismatches; occurrences as definitions; ceramic/polarized astable capacitor slots; op-amp/comparator definition slots |
| `cases/negative_dimensions.py` | 22 | `ResistorSpec(5*V)`, bare float, inductance as resistance; wrong inductance/capacitance/voltage inputs to all capacitor/inductor spec kinds; wrong rated voltage/power/tolerance/current; factory wrong inputs; mixed `Voltage + Resistance`; voltage as astable timing capacitor |
| `cases/negative_aliases.py` | 13 | Alias called as constructor (`Resistor()`, `CeramicCapacitor()`); alias used in `isinstance`; spec <-> occurrence assignment; `Reified[ResistorSpec, BJTPorts]`/`Reified[ResistorSpec, PolarizedPorts]` not assignable to exact `Resistor`; inconsistent pair not assignable to `Capacitor`; inductor <-> resistor exact consumers (identical P, distinct D) |
| `cases/negative_dataclass_order.py` | 1 | Required subclass field `material: str` after base optional fields |

### 5.1 Diagnostic reasons inspected (not only locations)

Representative diagnostic codes and reasons from the final `checkers.json`:

| Rejection pattern | Mypy 2.4.1 | Pyright 1.1.414 / basedpyright 1.40.2 | ty 1.5.0 | Pyrefly 1.5.3 | Zuban 0.11.2 |
|---|---|---|---|---|---|
| Polarized definition into `rc_lowpass_design` (`negative_capacitors.py:41`) | `arg-type`: expected `Definition[Reified[CapacitorSpec, NonPolarizedPorts]]` | `reportArgumentType`: incompatible with `NonPolarizedCapacitorDef` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `requires_resistor(inductor)` — identical P, distinct D (`negative_aliases.py:73`) | `arg-type`: expected `Reified[ResistorSpec, NonPolarizedPorts]` | `reportArgumentType`: covariant `D_co` `InductorSpec` not subtype of `ResistorSpec` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `requires_nonpolarized(inductor)` — identical P, D not capacitor (`negative_capacitors.py:49`) | `arg-type`: expected `Reified[CapacitorSpec, NonPolarizedPorts]` | `reportArgumentType`: `Inductor` not assignable to `NonPolarizedCapacitor` (covariant D) | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `npn_stage(pnp)` / `requires_npn(pnp)` (`negative_active.py:41,49`) | `arg-type`: expected NPN spec/occurrence | `reportArgumentType`: covariance detail on `D_co` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `requires_ideal_opamp(OpAmpSpec("OPA197"))` (`negative_active.py:87`) | `arg-type`: incompatible type `OpAmpSpec`; expected `Definition[Reified[IdealOpAmpSpec, OpAmpPorts]]` | `reportArgumentType`: protocol `instantiate` returns `PhysicalOpAmp`, not `IdealOpAmp` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `requires_comparator(IdealOpAmpSpec())` (`negative_active.py:109`) | `arg-type`: expected `Definition[Connectable[ComparatorPorts]]` | `reportArgumentType`: `IdealOpAmp` not assignable to `Connectable[ComparatorPorts]` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `requires_two_terminal_resistive(ceramic)` (`negative_structural.py:55`) | `type-var`: `D` cannot be `CeramicCapacitorSpec` | `reportArgumentType`: `CeramicCapacitorSpec` incompatible with bound `HasResistance` (no `resistance`) | `invalid-argument-type` | `bad-specialization`: not assignable to bound `HasResistance` | `type-var` |
| `requires_two_terminals(npn)` (`negative_structural.py:27`) | `arg-type`: `Reified[NPNTransistorSpec, BJTPorts]` not `Connectable[TwoTerminalPorts]` | `reportArgumentType`: `BJTPorts` lacks `terminals` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `ResistorSpec(5*V)` (`negative_dimensions.py:20`) | `arg-type`: `Voltage` vs `Resistance` | `reportArgumentType`: `Voltage` not assignable to `Resistance` | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| `ResistorSpec(5*V + 10*Ohm)` (`negative_dimensions.py:100`) | `operator` unsupported `+` plus `arg-type` on the same line | `reportOperatorIssue` plus `reportUnknownArgumentType` on the same line | `unsupported-operator` | `unsupported-operation` plus `bad-argument-type` | `operator` plus `arg-type` on the same line |
| `Resistor()` alias call (`negative_aliases.py:19`) | `operator`: `"TypeAliasType" not callable` | `reportCallIssue`: object of type `TypeAliasType` not callable | `not-callable` | `not-callable` | `operator` |
| `isinstance(ceramic, CeramicCapacitor)` (`negative_aliases.py:27`) | `misc` parameterized generics + `arg-type` `_ClassInfo` on same line | `reportArgumentType`: `TypeAliasType` not `_ClassInfo` | `invalid-argument-type` | `invalid-argument` | `arg-type` |
| `accept_non_polarized(CapacitorSpec(...))` (`negative_capacitors.py:181`) | `arg-type`: incompatible with `NonPolarizedCapacitorDef` | `reportArgumentType`: protocol `instantiate` is not present | `invalid-argument-type` | `bad-argument-type` | `arg-type` |
| Required subclass field after defaults (`negative_dataclass_order.py:10`) | `misc`: attributes without default cannot follow attributes with one | `reportGeneralTypeIssues`: fields without defaults cannot appear after fields with defaults | `invalid-dataclass-field-order` | `bad-class-definition` | `misc` |

Diagnostic counts over the 116 expected lines (multiple diagnostics on one line
explain counts above 116):

| Tool | Total diagnostics | Codes |
|---|---:|---|
| mypy 2.4.1 | 119 | 90 `arg-type`, 20 `return-value`, 3 `type-var`, 3 `operator`, 3 `misc` |
| Pyright 1.1.414 | 117 | 92 `reportArgumentType`, 20 `reportReturnType`, 2 `reportCallIssue`, 1 `reportGeneralTypeIssues`, 1 `reportOperatorIssue`, 1 `reportUnknownArgumentType` |
| ty 1.5.0 | 116 | 92 `invalid-argument-type`, 20 `invalid-explicit-return`, 2 `not-callable`, 1 `invalid-dataclass-field-order`, 1 `unsupported-operator` |
| basedpyright 1.40.2 | 117 | same code breakdown as Pyright |
| Pyrefly 1.5.3 | 117 | 88 `bad-argument-type`, 20 `bad-return`, 3 `bad-specialization`, 2 `not-callable`, 2 `invalid-argument`, 1 `bad-class-definition`, 1 `unsupported-operation` |
| Zuban 0.11.2 | 117 | 90 `arg-type`, 20 `return-value`, 3 `operator`, 3 `type-var`, 1 `misc` |

Extra same-line diagnostics: mypy emits two diagnostics at
`negative_aliases.py:27` and `:31` (`misc` + `arg-type`) and at
`negative_dimensions.py:100` (`operator` + `arg-type`); Pyright/basedpyright/
Pyrefly/Zuban emit two at `negative_dimensions.py:100`; ty emits one per marked
line. Every extra diagnostic is on an already-marked line and states the same
intended cause. No unexpected error line appeared.

## 6. Six-checker gate

### 6.1 Commands

Final gate (run from `/home/calsaverini/src/spicelabs`):

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T04-components-quantities \
uv run python docs/experiments/run_checkers.py \
  docs/experiments/T04-components-quantities/cases/*.py \
  --json docs/experiments/T04-components-quantities/results/checkers.json
```

Support-module check (optional, all six tools independently clean on the model):

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T04-components-quantities \
uv run python docs/experiments/run_checkers.py \
  docs/experiments/T04-components-quantities/prototype.py \
  --json docs/experiments/T04-components-quantities/results/prototype-checkers.json
```

### 6.2 Versions

Python `3.14.10`; mypy `2.4.1 (compiled: yes)`; Pyright `1.1.414`; ty `1.5.0`;
basedpyright `1.40.2` (based on Pyright 1.1.414); Pyrefly `1.5.3`; Zuban
`0.11.2`. Raw version output: `results/versions.txt`.

### 6.3 Results

Required tools are mypy and Pyright; the other four are informational. **Both
required checkers passed the runner's location-and-marker equality gate.** All
four informational checkers also passed. Checker processes exit `1` because the
116 rejected fixture lines intentionally emit diagnostics; the runner's
`passed` flag is `true` for every tool because expected and actual line sets
(116 marked lines per tool) are exactly equal for every file.
`results/checkers.txt` records the console summary; `results/checkers.json`
retains raw per-tool output and commands.

| Tool | Version | Gate | Runner result | Exit code | Expected lines | Actual lines | Per-file equality |
|---|---|---|---|---|---:|---:|---|
| mypy | 2.4.1 | **required** | **PASS** | 1 | 116 | 116 | all 13 files equal |
| Pyright | 1.1.414 | **required** | **PASS** | 1 | 116 | 116 | all 13 files equal |
| ty | 1.5.0 | informational | PASS | 1 | 116 | 116 | all 13 files equal |
| basedpyright | 1.40.2 | informational | PASS | 1 | 116 | 116 | all 13 files equal |
| Pyrefly | 1.5.3 | informational | PASS | 1 | 116 | 116 | all 13 files equal |
| Zuban | 0.11.2 | informational | PASS | 1 | 116 | 116 | all 13 files equal |

Prototype-only run: all six tools PASS, process exit `0`
(`results/prototype-checkers.json` / `.txt`).

Harness/config note: after the shared runner was fixed to preserve caller
`PYTHONPATH` and set `MYPYPATH`, and after the blanket
`reportMissingTypeStubs` suppression was removed from
`docs/experiments/pyrightconfig.json`, Pyright strict still required an inline
typing marker for the task-local module imported from the task directory. A
zero-byte `py.typed` was added inside this T04 directory (no harness/config
edit). With it, `from prototype import ...` resolves cleanly in all six tools.
The exact documented command above therefore works unchanged.
The final gate was re-run after the shared runner's boundary-aware diagnostic
extraction fix (so basenames such as `positive_*.py` cannot inherit errors from
`negative_*.py`); results remained identical and `results/checkers.json` is the
single consistent final run.

## 7. Runtime results

Command:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T04-components-quantities \
uv run python docs/experiments/T04-components-quantities/runtime_probe.py
```

Output (`results/runtime.txt`):

```text
runtime: all 339 assertions passed across 6 probe groups
```

The probe uses assertions with independently computed expected values and
intentionally calls statically invalid constructors on untyped runtime paths to
exercise validation. It is not passed to the static checker gate.

### 7.1 Real dimensional behavior

Passing observations (values from `dimensional`):

- `10 * kOhm == Resistance(10_000.0) == 10_000 * Ohm`, and `isinstance(10*kOhm,
  Resistance)` is true while `isinstance(10*kOhm, Voltage)` is false.
- `5 * V / (10 * kOhm)` is `Current` 0.5 mA; `10 * kOhm * 100 * nF` is `Time`
  1 ms; `5 * V * 200 * mA` is `Power` 1 W; `100 * nF + 100 * nF` is
  `Capacitance` 200 nF.
- `Resistance(10) + Voltage(5)` and `10 * kOhm + 10 * nF` raise `DimensionError`
  with `Incompatible quantities: Resistance and Voltage/Capacitance`.
- `Resistance(True)` and `Resistance("10")` raise `TypeError` (magnitude must be
  a real scalar); `Resistance(float("nan"))` and `Resistance(float("inf"))`
  raise `ValueError` (magnitude must be finite).
- Cross-dimension multiplication/division is not an error: it is dimensional
  algebra. `5 * V / (10 * nF)` yields a derived `Quantity` with value `5e8`.
  "Invalid dimensional input" in this experiment means incompatible add/sub or
  a quantity supplied to a typed component slot.
- Unit scaling uses binary floats: `100 * nF` is
  `1.0000000000000001e-07`, while `Capacitance(1e-7)` is `1e-07`;
  `10 * uF` is `9.999999999999999e-06` versus `1e-05`; `100*nF + 100*nF`
  is `2.0000000000000002e-07` versus `2e-07`. The probe therefore uses
  `Quantity.is_close` for scaled expected values (or expressions built from the
  same unit constants), not `==` against decimal literals. `10 * mH ==
  Inductance(1e-2)` happens to be exact, but that is not assumed generally.

Component validation evidence:

- Constructing valid specs preserves exact fields and unknown optional ratings
  remain `None` (`DiodeSpec().max_reverse_voltage is None`, etc.).
- `ResistorSpec(5 * V)`, `ResistorSpec(5.0)`, `InductorSpec(10 * nF)`,
  `InductorSpec(5 * V)`, `CeramicCapacitorSpec(10 * kOhm)`,
  `FilmCapacitorSpec(10 * uH)`, `PolarizedElectrolyticCapacitorSpec(5 * V)`,
  `CeramicCapacitorSpec(100*nF, rated_voltage=5*Ohm)`,
  `ResistorSpec(10*kOhm, rated_power=5*V)`, diode rating swaps and
  `tolerance=5*V` all raise `TypeError` with parameter-specific messages.
- `Resistance(0)`/`Resistance(-1)`/`Inductance(0)`/`Capacitance(0)`/negative
  capacitance, zero rated voltage/power, negative diode voltage and zero diode
  current raise `ValueError` (`... must be positive and finite`).
- `tolerance=0.0` and `0.999` accepted; `-0.01`, `1.0`, `1.5`, `nan`, `inf`
  raise `ValueError`; `True` and `"5%"` raise `TypeError`.

### 7.2 Capacitor matrix and covariance runtime guarantees

- All four concrete capacitor defs instantiate distinct occurrences; each keeps
  the exact definition object (`occurrence.definition is spec`) and concrete
  subclass (`CeramicCapacitorSpec`, `FilmCapacitorSpec`,
  `PolarizedElectrolyticCapacitorSpec`, `BipolarElectrolyticCapacitorSpec`),
  while the nominal ports are exactly `NonPolarizedPorts` except polarized's
  `PolarizedPorts`.
- Common capacitance access is typed and runtime-correct for every variant.
  `NonPolarizedPorts.terminals` returns `(a, b)`; `PolarizedPorts.terminals`
  returns `(positive, negative)`; `DiodePorts.terminals` returns
  `(anode, cathode)`. All are structurally `TwoTerminalPorts`, but nominal
  `isinstance` checks distinguish them (`PolarizedPorts` is not
  `NonPolarizedPorts`, and vice versa).
- `accept_non_polarized` preserves the original definition object for ceramic,
  film and bipolar; `accept_polarized` preserves polarized. Cross calls raise
  `TypeError` (`factory requires a non-polarized/polarized capacitor
  definition`), including through `rc_lowpass_design`, `rlc_lowpass_design` and
  `half_wave_reservoir`. A forged duck-typed definition returning a valid
  resistor occurrence is rejected by the factory's runtime definition guard.
- `rc_lowpass_design`/`rlc_lowpass_design` preserve concrete definitions and
  compute nominal values only: 10 kOhm × 100 nF is a 1 ms time constant.
- `nominal_parallel_capacitance(ceramic, polarized)` gives 10.1 µF and
  `nominal_parallel_capacitance(film, bipolar)` gives 11 µF. This is nominal
  arithmetic, not wiring guidance or electrical equivalence; orientation is
  still carried by the runtime ports objects.
- Broad-covariance runtime guarantee: upcasting to `Capacitor` or
  `NonPolarizedCapacitor` changes only the static view. The runtime occurrence,
  definition object, concrete definition class and ports object are unchanged;
  no field is sliced/copied. Frozen fields prevent replacing definition/ports.
  If code truly needs a narrower type, it must check `occurrence.definition`
  against a specification type or use an explicit domain contract; aliases are
  not runtime classes and `isinstance(occurrence, CeramicCapacitor)` raises
  `TypeError` (§7.4).
- Direct `Reified` construction enforces declared pairing:
  - ceramic spec + `BJTPorts` -> `TypeError` ("requires NonPolarizedPorts")
  - polarized spec + `NonPolarizedPorts` -> `TypeError` ("requires PolarizedPorts")
  - resistor spec + `PolarizedPorts` -> `TypeError` ("requires NonPolarizedPorts")
  - `ElectrolyticCapacitorSpec`/`CapacitorSpec` base + `NonPolarizedPorts` ->
    `TypeError` ("has no declared occurrence interface")
  - ideal op-amp spec + `ComparatorPorts` -> `TypeError`
  - `NE555Functional` + `ComparatorPorts` -> `TypeError`
  - `CompositeComparatorSpec` + `OpAmpPorts` -> `TypeError`
  - `NPNTransistorSpec` + `NonPolarizedPorts` -> `TypeError`
  A matching direct pair is constructible; see limitations.

### 7.3 Active component substitutions

- `npn_stage`/`pnp_stage` return concrete `NPNTransistorSpec`/`PNPTransistorSpec`
  definitions; generic `BJTSpec().instantiate` produces a `BJT` whose
  definition class is `BJTSpec`, not NPN/PNP. All expose `BJTPorts`; BJT is not
  structurally two-terminal. `requires_bjt`/`requires_npn`/`requires_pnp` return
  the matching definitions.
- Op-amp definitions: ideal, physical (`OpAmpSpec("OPA197")`) and composite
  stand-in all instantiate to `OpAmpPorts` and are accepted by `OpAmpDef`
  consumers; only the ideal definition is accepted by
  `Definition[IdealOpAmp]`. The composite definition is runtime-distinct (not
  an `IdealOpAmpSpec`).
- Comparator definitions behave analogously with `ComparatorPorts`; physical
  and composite definitions are distinct from `IdealComparatorSpec`.
- Timers: `NE555Spec` (default part `"NE555"`, explicit part preserved) and
  `NE555Functional` both instantiate to `Timer555Ports` with the eight ordered
  fields; both satisfy `Timer555Def`. Their definitions and endpoint objects are
  distinct; no equivalence of behavior is asserted.
- `timer555_astable_parts` accepts both timer definitions and ceramic, film or
  bipolar control capacitors, preserves concrete timing/control definitions and
  returns `AstableParts` with concrete occurrences. Timing cap remains
  polarized; control caps preserve their concrete subtype. `opamp_ports`,
  `comparator_ports`, `timer555_ports` return the declared nominal interfaces
  after definition erasure.
- `instantiate_definition` preserves concrete occurrence outcomes through
  `Definition[I]` for capacitors and timers.

### 7.4 Aliases versus runtime discrimination

- Every tested alias is a `typing.TypeAliasType`; calling one raises
  `TypeError` (`'typing.TypeAliasType' object is not callable`) and using one as
  the second argument to `isinstance` raises `TypeError`
  (`isinstance() arg 2 must be a type, a tuple of types, or a union`).
- Runtime discrimination therefore uses the occurrence's `.definition` object
  or explicit domain contracts, e.g. `isinstance(occurrence.definition,
  CeramicCapacitorSpec)` and `isinstance(occurrence.ports, PolarizedPorts)`;
  `isinstance(occurrence, Reified)` identifies occurrences.
- The runtime preserves polarity/interface identity: `PolarizedPorts` and
  `NonPolarizedPorts` remain distinct nominal classes even though both satisfy
  `TwoTerminalPorts`.

### 7.5 Dataclass inheritance and constructor compatibility

- `CeramicCapacitorSpec.__bases__ == (CapacitorSpec,)`;
  `CeramicCapacitorSpec.__post_init__ is CapacitorSpec.__post_init__`, so
  inherited validation runs for ceramic/film/polarized/bipolar (verified with
  wrong type, zero/negative capacitance and wrong rating).
- Field order is `capacitance`, `rated_voltage=None`, `tolerance=None`,
  `dielectric=None`. All positional and keyword forms used by the spec
  (`CeramicCapacitorSpec(100*nF)`,
  `CeramicCapacitorSpec(100*nF, 50*V, 0.1, "X7R")`,
  `CeramicCapacitorSpec(100*nF, rated_voltage=50*V)`) construct correctly.
- Adding a **required** subclass field (`material: str`) after base defaults
  raises at class-definition time:
  `TypeError: non-default argument 'material' follows default argument
  'tolerance'`. All six static tools also flag the field declaration (see
  `negative_dataclass_order.py`).
- Minimal workaround: declare only the required subclass field keyword-only
  (`material: str = field(kw_only=True)`); it constructs with `material=...`
  and rejects positional construction. A blanket `@dataclass(kw_only=True)` on
  the base also permits required subclass fields, but rejects the spec's
  positional `CeramicCapacitorSpec(100*nF)` form.
- Recommendation: keep the current field order and add only optional
  subclass-specific fields (as `CeramicCapacitorSpec.dielectric` does). If a
  future concrete variant needs a required subclass field, mark that field
  `kw_only=True` rather than making the base keyword-only; callers should use
  keywords for optional ratings regardless.

## 8. Independent conclusions and recommended declarations

1. **The capacitor inheritance/interface design works under all six tools.**
   The key is keeping technology/spec variants (`Ceramic`, `Film`, `Polarized
   Electrolytic`, `Bipolar Electrolytic`) as concrete definitions with explicit
   instantiate hooks and nominal interfaces, while `CapacitorSpec` and
   `ElectrolyticCapacitorSpec` remain non-instantiable metadata/family bases.
   `requires_electrolytic[P: TwoTerminalPorts]` works with a structural P bound
   and rejects non-electrolytic definitions through D.
2. **Identical P does not make distinct specification arguments acceptable to
   exact consumers.** Covariance safely upcasts concrete D/P pairs to common
   aliases (`CeramicCapacitor -> NonPolarizedCapacitor -> Capacitor`,
   `NPNTransistor/PNPTransistor -> BJT`) and to generic definition interfaces
   (`OpAmpDef`, `ComparatorDef`, `Timer555Def`), but exact aliases/consumers
   reject the reverse directions and reject same-P/different-D pairs
   (resistor vs inductor, NPN vs PNP, ideal vs physical/composite op-amp or
   comparator). The exact capacitor consumers `requires_nonpolarized` and
   `requires_polarized` additionally reject resistor/inductor/diode despite
   those occurrences matching `NonPolarizedPorts` or `TwoTerminalPorts`; the
   separate structural `requires_nonpolarized_interface` /
   `requires_polarized_interface` consumers check only the nominal interface.
3. **Definition/interface substitution works at the type level for active
   composite stand-ins.** `Definition[IdealOpAmp]`/`Definition[IdealComparator]`
   remain exact; `OpAmpDef`/`ComparatorDef`/`Timer555Def` accept physical and
   composite definitions; both IC and functional timers satisfy §14.12's input
   contract. This demonstrates interface interchangeability only; behavioral or
   electrical equivalence is not established and still requires separate
   evidence.
4. **Real `dimensional` types give precise static and runtime protection.**
   Constructor annotations reject voltage-for-resistance, resistance-for-
   capacitance, etc. under every checker; `__post_init__` validation rejects
   wrong quantity types and non-positive magnitudes on untyped runtime paths;
   `dimensional` itself rejects non-finite/bool/string magnitudes and
   incompatible addition/subtraction. Numeric comparison must respect float
   unit scaling (`is_close` or same-unit expressions).
5. **Dataclass ordering is compatible for the current hierarchy, but required
   subclass fields need keyword-only handling.** Do not switch the base to
   blanket `kw_only=True` (it would break documented positional
   `CeramicCapacitorSpec(100*nF)` calls). If required subclass fields are
   introduced, use `field(kw_only=True)` on that field; all six tools catch
   invalid required-after-default ordering statically, and runtime class
   creation raises `TypeError`.
6. **Aliases are annotations, not constructors or runtime classes.** Static
   tools reject alias calls and alias `isinstance`; runtime raises
   `TypeError`; discrimination must use `occurrence.definition` or explicit
   contracts. Arbitrary inconsistent `Reified[D, P]` type expressions are
   statically expressible and may satisfy structural consumers when P happens
   to match (e.g., `Reified[ResistorSpec, PolarizedPorts]` in
   `requires_two_terminals`); this is a Python typing limitation, not a trusted
   occurrence. The trusted construction hook/pairing validation must reject
   mismatched pairs at runtime (demonstrated).
7. **Checker differences observed and handled.** Pyright/ty narrow annotated
   locals/tuples, unlike mypy; typed consumer functions were used to observe
   declared widening. Pyright strict required `py.typed` for the task-local
   module after the shared config relaxed `reportMissingTypeStubs`. Diagnostic
   *codes* differ across tools but the inspected reasons agree for every
   category (specialization mismatch, missing protocol member/hook, structural
   bound failure, operator error, alias non-callability, dataclass ordering).

Recommended public declarations are those in §2: covariance-annotated
`Reified[D, P]`, `Definition[I]`, `Connectable[P]`; nominal frozen slotted
interface dataclasses; concrete technology/variant specs with explicit
`instantiate`; explicit nominal aliases (`PolarizedCapacitor` vs
`NonPolarizedCapacitor`); `NonPolarizedCapacitorDef`/`PolarizedCapacitorDef`;
generic exact consumers over `Reified`/`Definition`; and
`requires_electrolytic[P: TwoTerminalPorts]` for the electrolytic family.
For production, pair validation should live in a private trusted construction
hook (not a general public `Reified` constructor), and each concrete definition
should own its declared interface mapping instead of relying on a centralized
`isinstance` registry like this probe's `_declared_port_type`.

## 9. Limitations, compromises, and unresolved questions

1. **Direct `Reified` construction is not gated by a trusted token or scope.**
   Pairing validation rejects mismatched D/P and base specs, but a matching
   pair can be constructed directly (without a definition hook or builder
   scope). Occurrence scope identity, endpoint ownership, equality and paths are
   T01/T07 scope. Production should keep `Reified` private/trusted-construction-
   only.
2. **No static rejection of arbitrary inconsistent `Reified[D, P]` types.**
   `type InconsistentPair = Reified[ResistorSpec, BJTPorts]` and
   `Reified[ResistorSpec, PolarizedPorts]` are legal type expressions. The
   latter is accepted by `requires_two_terminals` because its P structurally
   has `terminals`. Exact aliases reject these pairs, and runtime construction
   rejects them, but a structural consumer over an unsound annotation cannot
   detect the forgery. This matches §15.2's warning not to claim such static
   rejection.
3. **Factories are statically typed as `Definition[...]`; at runtime they
   assume `.instantiate`.** Passing an occurrence where a definition is expected
   is rejected by all checkers; an untyped runtime call currently raises
   `AttributeError` (`'Reified' object has no attribute 'instantiate'`) rather
   than a domain `TypeError`. Production builder/factory code should validate
   the definition hook explicitly if untrusted runtime calls are possible.
4. **Active consumers `requires_ideal_opamp`, `requires_opamp`,
   `requires_ideal_comparator`, `requires_comparator`, `requires_timer555` are
   static constraints only.** Their runtime bodies are no-ops; an untyped call
   would accept an incompatible definition. Runtime safety relies on the
   checker plus validated construction. Adding runtime guards there would be a
   production choice, not required by the spec's static contract.
5. **Composite definitions are interface stand-ins.** `CompositeOpAmpSpec`,
   `CompositeComparatorSpec` and `NE555Functional` do not model internal
   topology or behavior; §14.11/§14.12 substitution requires behavioral
   evidence beyond interface compatibility. No timer logic, comparator
   hysteresis, op-amp model or electrical equivalence was implemented.
6. **Specification validation is deliberately minimal.** Only positive/finite
   magnitudes, tolerance bounds and quantity types are enforced. No derating,
   voltage/power safety across operating conditions, tolerance distributions,
   thermal limits, model provenance or package/pin mapping is claimed.
   `nominal_parallel_capacitance` is an ideal declaration-side calculation, not
   wiring or electrical validation. Empty/whitespace `part` strings are not
   rejected; whether physical part identity must be non-empty is unresolved for
   the current probe.
7. **Component non-finite checks are defense in depth.** `dimensional.Quantity`
   already rejects `nan`/`inf`, `bool` and non-numeric magnitudes, so a valid
   `Quantity` cannot reach a spec's finite/positive checks with non-finite
   magnitude. Spec checks still catch wrong quantity types, zero/negative
   magnitudes and bad tolerance/ratings; non-finite failure is demonstrated at
   the dimensional layer.
8. **`requires_electrolytic` erases P and returns only the base spec.** A
   consumer needing the original occurrence, ports or P should use a generic
   wrapper; the current signature is sufficient for the spec's acceptance
   examples but preserves less than the input.
9. **`BJTSpec` was made constructible as a generic `BJT` per the §9.2 table.**
   If the intended API treats `BJTSpec` as abstract except for NPN/PNP
   subclasses, removing its hook is a small change; the NPN/PNP covariance and
   exact-consumer results are unaffected.
10. **Some reference sections were exercised only through their component
    contracts.** §14.9 (R-2R) uses only `ResistorSpec`; §14.10's diode/flying-
    capacitor/reservoir polarity contract is covered by the capacitor matrix
    and factories; §14.8's lamp (`IncandescentLampSpec`) is outside T04's
    vocabulary and not modelled. No full circuit/topology or simulation logic
    was added.
11. **`SCOPE.md` cites nonexistent §9.3.** The vocabulary was treated as an
    extension of §9.2; the report does not invent a §9.3 requirement.
12. **Floating-point unit scaling is a real numerical caveat.** `100*nF` is not
    bit-equal to `Capacitance(1e-7)`; exact equality against decimal literals
    is unsafe. Runtime checks use `is_close`/same-unit expressions. This is a
    `dimensional` property to preserve, not a component-definition issue.

## 10. Reproduction summary

- Static gate: `results/checkers.json` (exact command in §6.1); console
  `results/checkers.txt`; all six tools PASS, required tools included.
- Model-only check: `results/prototype-checkers.json` / `.txt`; all six PASS.
- Runtime: `results/runtime.txt`; **339 assertions passed**.
- Versions: `results/versions.txt`; Python 3.14.10, mypy 2.4.1, Pyright
  1.1.414, ty 1.5.0, basedpyright 1.40.2, Pyrefly 1.5.3, Zuban 0.11.2.
