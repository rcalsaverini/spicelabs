# T05 — Builder/build inference and reference factory signatures

**Status:** required static gates **mypy 2.4.1** and **Pyright 1.1.414** PASSED on the
final 64-file fixture gate; informational **ty 1.5.0**, **basedpyright 1.40.2**,
**Pyrefly 1.5.3** and **Zuban 0.11.2** also PASSED location matching. The required
tools are reported as PASS by the runner, not merely as zero-exit commands:
all-case runs exit 1 because 57 negative fixtures intentionally contain one
expected error each. A positive-only run exits 0 for all six tools. The runtime
probe passes 54 assertions, and the one positive fixture that calls `build()`
directly executes successfully.

This is a disposable typing proof, not a production implementation. It owns only
`docs/experiments/T05-builder-factories/`.

## 1. Scope and requirement citations

Read and applied:

- `CONSTITUTION.md` (design rules, evidence, boundaries).
- `docs/experiments/README.md` (checker contract, location-sensitive
  `# expect-error`, `assert_type`, no `ignore`/`cast`/`Any`, runtime probes).
- `docs/experiments/T05-builder-factories/SCOPE.md`.
- `docs/circuit-dsl-spec-v0.1.md` §§3, 3.1, 5.1–5.3, 7, 8.1–8.7, 9.1–9.2, 10,
  11, 12, 14.1–14.13, 15.1–15.4 and 16.2 (plus §4.1–4.2, §6 for context).

Boundaries respected:

- Work only in `docs/experiments/T05-builder-factories/`.
- No edits to `circuit/`, `dimensional/`, dependencies, shared harness/config, or
  another task directory.
- No graph algorithms, complete builder validation, interface traversal/reification,
  component domain validation, or variance matrix: those remain with
  T01/T02/T03/T04/T06/T07/T08. This task exercises **builder/build inference and
  all §14 factory signatures**.
- The runtime model is minimal: it executes factory bodies and provides a small
  build-completeness guard; it is not evidence for §15.3 graph conformance.

## 2. Files and prototype declarations

Delivered under `docs/experiments/T05-builder-factories/`:

| Path | Purpose |
|---|---|
| `t05_dsl.py` | Reference public surface, all §14 factories, minimal builder, component specs/aliases, consumer probes. |
| `t05_composites.py` | T05-only shallow `Block[P]` wrappers around abstract primitives for primitive/composite interchangeability tests. |
| `py.typed` | Task-local marker so Pyright 1.1.414 does not report `reportMissingTypeStubs` for `t05_dsl`/`t05_composites` after the shared config removed that suppression. |
| `cases/p01…p07_*.py` | Seven positive inference fixtures. |
| `cases/n01…n57_*.py` | Fifty-seven independent marked negatives (exactly one `# expect-error` per file). |
| `probes/*.py` | Isolated experiments for raw §14.9/§15.1 literal inference, the exact §14.9 factory body, generic widening, erasure boundaries, and union occurrence types. Excluded from the required `cases/*.py` gate. |
| `runtime_probe.py` | Minimal runtime factory/build-completeness probe (also passes all six static tools when checked directly). |
| `results/` | Raw checker JSON/outputs, probe outputs and runtime output (ignored directory). |

### 2.1 Core declarations

The declarations in `t05_dsl.py` follow §§3.1, 8.1–8.3, 10, 14 and 15. Generic
classes/protocols use explicit covariant `TypeVar`s rather than PEP 695
auto-variance; see §6.2.

```python
P_co = TypeVar("P_co", covariant=True)
I_co = TypeVar("I_co", covariant=True)
D_co = TypeVar("D_co", covariant=True)
N_co = TypeVar("N_co", bound=int, covariant=True)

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

type BlockInstance[P] = Reified[Block[P], P]

@dataclass(frozen=True, slots=True)
class Block(Generic[P_co]):
    _ports: P_co
    def instantiate(self, name: str) -> BlockInstance[P_co]: ...

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
    def net(self, name: str, *endpoints: Port) -> Net: ...
    def no_connect(self, endpoint: Port) -> None: ...
    def expose(self, net: Net) -> Port: ...
    def build[P](self, *, ports: P) -> Block[P]: ...
```

`Block` intentionally has no public `.ports`; only `Block.instantiate(...)`
returns a `BlockInstance[P]` that satisfies `Connectable[P]`. The builder's
minimal runtime state is local; `build()` rejects a builder with direct child
ports not assigned by `net()`/`no_connect()` and exposes fresh endpoint identity
on block instantiation (via `deepcopy` with a fresh identity field on `Port`).
Full scope, duplicate, role and foreign-endpoint validation belongs to T07;
full interface traversal/reification belongs to T08.

### 2.2 Interfaces, specs and aliases

`t05_dsl.py` declares every named interface in §5.1, §9.2 and §14:

- Core: `NonPolarizedPorts`, `PolarizedPorts`, `DiodePorts`, `BJTPorts`;
  structural protocols `TwoTerminalPorts`, `PoweredSignalSource`.
- Active/timer: `OpAmpPorts`, `ComparatorPorts`, `Timer555Ports`,
  `TimerLatchPorts`, `BufferPorts`, `ControlledSinkPorts`.
- Reference-circuit: `DividerPorts`, `FilterPorts`, `BridgePorts`,
  `RectifierPorts`, `AmplifierPorts`, `DualSupplyOscillatorPorts`,
  `ChargePumpPorts`, `AstablePorts`, `PassThroughPorts`,
  `VoltageRegulatorPorts`.
- Variable width: `PortVector(Generic[P_co, N_co])` (runtime width/cardinality
  checks) and `DACPorts(Generic[N_co])`; `PortVector[Port, Literal[8]]`,
  `DACPorts[Literal[8]]` and unknown `DACPorts[int]` are asserted in fixtures.

Specifications and aliases follow §9.1–9.2 and §14:

- `ResistorSpec`, `InductorSpec`, `CapacitorSpec`, `CeramicCapacitorSpec`,
  `FilmCapacitorSpec`, `ElectrolyticCapacitorSpec`,
  `PolarizedElectrolyticCapacitorSpec`, `BipolarElectrolyticCapacitorSpec`,
  `DiodeSpec`, `BJTSpec`, `NPNTransistorSpec`, `PNPTransistorSpec`,
  `IdealOpAmpSpec`, `OpAmpSpec`, `IdealComparatorSpec`, `ComparatorSpec`,
  `IncandescentLampSpec`, `NE555Spec`, `TimerLatchSpec`, `OutputBufferSpec`,
  `ControlledSinkSpec`.
- Occurrence aliases: `Resistor`, `Inductor`, `Capacitor`,
  `PolarizedCapacitor`, `NonPolarizedCapacitor`, `CeramicCapacitor`,
  `FilmCapacitor`, `PolarizedElectrolyticCapacitor`,
  `BipolarElectrolyticCapacitor`, `Diode`, `BJT`, `NPNTransistor`,
  `PNPTransistor`, `IdealOpAmp`, `PhysicalOpAmp`, `IdealComparator`,
  `PhysicalComparator`, `IncandescentLamp`, `NE555`, `TimerLatch`,
  `OutputBuffer`, `ControlledSink`.
- Definition aliases: `NonPolarizedCapacitorDef`, `PolarizedCapacitorDef`,
  `OpAmpDef`, `Timer555Def`; T05 additionally declares and tests
  `ComparatorDef`, `TimerLatchDef`, `BufferDef`, `ControlledSinkDef` so the
  replacement contract of §14.11 can be exercised (see §8).
- `IncandescentLampSpec` and `NPNTransistorSpec` expose `instantiate`, matching
  their `Reified[...]` row in §9.2 and their direct use in §14.7–14.8.

### 2.3 §14 factory coverage

Every §14 factory is reproduced in `t05_dsl.py`. `r2r_ladder` uses the §14.9
body with `bits` unannotated and the documented `ports: DACPorts[N]` annotation;
the runtime width guard is factored into `_checked_width` (semantically the same
check; see §6.7). T05 also includes `r2r_ladder_typed` as a tested overload
recommendation (not a replacement for the §14.9 signature), and
`ne555_functional_from` as a tested parameterization recommendation.

| §14 | Factory / reference declaration | Positive evidence | Negative evidence | Runtime evidence |
|---|---|---|---|---|
| 14.1 | `voltage_divider` / `DividerPorts` | `p01`, `p02`, `p03`, `p04` | `n07`, `n23`, `n37`, `n49–n54` | `factory_interfaces`, `identity_and_surface_probe` |
| 14.2 | `rc_lowpass` / `FilterPorts` | `p01` (ceramic, film, bipolar), `p04` | `n14`, `n31` (RLC) | `factory_interfaces` |
| 14.3 | `rlc_lowpass` | `p01` | `n31` | `factory_interfaces` |
| 14.4 | `wheatstone_bridge` / `BridgePorts` | `p01` | `n34`, `n41` | `factory_interfaces` |
| 14.5 | `half_wave_rectifier` / `RectifierPorts` | `p01` | `n38` | `factory_interfaces` |
| 14.6 | `full_wave_rectifier` | `p01` | — | `factory_interfaces` |
| 14.7 | `common_emitter` / `AmplifierPorts` | `p01` | `n20` (PNP), `n30` (polarized cap) | `factory_interfaces` |
| 14.8 | `wien_bridge_oscillator` / `DualSupplyOscillatorPorts` | `p01`, `p04` (ideal, physical, composite op-amp) | `n28` | `factory_interfaces` |
| 14.9 | `r2r_ladder` / `DACPorts` / `PortVector` | `p01`, `p02`, `p06`; `probes/raw_r2r_body.py` | `n15`, `n16`, `n35`, `n36` | `ladder_probe` (n=1,4,8; widths 0,−1) |
| 14.10 | `voltage_doubler` / `ChargePumpPorts` | `p01` | `n32` | `factory_interfaces` |
| 14.11 | `ne555_functional` / `Timer555Ports` + active interfaces | `p01`, `p02`, `p03`, `p04` | `n29` (wrong abstract replacement) | `factory_interfaces`, `composites` |
| 14.12 | `timer555_astable` / `AstablePorts` | `p01`, `p04` (NE555 and `ne555_functional()`) | `n26`, `n33`, `n57` | `factory_interfaces` |
| 14.13 | Coverage matrix/context | mapped by this table | — | — |
| §7/§10/§11 helpers | `cascaded_dividers`, `pass_through_decoupler`, `divider_for_values` | `p01` | — | `factory_interfaces` |

`p01` asserts `Block[...]` for every reference factory; `p02` asserts the
externally visible occurrence/interface/alias types; `p03` asserts builder
inference; `p04` asserts abstract-definition and union behavior; `p06` asserts
literal widths; `p07` asserts `.expose`/`.net` surface types.

## 3. Positive fixtures

| File | Evidence |
|---|---|
| `cases/p01_reference_factories.py` | All §14 factories return the exact `Block[...]` type; CERAMIC/FILM/BIPOLAR capacitors accepted by `rc_lowpass`; half/full wave, NE555, astable, Wien bridge, voltage doubler, R-2R n=1/4/8 and dynamic width, `pass_through_decoupler`, `cascaded_dividers`, `divider_for_values`; `assert_type` on externally visible results. |
| `cases/p02_interfaces_aliases.py` | All named interface dataclasses constructed and asserted; all primitive/protective/active specs instantiated with exact `Resistor`/`CeramicCapacitor`/`PolarizedElectrolyticCapacitor`/`Diode`/`NPNTransistor`/physical op-amp/comparator/`NE555`/`TimerLatch`/`OutputBuffer`/`ControlledSink` types; field preservation (`resistance`, `capacitance`, `part`); structural `requires_two_terminals`, `requires_powered`; broad alias widening via helper function boundaries; `requires_8bits`/`accepts_any_dac` with typed width. |
| `cases/p03_builder_inference.py` | `b.instantiate` concrete primitives and blocks; `b.instantiate` through erased `ComparatorDef`/`Timer555Def`/`TimerLatchDef`/`BufferDef`/`ControlledSinkDef`/`OpAmpDef` parameters returns `Connectable[P]` and preserves interface members; `BlockInstance[P]` has `.definition: Block[P]` and `.ports: P`; complete builder returns exactly `Block[DividerPorts]`; third-party definition concrete vs erased boundary. |
| `cases/p04_abstract_boundaries.py` | §10 interchangeability: `NE555Spec()` and `ne555_functional()` both accepted by `timer555_astable`; `Block[Timer555Ports]` and `Block[DividerPorts]` satisfy `Definition[Connectable[P]]`; branch-dependent union of definitions accepted; `ne555_functional_from` accepts primitives and composites; Wien bridge accepts ideal, physical and composite op-amp definitions; composite wrappers; third-party timer definition; bound `P` retained through `Definition[Connectable[P]]`; generic inference and branch union behavior. |
| `cases/p05_structural_third_party.py` | Third-party nominal `SupplyPorts` without inheritance satisfies `PoweredSignalSource`; external occurrence/definition classes; `requires_powered`/`requires_regulator` structural consumers; `Block[DividerPorts]` accepted where `Definition[Connectable[PoweredSignalSource]]` is expected; erased boundary retains `PoweredSignalSource` members. |
| `cases/p06_r2r_overloads.py` | Exact §14.9 generic `r2r_ladder` with expected-type contexts preserves `Literal[1]`/`[4]`/`[8]`; recommended `r2r_ladder_typed` overloads preserve literal widths for typed **and bare** literal arguments and fall back to `Block[DACPorts[int]]` for a dynamic `int` parameter; `requires_8bits` and `accepts_any_dac` pass with literal width. |
| `cases/p07_binding_surface.py` | `b.net(...)` returns `Net`; occurrence endpoints and `b.expose(net)` both have static type `Port`; interface construction from exports; documents that an export handle is statically accepted wherever `Port` is expected (runtime role enforcement is T07's responsibility). |

Static fixtures do not execute factory code or call `build()` at module import:
all operations live inside functions. The only direct `build()` call in a positive
fixture is `p03_builder_inference.complete_build`, which first assigns every child
terminal in nets; `runtime_probe.py` verifies complete builds succeed and an
unfinished builder is rejected.

## 4. Negative fixtures

Every negative file contains exactly one `# expect-error` on the actual offending
line and no other unmarked diagnostics. Final gate: 64 files, 57 expected error
lines, 57 actual error lines for every tool.

### 4.1 Direct §15.2 translations

| §15.2 expression | Negative fixture | Required-tool outcome/reason |
|---|---|---|
| `requires_resistor(c)` wrong definition | `n01_requires_resistor_wrong_definition.py` | `CeramicCapacitor` not `Resistor` |
| `requires_capacitor(r)` | `n02_requires_capacitor_resistor.py` | `Resistor` not `Capacitor` |
| `requires_polarized(c)` | `n03_requires_polarized_nonpolarized.py` | `NonPolarizedPorts` not `PolarizedPorts` |
| `requires_nonpolarized(e)` | `n04_requires_nonpolarized_polarized.py` | `PolarizedPorts` not `NonPolarizedPorts` |
| `requires_resistor(s)` definition | `n05_requires_resistor_definition.py` | definition is not occurrence |
| `requires_two_terminals(s)` | `n06_requires_two_terminals_definition.py` | definition lacks `ports` |
| `requires_regulator(vd)` | `n07_requires_regulator_nominal_mismatch.py` | `DividerPorts` ≠ `VoltageRegulatorPorts` |
| `requires_powered(r)` | `n08_requires_powered_resistor.py` | `Resistor` lacks `vin`/`out`/`gnd` |
| `r.ports.base` | `n09_missing_terminal_base.py` | `NonPolarizedPorts` has no `base` |
| `c.ports.positive` | `n10_missing_terminal_positive.py` | `NonPolarizedPorts` has no `positive` |
| `r.definition.capacitance` | `n11_missing_definition_property.py` | `ResistorSpec` has no `capacitance` |
| `b.net("n", s, r.ports.a)` | `n12_net_definition_not_port.py` | `ResistorSpec` not `Port` |
| `ResistorSpec(5*V)` | `n13_resistor_spec_voltage.py` | `Voltage` not `Resistance` |
| `rc_lowpass(s, Polarized…)` | `n14_rc_lowpass_polarized_cap.py` | `PolarizedElectrolyticCapacitor` not assignable to `NonPolarizedCapacitor` |
| `requires_8bits(dac4)` | `n15_requires_8bits_width4.py` | literal width 4 (mypy/ty/etc.) or widened `int` (Pyright) is not `Literal[8]` |
| `requires_8bits(unknown-width dac)` | `n16_requires_8bits_unknown_width.py` | `DACPorts[int]` cannot prove exactly 8 |
| bare `Block[DividerPorts]` not `Connectable[DividerPorts]` | `n17_block_not_connectable.py` | §15.2 additional rejection |
| bare block direct `.ports` access | `n18_block_direct_ports_access.py` | §15.2 additional rejection |
| nominal alias with different spec, same `P` | `n19_nominal_alias_different_spec.py` | `Inductor` vs `Resistor` |
| PNP for `common_emitter` | `n20_common_emitter_pnp.py` | `PNPTransistorSpec` not `NPNTransistorSpec` |
| incorrect powered-source field type | `n21_wrong_powered_port_type.py` | `gnd: str` violates `PoweredSignalSource` |
| missing powered-source member | `n22_missing_powered_member.py` | only `vin`/`out` provided |
| builder inference does not erase interface | `n23_builder_does_not_erase_interface.py` | `BlockInstance[DividerPorts]` fails `requires_regulator` |
| explicit `Connectable[object]` erasure loses members | `n24_explicit_object_erasure_loses_members.py` | `object` has no `vin` |
| generic widening result used as timer ports | `n25_generic_widening_mixed_ports.py` | mypy `object`; Pyright/ty/etc. `Timer555Ports | DividerPorts`; both reject |
| wrong block shape for `timer555_astable` | `n26_timer_astable_divider_block.py` | `Block[DividerPorts]` not `Definition[Connectable[Timer555Ports]]` |
| wrong abstract definition shape | `n27_abstract_definition_wrong_shape.py` | `Definition[Connectable[DividerPorts]]` not timer definition |
| comparator spec in place of op-amp | `n28_wien_bridge_wrong_opamp_definition.py` | missing `vplus`/`vminus` |
| wrong abstract definition in `ne555_functional_from` | `n29_ne555_functional_from_wrong_abstract.py` | op-amp definition not `ComparatorDef` |
| branch union with one wrong member | `n57_branch_union_wrong_member.py` | `NE555Spec | Block[FilterPorts]` not `Timer555Def` |

### 4.2 Additional factory, builder and interface negatives

| Category | Fixtures |
|---|---|
| Wrong component/factory arguments | `n30` common-emitter polarized input cap (not `NonPolarizedCapacitorDef`); `n31` RLC polarized cap (not non-polarized); `n32` voltage-doubler polarized flying cap (not non-polarized); `n33` astable non-polarized timing cap (not `PolarizedCapacitorDef`); `n34` Wheatstone ceramic cap (not `ResistorSpec`); `n35` R-2R `10*nF` (not `Resistance`); `n36` R-2R float width (not `int`); `n37` divider ceramic cap (not `ResistorSpec`); `n38` half-wave ceramic reservoir (not `PolarizedCapacitorDef`). |
| `b.net` rejects non-`Port` | `n39` Net; `n40` Definition; `n41` Block; `n42` arbitrary object; `n43` interface value; `n44` occurrence; `n45` known missing terminal attribute (`NonPolarizedPorts.positive`); `n46` string. |
| `b.expose` rejects non-`Net` | `n47` `Port` argument; `n48` occurrence argument. |
| `b.build(ports=P)` / interface construction | `n49` incomplete `DividerPorts` constructor (missing `gnd`); `n50` wrong field type (`Net` for `Port`); `n51` wrong interface result `Block[FilterPorts]` vs `Block[DividerPorts]`; `n52` missing `ports` keyword; `n53` positional `ports`; `n54` `Block[P]` is not `BlockInstance[P]`. |
| `b.instantiate` definition argument | `n55` interface value is not a definition; `n56` arbitrary object is not a definition. |

All additional negatives are independent files with one marked offending line.
Representative diagnostics and codes are listed in §5.3.

§15.1 positive requirements are exercised as follows: `requires_resistor`/
`requires_capacitor`/`requires_polarized`/`requires_nonpolarized`/
`requires_two_terminals` in `p02`; `requires_regulator` and a third-party nominal
`SupplyPorts` satisfying `PoweredSignalSource` in `p05`; `requires_powered` in
`p02`/`p03`/`p05`; `requires_8bits`/`accepts_any_dac` in `p02`/`p06`;
`assert_type` throughout `p01`–`p07`; film and bipolar electrolytic RC inputs in
`p01`/`p02`; a different compatible timer definition in `p04`; erased
`Definition[Connectable[P]]` API-boundary members in `p03`/`p04`/`p05`.

## 5. Exact commands, versions and results

Tools (pinned in `docs/experiments/run_checkers.py` and README): mypy 2.4.1,
Pyright 1.1.414 (required); ty 1.5.0, basedpyright 1.40.2, Pyrefly 1.5.3,
Zuban 0.11.2 (informational). Python 3.14.10. No suppressions, `cast`, `Any` or
type assertions were used; `# expect-error` marks expected failures only.

### 5.1 Final required gate (all cases)

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/T05-builder-factories \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T05-builder-factories/cases/*.py \
  --json docs/experiments/T05-builder-factories/results/checkers.json
```

| Tool | Version | Required | Fixture gate | Files | Expected errors | Actual errors | Exit code |
|---|---|---:|---|---:|---:|---:|---:|
| mypy | 2.4.1 | yes | **PASS** | 64 | 57 | 57 | 1 (expected negatives) |
| Pyright | 1.1.414 | yes | **PASS** | 64 | 57 | 57 | 1 (expected negatives) |
| ty | 1.5.0 | no | PASS | 64 | 57 | 57 | 1 (expected negatives) |
| basedpyright | 1.40.2 | no | PASS | 64 | 57 | 57 | 1 (expected negatives) |
| Pyrefly | 1.5.3 | no | PASS | 64 | 57 | 57 | 1 (expected negatives) |
| Zuban | 0.11.2 | no | PASS | 64 | 57 | 57 | 1 (expected negatives) |

Raw JSON: `results/checkers.json`; console: `results/checkers.txt`. The runner's
`PASS` means exact equality of marked and actual diagnostic lines for every case.
No diagnostics appear in `t05_dsl.py`, `t05_composites.py` or unmarked case lines.

### 5.2 Positive-only and auxiliary checks

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/T05-builder-factories \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T05-builder-factories/cases/p*.py \
  --json docs/experiments/T05-builder-factories/results/positives.json
```

All six tools PASS, zero diagnostics, exit code 0 (`results/positives.json`,
`results/positives.txt`).

`runtime_probe.py` passes all six static tools when checked directly
(`results/runtime_probe_static.json`), and the runtime command is:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
  PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T05-builder-factories \
  uv run python docs/experiments/T05-builder-factories/runtime_probe.py
```

Output: `T05 runtime probe: 54 checks passed` (`results/runtime.txt`).
`p03_builder_inference.complete_build()` was additionally executed successfully
(`p03_builder_inference.complete_build: OK`, appended to `results/runtime.txt`).

### 5.3 Probe commands and results

Each probe was run separately through the same runner:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs PYTHONPATH=docs/experiments/T05-builder-factories \
  uv run python docs/experiments/run_checkers.py \
  docs/experiments/T05-builder-factories/probes/<probe>.py \
  --json docs/experiments/T05-builder-factories/results/probe-<probe>.json
```

| Probe | mypy | Pyright | ty | basedpyright | Pyrefly | Zuban |
|---|---|---|---|---|---|---|
| `raw_r2r_inference.py` | PASS | **MISMATCH** | PASS | **MISMATCH** | PASS | PASS |
| `raw_r2r_body.py` | PASS | PASS | PASS | PASS | PASS | MISMATCH |
| `generic_widening.py` | PASS | PASS | PASS | PASS | PASS | PASS |
| `erasure_boundary.py` | PASS | **MISMATCH** | **MISMATCH** | **MISMATCH** | PASS | PASS |
| `widening_union_expected.py` | **MISMATCH** | PASS | PASS | PASS | PASS | PASS |
| `widening_object_expected.py` | PASS | **MISMATCH** | **MISMATCH** | **MISMATCH** | **MISMATCH** | **MISMATCH** |
| `union_occurrence_type.py` | **MISMATCH** | PASS | PASS | PASS | PASS | PASS |

Probe mismatches are intentional diagnostic-isolation measurements; probes are
not part of the required `cases/*.py` gate. The PASS rows for measurement probes
mean "no unintended diagnostics", not that all checkers agree on the inferred
type.

Representative required-tool diagnostics from the gate (codes/reasons):

- `n14`: mypy `[arg-type]` "Argument 2 to `rc_lowpass` has incompatible type
  `PolarizedElectrolyticCapacitorSpec`; expected `Definition[Reified[CapacitorSpec,
  NonPolarizedPorts]]`"; Pyright `reportArgumentType` "`PolarizedElectrolyticCapacitorSpec`
  is incompatible with protocol `Definition[NonPolarizedCapacitor]`"; ty
  `invalid-argument-type`, pyrefly `bad-argument-type`, zuban `arg-type`.
- `n20`: mypy/Pyright `PNPTransistorSpec` not assignable to `NPNTransistorSpec`.
- `n21`: Pyright/ty report violation of the `P: PoweredSignalSource` bound.
- `n25`: mypy `[arg-type]` "incompatible type `object`; expected `Timer555Ports`";
  Pyright/ty/pyrefly/zuban "`Timer555Ports | DividerPorts` not assignable to
  `Timer555Ports`". This is the measured checker difference from §6.4.
- `n45`: mypy `[attr-defined]` "`NonPolarizedPorts` has no attribute `positive`";
  Pyright `reportUnknownMemberType`/`reportUnknownArgumentType`.
- `n49`: mypy `[call-arg]` missing `gnd` in `DividerPorts`; Pyright
  `reportCallIssue` "Argument missing for parameter `gnd`".
- `n50`: mypy/Pyright/ty/pyrefly/zuban reject `Net` for `DividerPorts.vin: Port`.
- `n51`: mypy `[arg-type]` / Pyright `reportArgumentType` "`Block[FilterPorts]`
  cannot be assigned to `Block[DividerPorts]`"; covariance message confirms
  `P_co@Block` is covariant.
- `n52`: `build()` missing named `ports`; `n53`: positional argument rejected by
  all six.
- `n57`: union member `Block[FilterPorts]` fails the `Definition[Connectable[Timer555Ports]]`
  protocol because `BlockInstance[FilterPorts]` is not `Connectable[Timer555Ports]`.

## 6. Unexpected behavior and independent conclusions

### 6.1 Literal width through the generic factory (`§14.9`, `§15.1`, `§8.7`)

`probes/raw_r2r_inference.py` reproduces the raw §14.9/§15.1 assertions. All
checkers except Pyright/basedpyright accept them:

- mypy 2.4.1, ty 1.5.0, Pyrefly 1.5.3, Zuban 0.11.2: no diagnostics.
- Pyright 1.1.414 and basedpyright 1.40.2: six errors at lines 28, 29, 35, 36,
  37 and 38:
  - `assert_type(dac4, Block[DACPorts[Literal[4]]])` received
    `Block[DACPorts[int]]`; same for `Literal[8]`.
  - `b.instantiate("DAC", r2r_ladder(width, ...))` received
    `BlockInstance[DACPorts[int]]` instead of `DACPorts[Literal[8]]`.
  - `dac.ports.bits.width` received `int` instead of `Literal[8]`.
  - `requires_8bits(dac)` rejected `DACPorts[int]` (covariant `N_co` makes it
    clear that `int` is not a subtype of `Literal[8]`).
- Pyright widens the argument to `int` even though `width: Literal[8] = 8` is
  explicitly annotated; this contradicts the §15.4 suggestion that a typed
  literal input alone is sufficient.
- `probes/raw_r2r_body.py` shows the exact §14.9 generic body with unannotated
  `bits = PortVector(...)` and `ports: DACPorts[N] = DACPorts(...)` passes mypy,
  Pyright, ty, basedpyright and Pyrefly. Zuban flags the literal runtime guard
  `if type(n_bits) is not int or n_bits < 1` as unreachable at lines 17/19
  because `n_bits: N` is statically `int`. Our module uses a small
  `_checked_width(object)` helper, preserving runtime semantics and passing all
  six. T03 owns the exhaustive literal/constructor matrix.

Workarounds tested:

- **Expected-type context** at the call site (used in `p01`, `p02`, `p06`):
  `dac8: Block[DACPorts[Literal[8]]] = r2r_ladder(width8, 10*kOhm)` passes all
  six and preserves the public literal width. This is sound but does not retain
  the "inferred without annotation" claim for Pyright.
- **Finite overloads** (`r2r_ladder_typed` in `t05_dsl.py`, tested in `p06`):
  overloads for `Literal[1]`, `Literal[4]`, `Literal[8]` plus a generic `[N: int]`
  fallback; implementation returns `Block[DACPorts[int]]`. This passes all six,
  preserves literal widths for typed literal and bare literal calls `4`/`8`, and
  returns `Block[DACPorts[int]]` for a dynamic `int` parameter. Arbitrary widths
  outside the finite overload set fall back to `int`, so the overload set is a
  pragmatic compromise and must be extended if new reference widths are added.
- **PEP 695 generic signature** as written cannot alone satisfy Pyright's literal
  preservation; a checker-specific `# pyright: ignore` or `cast` would violate the
  experiment contract, so neither is used.

Conclusion: the §14.9 generic signature is correct for mypy/ty/Pyrefly/Zuban, but
Pyright 1.1.414 needs either expected-type context or overloads. This is both a
checker limitation and a specification-guidance gap (§15.4's typed-literal
advice is insufficient). The independent T03 literal-width report reaches the
same Pyright widening conclusion and tests finite overloads for widths 1/4/8;
T06 also records the expected-type-context workaround. T03 owns the exhaustive
width/cardinality matrix, so its report should be treated as the primary
reference for that decision.

### 6.2 PEP 695 dataclass auto-variance vs explicit covariant TypeVars

An initial PEP 695 trial (`@dataclass(frozen=True) class Reified[D, P]`) made
`Reified`/`Block` type parameters invariant in Pyright/ty, so
`CeramicCapacitor` was not accepted as `NonPolarizedCapacitor` and `Block[P]`
covariance was not available. The delivered model uses explicit covariant
`TypeVar`s for `Connectable`, `Definition`, `Reified`, `Block`, `PortVector` and
`DACPorts`. All six accept:
`Definition[Connectable[P]]` at function boundaries,
`Block[P]` as `Definition[Connectable[P]]`, `Ceramic/Film/Bipolar` as
`NonPolarizedCapacitorDef`, and `Block[P]` covariance in the `Block` and
`DACPorts` error messages. T02 and T06 independently document the same
Pyright/ty frozen-dataclass invariance split; T02/T06 own the complete variance
matrix, and T05's evidence supports explicit covariance as the robust public
declaration.

### 6.3 Type erasure at an API boundary and local-variable narrowing

- At a **function parameter** annotated `Definition[Connectable[P]]` (or
  `Timer555Def`), `b.instantiate(...)` returns `Connectable[P]` and `.ports`
  retains all `P` members in all six checkers (`p03`, `p04`, `p05`,
  `probes/erasure_boundary.py` lines 14–27).
- A **local variable** annotated `erased: Timer555Def = NE555Spec()` is narrowed
  by Pyright, ty and basedpyright to the concrete `Reified[NE555Spec, Timer555Ports]`,
  so an `assert_type(..., Connectable[Timer555Ports])` fails at line 32 of
  `probes/erasure_boundary.py`; mypy, Pyrefly and Zuban keep the declared erased
  type. This is a checker narrowing behavior, not reflection of a different public
  contract; fixtures should test erasure through function boundaries, as T05's
  cases do.
- Similarly, a local `as_definition: Timer555Def = union` is narrowed by
  Pyright/ty to the union `NE555Spec | Block[Timer555Ports]`; passing it to a
  function expecting `Timer555Def` checks assignability, and that is what `p04`
  tests. The `assert_type` is placed after a helper return so all six see the
  declared protocol type without narrowing.

### 6.4 Branch-dependent unions and generic inference widening

`probes/generic_widening.py`, `widening_*_expected.py` and
`union_occurrence_type.py` establish:

- `pick_ports(NE555Spec(), ne555_functional())` returns `Timer555Ports` in all six.
- `pick_ports(NE555Spec(), voltage_divider(...))` returns:
  - mypy: `object`;
  - Pyright, basedpyright, ty, Pyrefly, Zuban: `Timer555Ports | DividerPorts`.
  The `assert_type` probes fail on exactly these lines in the opposite directions.
  A function using one `TypeVar` in two argument positions therefore does not
  prove equal interfaces; it constructs either a union (most tools) or a common
  supertype (mypy). The negative `n25` shows that neither result is usable where
  exactly `Timer555Ports` is required.
- `b.instantiate("U", union)` for a branch union
  `NE555Spec | Block[Timer555Ports]`:
  - mypy returns `Reified[object, Timer555Ports]` (definition type erased to
    `object`; `P` preserved);
  - Pyright, basedpyright, ty, Pyrefly, Zuban return
    `Reified[NE555Spec, Timer555Ports] | Reified[Block[Timer555Ports], Timer555Ports]`.
  All six preserve `.ports: Timer555Ports` (asserted in `p04`), but mypy's
  definition-type erasure is an unexpected return-type loss for consumers that
  inspect the concrete definition. This is a genuine checker disagreement; tests
  should rely on `P`, not on the concrete `D`, when instantiating a union.
- `Block[Timer555Ports]` is accepted as `Definition[Connectable[Timer555Ports]]`
  in all six (`p04`).
- `n57` rejects a union containing `Block[FilterPorts]`; `n26` rejects a single
  `Block[DividerPorts]`, and `n27` rejects an abstract `Definition[Connectable[
  DividerPorts]]`. The protocol bound is therefore enforced, not just the
  presence of an `instantiate` method.

### 6.5 Builder and build inference

- `b.instantiate` preserves exact primitive types (e.g. `IdealComparator`,
  `NE555`) and block instance types (`BlockInstance[P]`); erased arguments return
  `Connectable[P]`. No overload or special `Block` overload was needed.
- `b.instantiate` accepts `Block[P]` as a `Definition` via its structural
  `instantiate` method. `BlockInstance[P]` structurally satisfies
  `Connectable[P]`, and `Block` does not satisfy `Connectable` itself (`n17`) and
  exposes no `.ports` (`n18`).
- `b.build(ports=P)` returns exactly `Block[P]` (`p03`), with `Block` covariant
  in `P`; wrong `P` (`n51`), wrong/missing `ports` argument (`n52`, `n53`), and
  treating `Block` as `BlockInstance` (`n54`) are rejected. Incomplete or
  wrongly typed interface constructors are rejected by the interface dataclass
  constructor (`n49`, `n50`) before the builder result can exist.
- `b.net` accepts only `Port` (n39–n46); `b.expose` accepts only `Net` (n47–n48).
  Both occurrence endpoints and expose handles have static type `Port`. `p07`
  shows that an export handle is statically accepted by `b.net` because of the
  common nominal `Port`; rejecting export handles as local endpoints requires
  runtime role/scope validation (T07). A subtype `ExportedPort` would not fix
  this (`b.net(*Port)` still accepts it); separate declaration/occurrence port
  types or associated types would be needed, which §5.2/16.2 deliberately defers.
- `b.build`'s `P` is unconstrained. `b.build(ports=object())` type-checks and
  yields `Block[object]`; interface-container validity is a runtime check (T08).
  Consuming that block where `Block[DividerPorts]` is expected is rejected
  (`n51`). This is a deliberate limit of the proposed signature, not a failure to
  weaken annotations.

### 6.6 Structural protocols and third-party definitions

`requires_powered` with bound `P: PoweredSignalSource`, `requires_two_terminals`,
`Connectable[P]` and `Definition[Connectable[P]]` all accept third-party
interfaces/definitions without inheritance (`p05`); wrong member types (`n21`),
missing members (`n22`), missing terminals (`n10`, `n45`) and wrong nominal shapes
(`n07`, `n14`, `n26`, `n57`) are rejected. `DividerPorts` and
`VoltageRegulatorPorts` are structurally `PoweredSignalSource` but nominally
distinct, and `requires_regulator` still rejects `DividerPorts` (`n07`).

### 6.7 Zuban runtime-guard warning

The exact §14.9 guard `if type(n_bits) is not int or n_bits < 1` is reported by
Zuban as an unreachable right operand/statement when `n_bits` is statically an
`int` (`probes/raw_r2r_body.py` lines 17/19). The guard is semantically required
at runtime. Our module keeps the same check inside `_checked_width(width: object)`
and passes Zuban as well as the required tools. This is an informational checker
limitation, not a reason to remove runtime validation.

### 6.8 Packaging note

After `reportMissingTypeStubs` was restored in the shared Pyright config, imports
of task-local modules were reported as missing stubs unless the task directory
contained a `py.typed` marker. T05 adds an empty `py.typed` in its own directory;
no shared config or dependency was changed. The shared runner was used unchanged
with the documented `PYTHONPATH`; all final results were produced with the final
runner/config.

## 7. Recommended public signatures and representation

Based on the experiments, the following declarations are recommended (T01/T02/
T03/T04/T06 may refine their own pieces):

1. **Core generic declarations:** use explicit covariant `TypeVar`s for
   `Connectable[P]`, `Definition[I]`, `Reified[D,P]`, `Block[P]`,
   `PortVector[P,N]` and `DACPorts[N]`, as in `t05_dsl.py` §2.1. Keep
   `type BlockInstance[P] = Reified[Block[P], P]`; it works in all six checkers.
2. **Builder:** keep the §3.1/§8.2 signatures exactly:
   ```python
   def instantiate[I: Connectable[object]](
       self, name: str, definition: Definition[I]
   ) -> I: ...
   def build[P](self, *, ports: P) -> Block[P]: ...
   ```
   No overload is needed for `Block[P]` or abstract `Definition[Connectable[P]]`.
   Keep `P` unconstrained and validate interface containers at runtime.
3. **Definition aliases:** retain `OpAmpDef`/`Timer555Def`; add the parallel
   `ComparatorDef = Definition[Connectable[ComparatorPorts]]`,
   `TimerLatchDef`, `BufferDef`, `ControlledSinkDef` so `ne555_functional`'s
   comparator/latch/buffer/sink replacement contract is expressible.
4. **Parameterized timer factory (recommended addition):**
   ```python
   def ne555_functional_from(
       upper_def: ComparatorDef,
       lower_def: ComparatorDef,
       latch_def: TimerLatchDef,
       buffer_def: BufferDef,
       discharge_def: ControlledSinkDef,
   ) -> Block[Timer555Ports]: ...
   ```
   `ne555_functional()` can be a thin call with concrete primitive specs; the
   parameterized form makes the §14.11 replacement requirement testable and works
   with both primitives and `Block[...]` composites.
5. **R-2R literal widths:** for dual mypy/Pyright support, either
   - keep `r2r_ladder[N: int]` and document call-site expected-type annotations, or
   - prefer a finite-overload helper such as `r2r_ladder_typed` for widths
     `Literal[1]`, `Literal[4]`, `Literal[8]` plus generic fallback. The overload
     form is the only tested approach that preserves literals on Pyright without
     call-site annotations; its limitation is widths outside the overload set.
6. **Port/expose representation:** keep the single nominal `Port` surface and
   enforce roles/scopes at runtime (T07). Do not claim static rejection of
   export-handle misuse or foreign endpoints.
7. **Runtime model (T05 only):** minimal build-completeness guard and fresh-port
   identity suffice for factory execution; production validation/reification
   should follow T07/T08 designs.

## 8. Specification corrections vs checker incompatibilities

### A. Specification/API examples needing correction or clarification

1. **§15.4 literal-width guidance is insufficient for Pyright.** The text says
   "If inference of a bare literal widens to `int`, prefer a typed-literal input
   or a small explicit helper." Pyright 1.1.414 widens even a
   `Literal[8]`-annotated parameter through a generic TypeVar (`raw_r2r_inference`).
   Recommend updating §8.7/§14.9/§15.4 to show expected-type context and/or
   overloads, and explicitly note the Pyright behavior.
2. **§14.11 lacks explicit replacement parameter types.** §9.2 lists comparator/
   latch/buffer/sink specs, but §14.11 instantiates concrete `IdealComparatorSpec`
   and friends directly; the contract says replacements through compatible
   interfaces must be possible. Add/confirm definition aliases and consider a
   parameterized factory (`ne555_functional_from`) as in §7.
3. **§14.9 `r2r_ladder` body:** no correction needed for required tools; exact
   body passes mypy/Pyright/ty/Pyrefly if `bits` is unannotated and `ports:
   DACPorts[N]` is retained. Zuban's unreachable warning on the `type(...) is not
   int` guard may warrant a note or helper in the reference body if Zuban is kept
   as an informational gate.
4. **Union instantiation is under-specified.** §7/§15 do not state what
   `b.instantiate` returns for a union of definitions. Findings: P is preserved,
   but mypy joins definition types to `object` while other tools preserve a union.
   Clarify that consumers should rely on `P`, not concrete `D`, after a union.
5. **Explicit covariance should be visible in the reference declarations.**
   Since Pyright/ty treat PEP 695 frozen-dataclass parameters as invariant, the
   spec's "intended covariance" is only achieved with explicit covariant
   `TypeVar`s in current tools. Recommend adopting/showing explicit covariant
   declarations for `Reified`, `Block`, `PortVector`, `DACPorts`, `Connectable`,
   `Definition`.
6. **`b.build` P constraint / interface validation.** Clarify that `P` is
   unconstrained by the builder signature and that invalid/unknown interface
   containers are runtime validation (T08); static checks only verify member
   shapes once a concrete interface type is used.
7. **Minor terminology:** T05 SCOPE says "precision_rectifier (half and full)";
   the spec's reference names are `half_wave_rectifier` and
   `full_wave_rectifier`. No spec example is missing; note the naming mapping.

### B. Checker incompatibilities/limitations (not specification defects)

1. **Pyright 1.1.414 literal widening through generic TypeVars** — exact §14.9
   raw assertions fail; required-tool workaround documented in §6.1.
2. **Mypy 2.4.1 union/join behavior** — `pick_ports` mixed definitions infer
   `object`; typed union definition instantiation infers `Reified[object, P]`;
   other five tools infer unions. P is preserved in both.
3. **Pyright/ty/basedpyright local annotated variable narrowing** — variables
   declared as protocol/erased types but initialized concretely are narrowed to
   the concrete initializer; erasure tests must pass through function boundaries.
4. **Zuban 0.11.2 unreachable diagnostics** on `type(x) is not int` when `x: int`;
   informational, avoided in the main model via `_checked_width`.
5. **Pyright/ty PEP 695 dataclass variance inference** — invariant; explicit
   covariant TypeVars required (T02/T06 matrix).
6. **Pyright informational reveal behavior** — `reveal_type` notes are not emitted
   in the runner's text mode; assertion probes (`widening_*_expected`) were used
   to obtain definitive per-checker expectations.
7. **`reportMissingTypeStubs` for task-local modules** — requires this task's
   `py.typed` under the restored shared config; not a code/spec defect.
8. **Exit codes** — negative fixtures cause nonzero checker exit codes even when
   the runner reports PASS; required gates are reported by location equality, and
   the positive-only run exits 0 for all tools.

Overlaps: T03 owns exhaustive literal/constructor inference, T08 interface
containers/reification, T04 component/quantity semantics, T02/T06 variance and
PEP 695 boundaries, T01 occurrence/pairing, T07 runtime graph validation. This
report's findings are consistent with those scopes and do not claim their
conclusions.

## 9. Limitations, compromises and genuine impossibility

- **Not a production implementation.** `BlockBuilder` implements only local
  registration, net/export recording, a build-completeness guard and fresh
  endpoint copies. It does not implement duplicate-name, duplicate-membership,
  foreign-scope, role or hierarchy-equivalence validation; those are T07's and
  T08's responsibility. Runtime assertions verify factory execution, not §15.3
  conformance.
- **Component domain validation** (positive/finite values, tolerances, polarity
  behavior, model provenance) is intentionally absent; T04 owns it. Dimensional
  annotations are real and `ResistorSpec(5*V)` is statically rejected, but runtime
  magnitude checks are not claimed.
- **Literal widths:** only `Literal[1]`, `Literal[4]`, `Literal[8]` and dynamic
  `int` are exercised; arbitrary literal widths are not preserved by the overload
  recommendation. Tuple length is never proved statically.
- **Static vs runtime responsibilities:** cross-occurrence/wrong-scope endpoints,
  export handles as endpoints, unfinished or duplicate local declarations, and
  inconsistent `Reified[D,P]` pairs are runtime concerns. T05 demonstrates that
  the common `Port` surface cannot statically reject role violations (`p07`),
  and `b.build` cannot statically constrain arbitrary `P`.
- **Genuine impossibility in ordinary Python typing (as scoped):**
  1. A sound static export-vs-endpoint distinction with one nominal `Port` and
     arbitrary user interface dataclasses. A subtype does not help because
     `b.net(*Port)` accepts it; a disjoint endpoint type would require generic or
     associated declaration/occurrence port types and would break the simple
     `DividerPorts`-style interface declarations.
  2. Proving tuple length from a generic integer `N`, or proving `D`/`P` pairing
     for arbitrary `Reified[D,P]` annotations, without checker plugins/dependent
     types.
  3. Preserving arbitrary literal widths through a generic call in Pyright
     1.1.414 without overloads, call-site context, or checker changes.
  4. Establishing identical implementation/behavior from a single shared
     `TypeVar`; inference produces a union or common supertype, and behavioral
     equivalence requires independent evidence (as §7 states).
- **Unresolved choices for the owner/T03:** adopt overloaded `r2r_ladder_typed`
  or retain generic `r2r_ladder` plus call-site annotations; extend the overload
  set to more widths or keep it minimal; whether `ne555_functional_from` should
  become the public reference factory; whether interface-container validation
  should add a protocol marker at `build` (currently unconstrained `P`).
- **Compromises recorded explicitly:** explicit covariant TypeVars; expected-type
  annotations in literal-width positive fixtures; overload helper for Pyright;
  `_checked_width` runtime helper; task-local `py.typed`; function-boundary
  erasure tests; minimal `deepcopy` reification; `_ports`/`_children` private
  fields with no public inspection API (T07/T08).

## 10. Evidence index

- `docs/experiments/T05-builder-factories/SCOPE.md` — task scope.
- `docs/experiments/T05-builder-factories/t05_dsl.py` — declarations/factories.
- `docs/experiments/T05-builder-factories/t05_composites.py` — composite wrappers.
- `docs/experiments/T05-builder-factories/cases/p01…p07_*.py` — positive fixtures.
- `docs/experiments/T05-builder-factories/cases/n01…n57_*.py` — 57 negatives.
- `docs/experiments/T05-builder-factories/probes/*.py` — isolated experiments.
- `docs/experiments/T05-builder-factories/runtime_probe.py` and
  `results/runtime.txt` — runtime probe output.
- `docs/experiments/T05-builder-factories/results/checkers.json` /
  `checkers.txt` — final all-case six-tool results.
- `docs/experiments/T05-builder-factories/results/positives.json` /
  `positives.txt` — positive-only gate (exit 0).
- `docs/experiments/T05-builder-factories/results/probe-*.json` / `.txt` — probe
  outputs for the arguments in §6.
- `docs/experiments/T05-builder-factories/results/runtime_probe_static.json` /
  `.txt` — static check of the runtime probe.
