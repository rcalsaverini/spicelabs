# T01 — Definition, occurrence, Reified, and composite inference

Status: all six static checkers pass the final fixture set; the runtime probe
passes. Required gates are **mypy 2.4.1** and **Pyright 1.1.414**. This report
separates specification requirements, observed checker/runtime behavior,
viable strategies, compromises, and genuine limitations.

## 0. Scope, requirements, and environment

Owned directory: [`docs/experiments/T01-core-occurrences`](.).
Task scope: [`SCOPE.md`](SCOPE.md). Common rules: [`../README.md`](../README.md).
Specification: [`../../circuit-dsl-spec-v0.1.md`](../../circuit-dsl-spec-v0.1.md).

| Requirement | Specification source | Evidence in this task |
|---|---|---|
| Smallest ordinary-Python authoring model: `Connectable[P]`, `Definition[I]`, `Reified[D,P]`, `Block[P]`, `BlockInstance[P]`, builder `instantiate`, `extract_ports`, `build(ports=...)` | §3.1, §8.1–§8.3, §14.1; SCOPE | [`t01_model.py`](t01_model.py); cases 01–08; runtime probe |
| Definitions reusable; every explicit instantiation creates a fresh occurrence; equal specifications do not imply equal occurrences | §4.1 | Cases 01, 02; runtime probe |
| Occurrence and endpoint identities distinct; deterministic contextual paths; independent builds share no identity; names/equality do not establish identity | §4.2 | Runtime probe |
| `Connectable[P]` structural protocol; `P` covariant; definitions and uninstantiated blocks are not connectable | §8.1, §15.2 | Cases 01, 04, n02, n05, n07, n10 |
| `Definition[I]`; `I` covariant; builder preserves `I`; abstract third-party `Definition[Connectable[P]]` works with concrete implementation erased | §8.2, §15.1, §15.2 | Cases 01, 03, 04, 05, n01, n07 |
| `Reified[D,P]`; both parameters covariant; read-only fields; public aliases are type aliases, not runtime constructors or classes | §8.3, §8.6 | Cases 01, 04, 06, 07, 08; runtime probe |
| Recursive `type BlockInstance[P] = Reified[Block[P], P]`; nominal alternative allowed if required; `Block[P]` keeps `P`; no public `.ports` for an uninstantiated block | §8.3, §8.6 | Cases 02, 04, 06, n05, n06, n12; `probes/nominal_instance.py` |
| Inconsistent `Reified[ResistorSpec, BJTPorts]` annotation; determine static enforceability; trusted runtime pairing | §8.3, §15.2, §16.2 | Case 07; n11; runtime probe |
| Positive and negative typing contracts | §15.1, §15.2, §15.4 | 8 positive files (01–08), 12 negative files (n01–n12) |
| Open API decisions: construction hook, representation, runtime pairing, identity/equality/paths, ergonomics | §16.2 | Findings and recommendation below |

Out of T01 scope and **not** claimed here: full net/hierarchy validation
(§12, T07), `PortVector` and literal widths (§15, T03), general structural
interface constraints and port variance (T02), and interface reification
(T08). The prototype's resistor-like spec uses `float` for `resistance`, not
the real `dimensional` library; T01 is a typing/identity prototype.

Environment: repository root `/home/calsaverini/src/spicelabs`, branch `main`;
`docs/experiments/` is untracked in this workspace. Python **3.14.10**
(`.venv/bin/python`, `uv 0.13.13`). The shared harness is
[`../run_checkers.py`](../run_checkers.py) with
[`../pyrightconfig.json`](../pyrightconfig.json); no shared harness,
dependency, `circuit/`, `dimensional/`, or other experiment directory was
modified. A `git fetch --prune origin` attempt failed because of the local
SSH configuration (`Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`); no commit or push was attempted.

### Shared-runner and config notes

- During this session the lead fixed `run_checkers.py` to preserve the caller's
  `PYTHONPATH` (and set `MYPYPATH`). The final run uses the documented command
  with `PYTHONPATH=docs/experiments/T01-core-occurrences` and **no** extra
  model-file argument.
- After the lead removed the blanket `reportMissingTypeStubs` suppression from
  the shared Pyright config, a local source module resolved through
  `PYTHONPATH` (rather than passed as a project source file) triggered
  `reportMissingTypeStubs`. This task adds an empty
  [`py.typed`](py.typed) marker in its own directory to declare the prototype
  module inline-typed. This is a typing declaration, not a suppression; no
  `# type: ignore`, `cast`, `Any`, or config change was used.

## 1. Prototype declarations

| File | Purpose |
|---|---|
| [`t01_model.py`](t01_model.py) | Prototype declarations and minimal runtime identity/construction support |
| [`cases/`](cases) | 8 positive static fixtures (01–08) and 12 independently marked negative fixtures (n01–n12) |
| [`runtime_probe.py`](runtime_probe.py) | Asserted runtime checks for identity, paths, aliases, discrimination, and forged-pair rejection |
| [`probes/variance_inference.py`](probes/variance_inference.py) | Controlled comparison of PEP 695 automatic variance and explicit covariant TypeVars |
| [`probes/nominal_instance.py`](probes/nominal_instance.py) | Comparison of recursive `BlockInstance` alias with a nominal alternative |
| [`results/`](results) | Raw six-checker JSON/text, runtime output, and probe output |

Key declarations (actual model excerpts; see
[`t01_model.py`](t01_model.py)):

```python
D_co = TypeVar("D_co", covariant=True)
P_co = TypeVar("P_co", covariant=True)

class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...

class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...

@dataclass(frozen=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co
    children: tuple[Connectable[object], ...] = ()
    _path: tuple[str, ...] = ()
    _identity: object = field(default_factory=object, repr=False)
    _trusted: object = field(default=None, repr=False, compare=False)

type Resistor = Reified[ResistorSpec, NonPolarizedPorts]

@dataclass(frozen=True)
class ResistorSpec:
    resistance: float
    def declared_port_type(self) -> type[object]: ...
    def instantiate(self, name: str) -> Resistor: ...

type BlockInstance[P] = Reified[Block[P], P]

@dataclass(frozen=True)
class Block(Generic[P_co]):
    _ports: P_co
    _children: tuple[_Child, ...] = ()
    def declared_port_type(self) -> type[object]: ...
    def instantiate(self, name: str) -> BlockInstance[P_co]: ...

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
    def net(self, name: str, *endpoints: Port) -> Net: ...
    def expose(self, net: Net) -> Port: ...
    def build[P](self, *, ports: P) -> Block[P]: ...

def extract_ports[P](connectable: Connectable[P]) -> P: ...
```

Observable prototype mechanisms:

- **Variance.** `Connectable`, `Definition`, and builder parameters use PEP 695;
  `Reified` and `Block` use explicit covariant TypeVars. The choice is driven
  by the measured checker divergence in §7, not preference.
- **Public interfaces.** `NonPolarizedPorts`, `DividerPorts`, and `BJTPorts`
  are frozen dataclasses containing `Port` values. `Port` carries a per-created
  identity token; `__deepcopy__` produces a fresh `Port` (fresh identity) for
  each block instantiation.
- **Aliases.** `Resistor`, `Inductor`, and `BlockInstance` are PEP 695
  `TypeAliasType` values. They are not classes and not constructors.
- **Trusted construction and pairing.** Public `Reified(...)` raises
  `ConstructionError` unless the private `_TRUSTED_CONSTRUCTION` token is
  present. The private `_make_reified` hook supplies it and `Reified.__post_init__`
  checks that `type(ports)` equals the definition's declared port container
  (`declared_port_type()`), raising `PairingError` otherwise. `declared_port_type`
  is an internal pairing contract (not a public `Definition` requirement; see
  compromises).
- **Composite definition.** `Block` keeps its interface template private in
  `_ports`; it has no public `.ports`. `instantiate` recursively creates child
  occurrences with contextual names (`LEFT.R1`) and fresh public/descendant
  ports, and returns `Reified[Block[P], P]`.
- **Builder.** `net` stores only local endpoints in a `Net` value; `expose`
  returns a freshly named `Port`; `build` freezes children and ports into a
  `Block`. Full net/topology validation is intentionally absent (T07).

## 2. Audit of inherited partial work

The inherited artifacts were inspected and verified, then repaired rather than
restarted. The inherited baseline files remain under `results/checkers-initial.*`
and `results/runtime-initial.txt`.

| Inherited issue | Evidence | Resolution | Final evidence |
|---|---|---|---|
| `Reified` used invariant `D = TypeVar("D")`; `Block` variance/recursive alias also failed ty | Inherited Pyright n03/n04 said `Type parameter "D@Reified" is invariant`; ty reported `Variance of type variable P_co is incompatible with method instantiate` | Declared `D_co` and `P_co` covariant; kept `Block` explicitly covariant in `P_co` | Final n03/n04 reasons cite `D_co@Reified` covariance; all six tools agree on Block/BlockInstance variance |
| `_expected_port_type` accessed protected `definition._ports` outside `Block` | Inherited Pyright strict errors at `t01_model.py:106` (`reportPrivateUsage`, `reportUnknownMemberType`) | Added internal `declared_port_type()` protocol method; no private access from outside the class | Final `t01_model.py` produces zero diagnostics in all six tools |
| `04_covariance.py` assigned widened values to locals and then asserted attribute types | Pyright/ty/basedpyright reported narrow concrete types (`NonPolarizedPorts`) after `widened: FrozenConnectable[object] = value` | Rewrote covariance tests at function boundaries; added explicit-variance probe | Final 04 and 08 pass all six; mechanism documented in §7 |
| `runtime_probe.py` imported `TypeAliasType` from `types` | `runtime-initial.txt`: `ImportError: cannot import name 'TypeAliasType' from 'types'` | Import from `typing`; extended runtime probe | Final runtime probe exits 0 |
| Pyright `reportMissingTypeStubs` after config cleanup | Import lines in all cases reported missing stubs | Added `py.typed` marker in task directory | Final Pyright/basedpyright pass |
| Factory comparison and runtime coverage were thinner than SCOPE | Missing factory adapter, alias/`isinstance` checks, block-pair rejection, equality/path nuance | Extended case 05 and runtime probe; added probes | Covered in §4, §6, §7 |

## 3. Exact commands, versions, and outcomes

### 3.1 Static gate command

Run from `/home/calsaverini/src/spicelabs`:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=docs/experiments/T01-core-occurrences \
uv run python docs/experiments/run_checkers.py \
  docs/experiments/T01-core-occurrences/cases/*.py \
  --json docs/experiments/T01-core-occurrences/results/checkers.json \
  > docs/experiments/T01-core-occurrences/results/checkers.txt 2>&1
```

Runner exit status: **0**. Per-tool exit status is **1** for all six tools
because the suite contains 12 negative fixtures and each tool emits those
expected diagnostics; the runner's contract is the location comparison, which
passed for all six. All 20 cases are checked as one module graph.

### 3.2 Versions

| Component | Exact version |
|---|---|
| Python (`uv run python`, `.venv/bin/python`) | 3.14.10 (main, Nov 4 2026) |
| uv | 0.13.13 |
| mypy | 2.4.1 (compiled: yes) |
| Pyright | 1.1.414 |
| ty | 1.5.0 |
| basedpyright | 1.40.2 (based on Pyright 1.1.414) |
| Pyrefly | 1.5.3 |
| Zuban | 0.11.2 |

### 3.3 Six-checker outcome table

Raw evidence: `results/checkers.json` and `results/checkers.txt`.

| Tool | Version | Gate | Exit | Result | Positive diagnostics | Negative locations matched |
|---|---|---:|---:|---|---:|---:|
| mypy | 2.4.1 | required | 1 | **PASS** | 0/8 files | 12/12 |
| Pyright | 1.1.414 | required | 1 | **PASS** | 0/8 files | 12/12 |
| ty | 1.5.0 | informational | 1 | **PASS** | 0/8 files | 12/12 |
| basedpyright | 1.40.2 | informational | 1 | **PASS** | 0/8 files | 12/12 |
| Pyrefly | 1.5.3 | informational | 1 | **PASS** | 0/8 files | 12/12 |
| Zuban | 0.11.2 | informational | 1 | **PASS** | 0/8 files | 12/12 |

Both required gates passed. The runner prints no mismatch blocks in the final
run; each positive file has an empty expected/actual diagnostic set, and every
negative file's set of diagnostic lines equals its `# expect-error` line set.

## 4. Positive static experiments (observed behavior)

All eight positive files have zero diagnostics in all six checkers. `assert_type`
is used for exact type contracts; no `Any`, `cast`, or suppressions appear in
the fixtures or model.

| Case | Contract exercised | Observed static result |
|---|---|---|
| `01_resistor_inference.py` | Infer `Resistor = Reified[ResistorSpec, NonPolarizedPorts]` from `Definition[I]`; two calls with the same spec; `.definition`/`.ports`/`extract_ports` | `b.instantiate` returns exact `Resistor` for both calls; `.definition` is `ResistorSpec`; `.ports` and `extract_ports` are `NonPolarizedPorts`; occurrences satisfy `Connectable[NonPolarizedPorts]` |
| `02_block_inference.py` | `Block[DividerPorts]` preserved through instantiation and `extract_ports`; recursive `BlockInstance` alias | `voltage_divider` returns `Block[DividerPorts]`; two calls return `BlockInstance[DividerPorts]`; `.definition` is `Block[DividerPorts]`; `.ports`/`extract_ports` are `DividerPorts` |
| `03_abstract_definition.py` | Third-party concrete definition and erased `Definition[Connectable[P]]`; generic `[P]` boundary | Direct instantiation retains `ExternalOccurrence`/`DividerPorts`; abstract boundary retains `Connectable[P]`, `P`, and `extract_ports(...)`; erased call retains `Connectable[DividerPorts]` |
| `04_covariance.py` | Function-boundary covariance for local frozen dataclass/property containers and for `Connectable`, `Definition`, `Reified` D and P, `Block`, `BlockInstance`; structural `HasResistance` D constraint | All widenings accepted; `assert_type` observes declared wide types (`object`, `Connectable[object]`, `Reified[object, NonPolarizedPorts]`); `Resistor` accepted as `Reified[HasResistance, NonPolarizedPorts]` |
| `05_factory_comparison.py` | `Definition.instantiate` method vs generic `Factory[I]` protocol and an adapter `FactoryDefinition[I]` | Method, direct factory call, independently typed `Definition[Resistor]`, and factory adapter through builder all infer exact `Resistor`; adapter returns `Definition[I]` without builder changes |
| `06_nominal_block.py` | Nominal `Block[DividerPorts]` subclass and independently typed factory return | `DividerBlock` accepted; inherited `instantiate` infers `BlockInstance[DividerPorts]` and widens `.definition` to `Block[DividerPorts]`; independent `NamedDividerDefinition` returns `NamedDividerOccurrence` and retains `DividerBlock` in `.definition` |
| `07_invalid_pair_annotation.py` | Inconsistent `Reified[ResistorSpec, BJTPorts]` as a type annotation | Annotation and members are accepted by all six tools; this is a positive file because ordinary Python typing cannot reject the annotation (see §8) |
| `08_variance_mechanisms.py` | PEP 695 protocol, PEP 695 read-only property class, explicit covariant frozen dataclass, explicit covariant property class | All four covariance widenings accepted by all six tools; the PEP 695 frozen-dataclass divergence is isolated in `probes/variance_inference.py` |

The inherited `04_covariance.py` failures were **not** variance failures:
Pyright and ty narrow a local variable after `widened: Wide = narrow` to the
assigned expression's type, so `assert_type(widened.ports, object)` observes
`NonPolarizedPorts`. The rewritten fixture proves covariance where it is
statically checked—at function-call and return boundaries—and asserts the
declared result type. The original annotation assignment itself succeeded in
all tools, as did explicit covariant TypeVar versions.

## 5. Negative static experiments (observed behavior)

Each negative expression is in its own file, with `# expect-error` on the
offending line. All six tools matched every marked line exactly. Locations
alone do not establish reasons, so the actual diagnostics were reviewed:

| File | Offending expression | Intended reason | Representative observed diagnostics |
|---|---|---|---|
| `n01` | `requires_resistor(spec)` | `ResistorSpec` is a definition, not occurrence | mypy `arg-type`: `ResistorSpec` expected `Reified[ResistorSpec, NonPolarizedPorts]`; Pyright `reportArgumentType`; ty `invalid-argument-type`; Pyrefly `bad-argument-type`; Zuban `arg-type` |
| `n02` | `requires_two_terminals(spec)` | Definition is not `Connectable` | mypy `arg-type`; Pyright protocol incompatibility, `"ports" is not present`; ty/Pyrefly note protocol member `ports` missing |
| `n03` | `requires_resistor(inductor)` | Wrong nominal definition alias | Pyright `reportArgumentType`: `D_co@Reified` is covariant, but `InductorSpec` is not a subtype of `ResistorSpec`; mypy/ty/Pyrefly/Zuban reject the same pair |
| `n04` | `requires_inductor(resistor)` | Reverse wrong nominal alias | Same as n03 with `ResistorSpec`/`InductorSpec` reversed |
| `n05` | `requires_connectable(block)` | Uninstantiated `Block` is not `Connectable` | mypy `arg-type`; Pyright protocol incompatibility (`ports` not present); ty/Pyrefly note protocol member `ports` missing |
| `n06` | `block.ports` | No public occurrence `.ports` on a definition | mypy `attr-defined`: `"Block[DividerPorts]" has no attribute "ports"; maybe "_ports"?`; Pyright `reportAttributeAccessIssue` ("Cannot access attribute \"ports\""); ty/Pyrefly `missing-attribute`; Zuban `attr-defined` |
| `n07` | `b.net("bad", spec)` | Definition/specification is not an endpoint (`Port`) | mypy `arg-type`; Pyright `reportArgumentType`; ty `invalid-argument-type`; Pyrefly `bad-argument-type`; Zuban `arg-type` |
| `n08` | `resistor.ports.base` | Terminal absent from `NonPolarizedPorts` | mypy `attr-defined`; Pyright `reportAttributeAccessIssue`; ty/Pyrefly `missing-attribute`; Zuban `attr-defined` |
| `n09` | `resistor.definition.inductance` | Property absent from `ResistorSpec` | mypy `attr-defined`; Pyright `reportAttributeAccessIssue`; ty/Pyrefly `missing-attribute`; Zuban `attr-defined` |
| `n10` | `requires_resistor(connectable)` | Erased protocol is not the exact nominal alias | mypy `arg-type` `Connectable[NonPolarizedPorts]` not `Reified[...]`; Pyright `reportArgumentType`; ty/Pyrefly/Zuban same |
| `n11` | `requires_resistor(inconsistent)` | `Reified[ResistorSpec, BJTPorts]` is not `Resistor` | Pyright `reportArgumentType`: `P_co@Reified` is covariant, but `BJTPorts` is not a subtype of `NonPolarizedPorts`; mypy/ty/Pyrefly/Zuban reject with expanded alias |
| `n12` | `requires_divider_block(block_instance)` | Wrong block interface; recursive alias exactness | Pyright expands `BlockInstance[BJTPorts]` to `Reified[Block[BJTPorts], BJTPorts]` and reports both `D_co@Reified` and `P_co@Block` covariance failures; mypy/ty/Pyrefly/Zuban expand the same alias |

Representative exact diagnostics (required gates):

```text
// mypy 2.4.1, n01
.../cases/n01_spec_not_occurrence.py:9: error: Argument 1 to "requires_resistor"
has incompatible type "ResistorSpec"; expected
"Reified[ResistorSpec, NonPolarizedPorts]"  [arg-type]

// mypy 2.4.1, n06
.../cases/n06_block_ports_access.py:5: error: "Block[DividerPorts]" has no
attribute "ports"; maybe "_ports"?  [attr-defined]

// Pyright 1.1.414, n11
.../cases/n11_inconsistent_pair_not_exact_alias.py:9:23 - error: Argument of
type "Reified[ResistorSpec, BJTPorts]" cannot be assigned to parameter "value"
of type "Resistor" in function "requires_resistor"
  "Reified[ResistorSpec, BJTPorts]" is not assignable to
  "Reified[ResistorSpec, NonPolarizedPorts]"
    Type parameter "P_co@Reified" is covariant, but "BJTPorts" is not a
    subtype of "NonPolarizedPorts" (reportArgumentType)

// Pyright 1.1.414, n12
.../cases/n12_wrong_block_instance.py:9:28 - error: Argument of type
"BlockInstance[BJTPorts]" cannot be assigned to parameter "value" of type
"BlockInstance[DividerPorts]" in function "requires_divider_block"
  "Reified[Block[BJTPorts], BJTPorts]" is not assignable to
  "Reified[Block[DividerPorts], DividerPorts]"
    Type parameter "D_co@Reified" is covariant, but "Block[BJTPorts]" is not
    a subtype of "Block[DividerPorts]"
      "Block[BJTPorts]" is not assignable to "Block[DividerPorts]"
        Type parameter "P_co@Block" is covariant, but "BJTPorts" is not a
        subtype of "DividerPorts"
    Type parameter "P_co@Reified" is covariant, but "BJTPorts" is not a
    subtype of "DividerPorts" (reportArgumentType)
```

Pyright notes and caveats:

- `n06`, `n08`, and `n09` each produce a secondary strict-mode
  `reportUnknownMemberType` diagnostic on the same line as the attribute error
  (`Type of "ports"/"base"/"inductance" is unknown`). That is the normal strict
  consequence of accessing a missing attribute; it is not a separate false
  positive and the runner's line-set contract is satisfied. No suppression was
  added. If the harness later requires exact diagnostic counts/codes, these
  three lines would need an explicit expected-code mechanism.
- The inherited Pyright/ty/basedpyright run rejected `n03`/`n04` because `D`
  was invariant; the final run rejects them because the nominal definition
  types differ even with `D_co` covariant. This improves both correctness and
  the diagnostic reason. `n11` rejects because `P` is covariant but
  `BJTPorts` is unrelated to `NonPolarizedPorts`; it does **not** prove the
  pair could not exist.

`n07` also shows a typing boundary: `BlockBuilder.net` accepts `Port` values
only, so a specification cannot be passed where an endpoint is expected.

## 6. Runtime results

Exact runtime command:

```bash
UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T01-core-occurrences \
uv run python docs/experiments/T01-core-occurrences/runtime_probe.py \
  > docs/experiments/T01-core-occurrences/results/runtime.txt 2>&1
```

Exit status: **0**. Output:

```text
runtime: identity, path, alias, discrimination, and forged-pair assertions passed
```

Asserted behavior (all use independent expected values):

| Runtime area | Observed result |
|---|---|
| Two instantiations of one spec | `r1 is not r2`; occurrence and endpoint identities distinct; `r1.definition is spec is r2.definition` and `==`; paths `("R1",)`/`("R2",)`; endpoint equality is false |
| Two instantiations of one block | `left is not right`; occurrence, public `vin`/`out`/`gnd` identities, and descendant occurrence/endpoint identities distinct; both definitions are the same `divider` object; children names `R1`/`R2`; contextual paths `LEFT.R1`/`RIGHT.R1`; `endpoint_path` gives `LEFT.R1.a`/`RIGHT.R1.a` |
| Independent builds of equivalent blocks | `independent_one is not independent_two`; paths if instantiated with the same name `VD` are equal (`VD`, `VD.R1`, `VD.R1.a`) while occurrence/endpoint identities are distinct; descendant definitions are equal nominal `ResistorSpec`s; public endpoint identities distinct |
| Alias constructs | `Resistor` and `BlockInstance` are `typing.TypeAliasType`; calling either raises `TypeError`; `isinstance(r1, Resistor)` raises `TypeError`; all occurrences are runtime `Reified` instances (`type(r1) is type(inductor) is Reified`) |
| Discrimination | `isinstance(inductor, Reified)`, `isinstance(inductor.definition, InductorSpec)`, and `not isinstance(..., ResistorSpec)` work; `isinstance(r1.definition, ResistorSpec)` works; `isinstance(left.definition, Block)` works |
| Forged D/P rejection | Public `Reified("R1", spec, good_ports)` without the trusted token raises `ConstructionError`; `_make_reified("Q1", spec, forged_bjt_ports)` raises `PairingError` naming `NonPolarizedPorts`/`BJTPorts`; `_make_reified("BAD", divider, forged_bjt_ports)` raises `PairingError` naming `DividerPorts`; `_make_reified("X", object(), good_ports)` raises `PairingError` for no declared interface |

Important runtime observations:

- **Paths are separate from identity.** Equivalent builds produce the same
  contextual paths, but paths are not globally unique and are not identity.
  Identity is carried separately by occurrence/endpoint tokens. Cross-build
  identity isolation therefore does not depend on renaming.
- **Aliases are not constructors.** A `TypeAliasType` cannot be called as a
  constructor and cannot be used in `isinstance`. Runtime component
  discrimination must use the definition's nominal type (e.g. `ResistorSpec`)
  or an explicit domain contract, not `isinstance(value, Resistor)`. The
  generic `Reified` class only identifies that an object is an occurrence.
- **Block definition equality is not semantic equivalence.** Because
  `DividerPorts` contains `Port`s whose equality includes the identity token,
  two independently built `voltage_divider` definitions compare unequal
  (`independent_one != independent_two`) even though their paths, topology, and
  specs are equivalent. `==` on `Block`/`Reified` values is therefore an
  identity-sensitive dataclass equality, not a circuit-equivalence relation;
  see §8.
- **The pairing check is a nominal container check.** It verifies
  `type(ports) is declared_port_type(definition)`. It does not inspect endpoint
  scope, builder membership, or shape, and exact type equality rejects
  subclasses of interface containers. Those are deliberate scope boundaries,
  not evidence of builder scope validation.

## 7. Variance mechanisms and alternative representation probes

Saved evidence: `results/variance-inference.txt` and `results/nominal-instance.txt`.
Probe invocations used the same per-tool flags as `run_checkers.py`; Zuban
requires absolute `PYTHONPATH`/`MYPYPATH` entries in this environment, so probe
commands passed absolute task paths.

### 7.1 Variance mechanisms

`probes/variance_inference.py` isolates four covariance patterns behind
function boundaries. Only the PEP 695 frozen-dataclass case diverges:

| Mechanism | mypy 2.4.1 | Pyright 1.1.414 | ty 1.5.0 | basedpyright 1.40.2 | Pyrefly 1.5.3 | Zuban 0.11.2 |
|---|---|---|---|---|---|---|
| PEP 695 protocol (`class C[P](Protocol): @property def ports(self) -> P`) | pass | pass | pass | pass | pass | pass |
| PEP 695 class with read-only property | pass | pass | pass | pass | pass | pass |
| Explicit covariant TypeVar frozen dataclass | pass | pass | pass | pass | pass | pass |
| PEP 695 frozen dataclass field (`@dataclass(frozen=True) class F[P]: ports: P`) | pass | **reject** | **reject** | **reject** | pass | pass |

Observed divergence at `probes/variance_inference.py:56`:

```text
Pyright: ...:56:25 - error: Argument of type "Pep695Frozen[Ports]" cannot be
assigned to parameter "value" of type "Pep695Frozen[object]" ...
Type parameter "P@Pep695Frozen" is invariant, but "Ports" is not the same as
"object" (reportArgumentType)

ty: error[invalid-argument-type]: Argument to function `takes_pep695_frozen`
is incorrect ... `Pep695Frozen` is invariant in its type parameter
```

Mypy, Pyrefly, and Zuban accept the same PEP 695 frozen-dataclass covariance
(exit 0 on the probe). Pyright, ty, and basedpyright reject it. This is why
`Reified` and `Block` do **not** use PEP 695 automatic variance for their
frozen dataclass parameters: relying on it would pass mypy but fail the
required Pyright gate and ty. Explicit covariant TypeVars pass all six.

### 7.2 Recursive alias vs nominal alternative

`probes/nominal_instance.py` compares:

- the actual model's recursive alias `BlockInstance[P] = Reified[Block[P], P]`
  (instantiated through `BlockBuilder`), and
- a local nominal `NominalBlockInstance[P]` dataclass with `definition`/`ports`
  and a nominal `Definition` factory.

Both pass all six checkers (exit 0), and both satisfy `Connectable[P]` and
preserve `P` through `extract_ports`. The recursive alias therefore works in
all current tools and was kept; a nominal class is a viable fallback if a
future checker regresses on recursive aliases, without changing the builder
contract.

## 8. Independently judged conclusions

### 8.1 Spec requirements supported by evidence

1. **Complete alias inference works.** From `Definition[Resistor]` (concrete or
   erased with known `P`), builder inference produces `Resistor` with
   `ResistorSpec` and `NonPolarizedPorts` members in all six tools. `assert_type`
   confirms exact preservation of composite interfaces and repeated calls.
2. **Variance is achieved where required.** `Connectable`, `Definition`,
   `Reified` (both `D` and `P`), `Block`, and `BlockInstance` are covariant in
   the tested directions under both required gates and all four informational
   tools. `Reified` D covariance also works through structural protocol
   constraints (`HasResistance`), matching §8.5's intent.
3. **Definitions are not occurrences or endpoints.** Specs/definitions are
   rejected as occurrences, as `Connectable`, and as `Port` endpoints.
4. **Uninstantiated blocks are not connectable.** `Block[P]` is rejected by
   `Connectable[P]` consumers and has no public `.ports` attribute (only a
   private `_ports` template); instantiated `BlockInstance[P]` is accepted and
   preserves `P` through `.definition`, `.ports`, and `extract_ports`.
5. **Nominal exactness is preserved.** Wrong component aliases and the erased
   `Connectable[NonPolarizedPorts]` form are rejected by exact alias consumers.
   Wrong block interfaces are rejected through the recursive alias. This meets
   §15.2's explicit "do not claim beyond tested mechanism" boundary: tests
   check the exact aliases and interfaces they exercise.
6. **Third-party definitions and generic factories are viable.** A third-party
   nominal occurrence/definition pair works through the structural
   `Definition[I]` protocol; erased `Definition[Connectable[P]]` boundaries
   retain `P`; a generic `Factory[I]` protocol and adapter work without builder
   changes.
7. **Nominal `Block` subclassing and independent occurrence types work.**
   `DividerBlock(Block[DividerPorts])` is accepted and yields
   `BlockInstance[DividerPorts]`; an independently typed definition returning a
   nominal `NamedDividerOccurrence` preserves that occurrence type. No builder
   changes are needed.
8. **Runtime identity and deterministic paths are separate.** Fresh
   occurrences/endpoints, equal nominal definitions, contextual paths, and
   cross-build isolation all hold in the runtime probe. Aliases are correctly
   non-constructors/non-classes; discrimination by definition type works.
9. **Inconsistent D/P annotations are not statically forbidden.** Case 07
   shows `Reified[ResistorSpec, BJTPorts]` is accepted as an annotation by all
   six tools; `n11` shows it is rejected where the exact `Resistor` alias is
   required. Runtime construction rejection (`ConstructionError`/`PairingError`)
   is therefore necessary, not optional.

### 8.2 Viable strategies

- **Represent occurrences as a generic frozen dataclass** with explicit
  covariant `D_co`/`P_co` and public `TypeAliasType` aliases. This preserves
  nominal aliases, definition type, interface type, and variance in all tested
  tools.
- **Represent block instances with the recursive alias**
  `type BlockInstance[P] = Reified[Block[P], P]`. It works in all six tools,
  expands correctly in diagnostics, and keeps variance. Keep the nominal class
  alternative as a documented fallback.
- **Use a method on definitions** (`Definition.instantiate`) as the primary
  creation hook; a generic factory protocol/adapter is a viable alternative
  and can be adapted with a small `FactoryDefinition[I]` wrapper while keeping
  builder inference. The method protocol is the smaller public surface.
- **Use PEP 695 for protocols** (`Connectable`, `Definition`) and for
  read-only-property generic classes; use explicit covariant TypeVars for
  frozen-dataclass generic classes (`Reified`, `Block`) to satisfy Pyright/ty.
- **Separate runtime pairing from public construction.** Keep the public
  `Reified` constructor guarded and expose only definition hooks; validate the
  nominal port container at construction. Pairing metadata (`declared_port_type`)
  should remain an internal contract, not part of the documented public
  `Definition` protocol.
- **Separate identity tokens from path strings.** Contextual paths are useful
  for deterministic addresses/diagnostics; equality, hashing, and isolation
  must use scoped identity tokens, not names or paths.

### 8.3 Compromises made in the prototype

- **Explicit covariance instead of PEP 695 auto-variance on dataclasses.**
  Required by the measured Pyright/ty disagreement; spec explicitly permits an
  explicit covariant TypeVar when checker inference requires it.
- **`declared_port_type()` on definitions.** Added to validate D/P pairing
  without protected-attribute access or suppressions. It is not in the spec's
  minimal `Definition` protocol and should be treated as internal
  construction metadata, or replaced by a private trusted registry.
- **Exact container type check for pairing.** `type(ports) is expected` is
  simple and predictable, but rejects subclasses of a nominal interface
  container. If interface inheritance is desired, the pairing contract needs a
  deliberate subclass policy.
- **Minimal hierarchy retention.** `Reified.children` stores instantiated
  children so the runtime probe can inspect descendants; it is not a validated
  graph, and `Net` values are not retained in `Block`. Full topology and
  validation are out of T01 scope.
- **`py.typed` marker.** Needed for the local prototype module to satisfy
  Pyright's `reportMissingTypeStubs` under the shared strict config when
  resolved through `PYTHONPATH`. It declares inline typing; it is not a
  diagnostic suppression. A harness policy for task-local modules (e.g.
  adding task directories as project paths) would avoid per-task markers.

### 8.4 Genuine limitations and unresolved questions

1. **No static exclusion of arbitrary inconsistent D/P pairs.** Python's type
   system has no dependent relationship between `D` and `P`; a plugin would be
   required to reject `Reified[ResistorSpec, BJTPorts]` at the annotation site.
   The runtime pairing check rejects construction, but the check relies on
   Python privacy (`_trusted` token/`_make_reified` hook) and is not a security
   boundary. A production API should hide the token/constructor more strongly
   (e.g. module-private classmethod plus a construction token owned by the
   definition implementation) or accept this as a trusted-library compromise.
2. **Pairing checks only nominal container type.** It does not validate endpoint
   provenance, builder membership, interface shape, or that a `Block`'s exposed
   ports came from its own `expose` calls. Public `Port(...)` construction is
   possible. Scope/foreign-endpoint validation belongs to the builder/graph
   work (T07, §12).
3. **`Block` equality is not semantic equivalence.** Independent equivalent
   builds compare unequal because `Port` equality includes identity. The spec
   requires deterministic addresses and isolated identities, not Python `==`
   semantics, but a production design must decide how definitions compare for
   caching, deduplication, or inspection. Recommend separating template/nominal
   interface values from scoped identity tokens, or defining an explicit
   structural equivalence operation rather than relying on dataclass `==`.
4. **Path helper is not validation.** `endpoint_path` joins occurrence path and
   endpoint name; it does not verify that the endpoint belongs to that
   occurrence. Likewise, contextual paths collide across independent builds by
   design; they must not be used as global identifiers.
5. **Detached instances are possible.** Calling `spec.instantiate(name)`
   directly returns a valid `Reified` occurrence outside any builder; the
   builder does not mark it registered. The spec allows detached instances if
   they cannot be wired from arbitrary scopes, but this prototype has no scope
   enforcement, so cross-scope wiring and registration invariants are untested.
6. **Inheritance/variance edge cases not covered.** PEP 695 frozen-dataclass
   variance diverges across tools; explicit covariance avoids it here. Nominal
   subclasses of port containers are rejected by exact pairing, and no
   `PortVector`/literal-width or advanced structural interface constraints are
   tested here. Causal effects of future checker upgrades on recursive aliases
   are unknown; the nominal alternative probe is the fallback.
7. **Runtime hierarchy is minimal.** `voltage_divider` creates two child
   occurrences and three exposed port names, but `Net`/`expose` bindings and
   topology are not stored/validated, so §14.1's full net contract is not
   established by this task. `Block.children` is a flat tuple of child
   occurrences for inspection; no multi-level traversal API is implemented.
8. **The pairing metadata is public on definition classes.** `declared_port_type`
   can be called by consumers and could be overridden by subclasses. It is an
   internal mechanism in this prototype; production should either document it
   as trusted definition metadata or keep it private through a module registry.
9. **Harness reason granularity.** The shared runner compares diagnostic line
   sets, not codes or reasons. Manual review confirmed reasons; Pyright's
   secondary `reportUnknownMemberType` diagnostics for missing attributes would
   need an explicit expected-code mechanism if the harness contract tightens.
10. **Not verified:** any behavior under plugins, non-3.14 Python, real
    `dimensional` specs, serialization, graph traversal, or other downstream
    adapters. The `float` resistance placeholder and minimal interfaces mean
    no electrical or dimensional correctness claim is made.

## 9. Recommended public signatures and representation

Recommended v0.1 shape, based on the evidence above:

```python
D_co = TypeVar("D_co", covariant=True)
P_co = TypeVar("P_co", covariant=True)

class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...

class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...

@dataclass(frozen=True)
class Reified(Generic[D_co, P_co]):
    name: str
    definition: D_co
    ports: P_co
    # scoped identity/path metadata; read-only public surface

type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type Diode = Reified[DiodeSpec, DiodePorts]
# ... other public aliases; aliases document types, not constructors

type BlockInstance[P] = Reified[Block[P], P]

@dataclass(frozen=True)
class Block(Generic[P_co]):
    _ports: P_co
    # private template/hierarchy; no public .ports
    def instantiate(self, name: str) -> BlockInstance[P_co]: ...

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
    def net(self, name: str, *endpoints: Port) -> Net: ...
    def expose(self, net: Net) -> Port: ...
    def build[P](self, *, ports: P) -> Block[P]: ...

def extract_ports[P](connectable: Connectable[P]) -> P: ...

@dataclass(frozen=True)
class ResistorSpec:
    resistance: Resistance
    tolerance: float | None = None
    rated_power: Power | None = None
    def instantiate(self, name: str) -> Resistor: ...   # trusted definition hook
```

Recommendations:

- Keep `Definition` minimal (`instantiate` only). If runtime pairing metadata
  is needed, keep it internal/trusted or on a separate internal protocol; do
  not make it part of the user-facing `Definition` contract.
- Prefer explicit covariant TypeVars on `Reified` and `Block`; PEP 695
  automatic variance is acceptable for `Connectable`/`Definition` and
  read-only-property classes, but not for frozen-dataclass fields across the
  required checkers.
- Keep `BlockInstance[P]` as the recursive alias unless a checker regression
  forces a nominal class; the nominal alternative preserves the same builder
  contract and was verified alongside it.
- Guard `Reified` construction so no public unchecked `Reified[D,P]` factory
  can make arbitrary pairs authoritative. Validate the declared nominal port
  container at construction; keep scope/builder validation in the builder/graph
  layer.
- Treat `ResistorSpec`/`Resistor` and other pairs as distinct concepts:
  definitions are values/specs, aliases are reified occurrence types, and
  runtime discrimination uses the definition type or an explicit domain
  contract—not `isinstance(value, Resistor)`.
- Separate contextual address strings from scoped identity tokens, and decide
  an explicit definition-equivalence API instead of relying on dataclass `==`
  over `Port` values.
- Keep the method-based builder/factory interface; factory protocols are a
  viable alternative but add indirection for the same inference result.

## Appendix A — Probe commands

The probes were run directly (not as part of the marked fixture suite) with
the same per-tool flags as [`../run_checkers.py`](../run_checkers.py). With
`R=/home/calsaverini/src/spicelabs` and
`T=$R/docs/experiments/T01-core-occurrences`:

```bash
# variance probe (mypy shown; other tools use the runner's equivalent flags)
PYTHONPATH="$T" MYPYPATH="$T" "$R/docs/experiments/.tools/bin/mypy" \
  --config-file /dev/null --python-version 3.14 --strict --no-error-summary \
  --show-error-codes --no-color-output \
  --cache-dir "$R/docs/experiments/.cache/mypy" \
  "$T/probes/variance_inference.py"

# Pyright/basedpyright:
#   --project "$R/docs/experiments/pyrightconfig.json" --pythonversion 3.14
#   --pythonpath "$R/docs/experiments/.tools/bin/python" --level error "$T/probes/..."
# ty: check --python-version 3.14 --python "$R/.venv" --no-progress "$T/probes/..."
# Pyrefly: check --python-version 3.14 --python-interpreter-path "$R/.venv/bin/python" --summary=none ...
# Zuban: check --config-file /dev/null --python-version 3.14 --strict
#   --no-error-summary --show-error-codes ...
```

Outputs are stored in `results/variance-inference.txt` and
`results/nominal-instance.txt`. For Zuban, absolute `PYTHONPATH`/`MYPYPATH`
entries were required; the shared runner supplies resolved absolute paths.
