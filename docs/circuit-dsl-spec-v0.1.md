# Spicelab Circuit DSL Specification

**Version:** 0.1 (design specification)  
**Status:** Approved design decisions; proposed public API, subject to a typing-only conformance prototype  
**Target:** Python 3.14, embedded DSL, `dimensional` physical quantities  
**Scope:** Circuit declaration language and its public type system. No simulator, layout engine, optimizer or other adapter implementation.

This specification records the results of the design discussion. It is intended to be sufficient for an implementer who has not read that discussion. The repository constitution remains authoritative for scientific integrity, architectural boundaries and working rules. This document deliberately establishes semantics before selecting internal representations or algorithms.

**Reading conventions.** MUST, MUST NOT, SHOULD and MAY denote requirements, prohibitions, recommendations and permissions. Python snippets describe the intended public interface. Many are partial API declarations or future acceptance fixtures: they do not purport to be currently executable against Spicelab. Examples use ellipses only for omitted implementations or explicitly unspecified inputs, never as actual electrical components. Electrical examples establish topology and interface intent, not independent verification of performance or safe physical operation. All named specs and ports below refer to the proposed component library, not to existing implemented code.

## 1. Purpose and non-goals

The language is an embedded, typed Python DSL for describing electronic circuits independently of what a consumer will do with them. A circuit declaration describes component specifications, scoped occurrences, electrical terminal connectivity, hierarchical block interfaces and relevant intrinsic electrical properties.

The same declaration MUST be consumable by independent applications that perform:

- SPICE simulation and measurement.
- Monte Carlo simulation and uncertainty analysis.
- Parameter or topology optimization.
- Breadboard, perfboard and PCB realization.
- Schematic/netlist inspection and export, including KiCad.
- Other future interpretations without requiring changes to the core DSL solely to support a backend.

The DSL MUST remain independent of simulator APIs, netlist syntax, plotting, layout geometry, inventory services, solver settings, distributions used by experiments, and export formats. Abstract and physically unrealizable components MAY appear in valid circuit descriptions. A consumer must distinguish an unsupported circuit from an invalid declaration.

Use ordinary Python for function definitions, imports, control flow, type annotations and arithmetic involving `dimensional` quantities. No new parser, custom interpreter or domain-specific control-flow language is required.

Example:

```python
from dimensional import kOhm

divider = voltage_divider(
    ResistorSpec(10 * kOhm),
    ResistorSpec(22 * kOhm),
)

# Illustrative downstream API only:
# simulate(divider, scenario=...)
# monte_carlo(divider, variations=..., measurements=...)
# optimize(voltage_divider, parameter_space=..., objectives=...)
# plan_breadboard(divider, substrate=..., inventory=...)
# export_kicad(divider, physical_realization=...)
```

Nothing in the divider declaration depends on these consumers. A source that is genuinely part of a circuit may be a component of the declaration; a source that merely stimulates the device under test belongs to the containing circuit or the experiment.

Non-goals for v0.1 include a SPICE replacement, physical CAD engine, GUI editor, symbolic algebra language, probabilistic language, a circuit equivalence prover, electrical safety verifier and automatic part selection. The DSL does not guarantee that a circuit operates correctly, converges in simulation, is manufacturable, or is electrically safe.

## 2. Domain vocabulary

| Term | Meaning | Example |
|---|---|---|
| Definition | Reusable prescription of a primitive or composite design; not an electrically connected occurrence | `ResistorSpec(10*kOhm)`, `voltage_divider(...)` |
| Component specification | Value object describing a primitive component's relevant characteristics | Resistance, tolerance, rated power |
| Occurrence / instance | A specific, named realization of a definition within a block's scope | `R1`, `VD1` |
| Reification | Explicit operation creating a fresh occurrence of a definition | `b.instantiate("R1", spec)` |
| Terminal / endpoint | Connectable point belonging to an occurrence; identified in its scope | `r1.ports.a` |
| Port | An interface-visible electrical connection point. In an instance it is a usable endpoint; in a definition, its binding describes what to expose | `vd1.ports.vin` |
| Electrical interface | A typed collection of externally available ports with names and optionally additional structural information | `DividerPorts`, `DACPorts[Literal[8]]` |
| Net | Explicit local electrical junction comprising a group of endpoints | `b.net("out", r1.ports.b, r2.ports.a)` |
| Exposed port / export | A public interface entry bound to a local net | `b.expose(out)` |
| Block | Reusable composite definition containing local occurrences, nets, explicit open terminals and interface bindings | Voltage divider, amplifier |
| Block instance | Occurrence of a block exposing exactly its declared public interface | `b.instantiate("VD1", divider)` |
| Local name | Identifier unique in an applicable local namespace | `R1`, `out` |
| Hierarchical address | Deterministic path identifying an occurrence, net or terminal within a circuit | `VD1.R1.a` |
| No-connect | Explicit assertion that an endpoint is intentionally left unconnected in that block | `b.no_connect(device.ports.optional)` |
| Parameter | Typed input to a definition factory, possibly shared by multiple specifications | `r: Resistance` |
| Physical component | Manufactured item, package, lot or device allocated to a logical design | A resistor selected from inventory |
| Interpretation | Downstream mapping from the declared circuit to a consumer's representation | SPICE model or layout |

The distinction between definition and occurrence applies universally, including integrated circuits, abstract primitives and composite blocks. A physical pin number is not a logical port name unless the relevant component definition deliberately gives it that semantics. A logical two-terminal specification can exist without a known physical package, model or supplier.

Convention: use singular `Port` for the public endpoint/binding handle described in section 5; use `ports` for an occurrence's typed interface; use `net` for a local junction. Do not use these words interchangeably.

```python
r = ResistorSpec(10 * kOhm)  # Definition, not an endpoint.
with BlockBuilder() as b:
    r1 = b.instantiate("R1", r)
    r2 = b.instantiate("R2", r)
    # r1 and r2 have different terminal identities.
    n = b.net("junction", r1.ports.b, r2.ports.a)
```

This example intentionally omits finalization: the remaining terminals must be handled before a valid finalized block can result.

## 3. Core semantic primitives

The language has a small core:

1. Definitions of primitive and composite connectable entities.
2. Explicitly named occurrences of those definitions.
3. Typed electrical interfaces comprising terminal references.
4. Local nets grouping occurrence endpoints.
5. External interface bindings from public port entries to local nets.
6. Explicit no-connect declarations.
7. Finalized immutable composite definitions.

A block is not a simulator, SPICE subcircuit file or physical placement. Its semantics are hierarchical local declarations plus explicit public bindings.

### 3.1 Public authoring surface

The following API is normative in intent; exact Python declaration details remain subject to the type-checking proof of concept (§15 and §16).

```python
class BlockBuilder:
    def instantiate[I](
        self, name: str, definition: Definition[I]
    ) -> I: ...

    def net(self, name: str, *endpoints: Port) -> Net: ...

    def no_connect(self, endpoint: Port) -> None: ...

    def expose(self, net: Net) -> Port: ...

    def build[P](self, *, ports: P) -> Block[P]: ...

    # A context manager may establish construction lifetime;
    # exiting alone never implicitly builds or returns a block.
```

The context manager contains local construction state. The returned definition has immutable semantics independent of construction order except where order is explicitly meaningful (for example, the order of entries in a digital bus). The builder MUST NOT use global net registries or module-global construction state for connectivity. Finalization MUST validate the local block before returning a definition. Repeated builds may produce equivalent definitions without being the same Python object.

```python
@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port

def voltage_divider(top: ResistorSpec, bottom: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", top)
        r2 = b.instantiate("R2", bottom)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)
        return b.build(ports=DividerPorts(
            vin=b.expose(vin),
            out=b.expose(out),
            gnd=b.expose(gnd),
        ))
```

The core does not prescribe adjacency lists, a graph library, union-find, ASTs, serialization formats, or internal ID assignment mechanisms. Those are implementation decisions. The semantics require that equivalent hierarchical connectivity can be interpreted reproducibly.

## 4. Definitions, occurrences and identities

### 4.1 Definitions versus occurrences

A definition describes something that can be instantiated. Definitions MUST be safely reusable. A new occurrence MUST be created on every successful explicit instantiation, even when the same definition value is passed twice.

```python
spec: ResistorSpec = ResistorSpec(10 * kOhm)
r1: Resistor = b.instantiate("R1", spec)
r2: Resistor = b.instantiate("R2", spec)

assert r1.definition == r2.definition
assert r1.ports.a != r2.ports.a  # semantic identity, not object-id comparison
```

The expression `ResistorSpec(...)` never creates a connected resistor. The public alias `Resistor` denotes a reified occurrence type, not the constructor of its specification. Do not implicitly instantiate during connection. No alias creates a separate runtime class by itself.

```python
# Invalid: a definition has no usable occurrence endpoints.
b.net("wrong", spec, r1.ports.a)
```

Definitions SHOULD be immutable value descriptions where practical. Occurrence identity is distinct from specification equality; two equal specifications do not imply equal occurrences. Composite definitions may contain locally scoped declaration occurrences, but instantiation in a parent provides an independent occurrence whose descendant addresses are independently scoped.

### 4.2 Identity rules

- Occurrence names MUST be unique within their block's occurrence namespace. Net names MUST be unique within their block's net namespace. Port/interface members have their own namespace.
- Instantiation of the same definition multiple times MUST produce distinct occurrence identities and distinct exposed endpoint identities.
- A hierarchical address MUST identify a specific occurrence or endpoint deterministically for equivalent constructions with the same explicit names/interface paths. A user-visible path is contextual to its root circuit, not a globally unique identifier across builds.
- Independently built circuits MUST NOT accidentally share connectable endpoint identity, even if they have identical addresses and specifications.
- Direct endpoint references MUST belong to the builder's local scope; references from other builders or from descendants are not valid local connection targets. Cross-block connectivity is through public block ports.
- Inspection MAY retrieve internal definitions, endpoints or net addresses using a read-only, scoped traversal interface. Inspection does not grant permission to wire a private endpoint from another scope.
- No identity is inferred from equal electrical quantities, object equality, same local names, model names, or package labels.

```python
d = voltage_divider(ResistorSpec(10*kOhm), ResistorSpec(10*kOhm))
with BlockBuilder() as b:
    left = b.instantiate("LEFT", d)
    right = b.instantiate("RIGHT", d)
    # The descendants LEFT.R1 and RIGHT.R1 are distinct occurrences.
    # Public connectivity is via left.ports and right.ports.
```

A component in a physical inventory is a third concept. A circuit occurrence may later be allocated a particular lot, manufactured device, package or physical footprint by a consumer. Allocation must not retroactively mutate the logical circuit definition.

## 5. Electrical interfaces and ports

### 5.1 Typed interface values

Electrical interfaces are typed, immutable descriptions of public connection points. Interface names carry domain intent, not implicit connectivity. Logical terminal names are chosen for electrical meaning (e.g. `base`, `anode`, `positive`) rather than a vendor's physical package numbering.

A generic two-terminal protocol expresses connectivity independent of polarity:

```python
from dataclasses import dataclass
from typing import Protocol

class TwoTerminalPorts(Protocol):
    @property
    def terminals(self) -> tuple[Port, Port]: ...

@dataclass(frozen=True)
class NonPolarizedPorts:
    a: Port
    b: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.a, self.b

@dataclass(frozen=True)
class PolarizedPorts:
    positive: Port
    negative: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.positive, self.negative

@dataclass(frozen=True)
class DiodePorts:
    anode: Port
    cathode: Port

    @property
    def terminals(self) -> tuple[Port, Port]:
        return self.anode, self.cathode

@dataclass(frozen=True)
class BJTPorts:
    base: Port
    collector: Port
    emitter: Port
```

`NonPolarizedPorts`, `PolarizedPorts` and `DiodePorts` are nominally distinct interface types. They structurally satisfy `TwoTerminalPorts`. A diode does not become a polarized capacitor because it has distinguishable terminals. Exposing a pair via `terminals` does not imply the two may safely be interchanged. Port direction, terminal polarity, intended signal role and allowed voltage range are different concepts. The language MUST NOT impose digital-style directionality on analog connectivity. Optional port role refinements may be introduced only when actual use cases require them.

### 5.2 Expose a local net as an interface entry

A public block port binds to a local net. Multiple distinct public entries MAY expose the same net. A net and a port are not interchangeable types.

```python
@dataclass(frozen=True)
class PassThroughPorts:
    vin: Port
    vout: Port
    gnd: Port

power = b.net("power", c1.ports.a)
ground = b.net("ground", c1.ports.b)
return b.build(ports=PassThroughPorts(
    vin=b.expose(power),
    vout=b.expose(power),
    gnd=b.expose(ground),
))
```

`b.expose(net)` creates a declaration-side interface binding handle, not a new electrical component and not a new electrically distinct net. The builder MUST retain the intended binding. `build` MUST validate that each public handle is an export of a net in that local builder and that interface members can be enumerated and remapped on instantiation. Multiple entries bound to the same local net MUST remain equivalent when interpreted.

On instantiation, the block exposes fresh occurrence-scoped endpoint handles in the same public interface type. The uninstantiated `Block[P]` MUST NOT itself satisfy `Connectable[P]` merely by exposing a template interface. A `Port` handle can have a construction-side export role or an instantiated endpoint role; the proposed v0.1 surface uses the same nominal annotation in interface dataclasses to avoid a type-mapping mechanism. A local net accepts only actual local occurrence endpoints, not bare export handles or `Net` objects. Role/scope checks MUST enforce this at runtime. A stronger static separation between declaration-side bindings and occurrence endpoints is an open design item, not a requirement to invent associated types or metaprogramming.

```python
# Incorrect: export is not a child occurrence endpoint.
n = b.net("n", r1.ports.a)
exported = b.expose(n)
b.net("other", exported)  # Reject during builder validation.
```

### 5.3 Fixed and variable-length interfaces

An electrical interface may expose a collection of ports, including parameterized cardinalities. The reference representation is an immutable typed port vector:

```python
@dataclass(frozen=True)
class PortVector[P, N: int]:
    width: N
    ports: tuple[P, ...]

    def __post_init__(self) -> None:
        if type(self.width) is not int or self.width < 1:
            raise ValueError("Width must be a positive integer")
        if len(self.ports) != self.width:
            raise ValueError("Port-vector cardinality mismatch")

@dataclass(frozen=True)
class DACPorts[N: int]:
    bits: PortVector[Port, N]  # explicitly MSB first in reference ladder
    out: Port
    gnd: Port
```

The intended type strategy is literal integer generics: `PortVector[Port, Literal[8]]` states an eight-port interface, whereas `PortVector[Port, int]` states unknown/arbitrary width. The runtime constructor MUST validate width and count; the type system does not prove tuple length from an integer literal. Order is significant. Interfaces can contain immutable tuples and supported typed port vectors; traversal MUST preserve their order and nesting. Any additional containers must have explicitly documented traversal rules. Unknown/mutable or cyclic interface containers must not silently omit ports.

```python
def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None:
    ...

def accepts_any_dac[N: int](dac: Connectable[DACPorts[N]]) -> N:
    return dac.ports.bits.width
```

A generic coupling function taking two `PortVector[P, N]` values MUST also validate matching actual widths, because inference can widen N. No dependent arithmetic over widths or general type-level array length solver is required.

## 6. Nets and connectivity rules

A net denotes a local electrical junction, not a directed edge, physical trace, simulator node identifier, voltage source, or ground. Several terminals on a net are electrically connected. The complete circuit's electrical connectivity is the equivalence relation implied by all local net memberships and hierarchical public port bindings. Local net declarations form disjoint groups of local occurrence endpoints. Local names do not assert global electrical separation.

### 6.1 Local rules

- Each explicitly declared local net has one or more distinct local occurrence endpoints. A singleton is valid, including an exposed connection or intentionally named local node.
- Every terminal of each immediate child occurrence MUST appear in exactly one declared local net or exactly one explicit no-connect declaration upon finalization.
- A terminal MUST NOT appear in two distinct local nets. Repeating the same endpoint within one declaration MUST be rejected (the default avoids silently accepting duplicate data).
- No-connect and net membership are mutually exclusive. No-connect means intentional open at this scope, not a dangling authoring omission.
- A port may expose a one-endpoint net; there is no requirement that an exported net already have two physical peers. A unconnected external port in a containing circuit may be deliberately marked no-connect.
- Net names MUST NOT imply connectivity or voltage. Any simulator reference selection is external.
- An invalid local declaration is rejected rather than implicitly merged. Later hierarchical equivalence is legitimate and is not a duplicate local assignment.

```python
n = b.net("shared", r1.ports.a, r2.ports.a, r3.ports.a)
b.no_connect(device.ports.aux)
# A same-named net elsewhere is unrelated.

# Invalid: overlapping local declarations.
b.net("first", r1.ports.b)
b.net("second", r1.ports.b, r2.ports.b)
```

### 6.2 Hierarchical equivalence

Suppose a decoupling block exposes `vin` and `vout` bound to the same internal net. Its parent connects those ports to distinct local net groups:

```python
b.net("supply_side", source.ports.positive, decoupler.ports.vin)
b.net("load_side", decoupler.ports.vout, load.ports.a)
```

The groups are electrically continuous through the block's interface bindings. Distinct public port names and distinct local net names do not necessarily imply distinct effective nets. This situation MUST NOT be rejected merely because the two parent nets collapse under interpretation. Consumers MUST preserve the resulting electrical equivalence; the DSL preserves local hierarchy. Flattening or canonicalization for a concrete electrical model is a consumer responsibility. Shared backend-agnostic traversal or connectivity utilities are allowed later if justified; no specific flattening algorithm is specified.

### 6.3 Explicit absence of globals

```python
amp1 = b.instantiate("A1", amplifier_definition)
amp2 = b.instantiate("A2", amplifier_definition)
# They do NOT share a global gnd.
b.net("common_return", amp1.ports.gnd, amp2.ports.gnd)
```

Names like GND, VCC, REF and supply roles create no implicit electrical connection, supply stimulus, or absolute potential. A circuit may be floating; a consumer needing a reference MUST require one or report a missing reference.

## 7. Hierarchical composition

A primitive occurrence and a composite occurrence are both connectable through typed electrical interfaces. A block's public interface is intentionally independent of its internal realization. A containing circuit connects public child endpoints to local nets, not directly to child internals.

```python
def cascaded_dividers(
    first: Block[DividerPorts],
    second: Block[DividerPorts],
) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        a = b.instantiate("A", first)
        c = b.instantiate("B", second)
        vin = b.net("vin", a.ports.vin)
        b.net("middle", a.ports.out, c.ports.vin)
        out = b.net("out", c.ports.out)
        gnd = b.net("gnd", a.ports.gnd, c.ports.gnd)
        return b.build(ports=DividerPorts(
            vin=b.expose(vin), out=b.expose(out), gnd=b.expose(gnd)
        ))
```

This is a cascaded topology, not an assertion that two unloaded-divider gains multiply. Loading and actual operation are consumer-level analysis.

Hierarchical composition MUST support arbitrary finite nesting, repeatable instantiation, feedback, arbitrary branching and blocks that expose aliased nets. Cycles in electrical connectivity are legal (oscillators and feedback circuits require them). A recursively infinite definition expansion or cyclic structural containment with no finite occurrence graph is invalid. Iteratively generated finite structures are legal.

An expected interface may be nominal or structural. A different implementation of a block may be substituted when it satisfies the consumer's type requirements. Interface compatibility does not imply electrical equivalence, equal port-alias relations, equal performance, correct ratings, or safe use.

```python
def oscillator(timer: Definition[Connectable[Timer555Ports]]) -> Block[AstablePorts]:
    # Simplified signature: the full factory has additional parameters (§14).
    ...
```

The common interface allows an integrated 555, a functional hierarchy and a transistor-level composite to be used through the same construction pattern. Their electrical models remain distinct. A true behavior-preserving substitution requires additional evidence; a function that simply takes two generic arguments with the same type variable is insufficient because inference can widen the type variable.

## 8. Public type system

The type system should use a small collection of expressive generic abstractions rather than specialized class hierarchies for every electrical capability. The target is ordinary Python 3.14 typing, compatible with both mypy and Pyright without mandatory custom type-checker plugins. Precise inference must not be obtained at the expense of soundness.

The signatures and typing fixtures in this section are target contracts. A typing-only prototype MUST verify them under the workspace's supported checker versions before committing to public class implementations. If a requirement cannot be expressed, the implementer must report the limitation and propose the smallest compatible adjustment, not erase the type information with `Any`, unchecked casts or blanket ignores.

### 8.1 Connectable[P]

A connectable object exposes an occurrence-scoped electrical interface of type P. This is a structural protocol, independent of component technology or implementation.

```python
class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...
```

P is intended to be covariant. Use read-only properties, immutable interface values, and an explicit covariant TypeVar if required by checker inference. A specification or uninstantiated block does not satisfy this protocol. A caller may depend only on connectivity, without even requiring a specific occurrence class.

```python
def inspect_ports[P](c: Connectable[P]) -> P:
    return c.ports

def requires_two_terminals(c: Connectable[TwoTerminalPorts]) -> None:
    first, second = c.ports.terminals
```

### 8.2 Definition[I]

A definition is parameterized by the **instance type it can produce**. Defining it only over P would lose nominal component information when instantiated. I is a type, not an instance value.

```python
class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...

class BlockBuilder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I: ...
```

This is a minimal candidate mechanism for expressing the association; the generic bound may be expressed differently if required by mypy/Pyright. The callable definition hook creates a fresh occurrence, and the builder owns registration, local uniqueness and scope validation. Direct invocation of the hook is not a supported alternative to registering a child with its builder; if the implementation permits detached instances they are not connectable from arbitrary scopes. The exact scope-allocation mechanism is an implementation detail. Whether the hook is literally an instance method or a private typed factory is less important than preserving I in the public builder API. A definition may not manufacture a false instance type via casts.

```python
spec = ResistorSpec(10*kOhm)
r = b.instantiate("R1", spec)
assert_type(r, Resistor)
assert_type(r.ports, NonPolarizedPorts)
```

I is intended to be covariant because the definition produces I rather than consuming it.

### 8.3 Reified[D, P]

Each primitive occurrence carries both its definition type D and interface type P. The generic implementation supports reuse without a distinct runtime class for every component.

```python
@dataclass(frozen=True)
class Reified[D, P]:
    name: str
    definition: D
    ports: P
    # Scoped identity mechanism not specified here.
```

Both D and P are intended to be covariant. Read-only fields or properties are necessary; builder construction may use temporary mutable state but published occurrences do not permit replacing a definition or port interface arbitrarily. Scope and endpoint identity must be enforced separately from value equality.

Public instance names are aliases of this generic type:

```python
type Resistor = Reified[ResistorSpec, NonPolarizedPorts]
type Diode = Reified[DiodeSpec, DiodePorts]
type Inductor = Reified[InductorSpec, NonPolarizedPorts]
type BJT = Reified[BJTSpec, BJTPorts]

@dataclass(frozen=True)
class ResistorSpec:
    resistance: Resistance
    tolerance: float | None = None
    rated_power: Power | None = None

    def instantiate(self, name: str) -> Resistor:
        ...  # trusted definition hook: fresh, valid endpoint bindings
```

Definition/instance pairs MUST be clear in both terminology and annotations: `ResistorSpec` is a definition; `Resistor` is an occurrence alias. Type aliases are not constructors or distinct runtime classes. Runtime component discrimination should use a specification type or explicit domain contract, not `isinstance(value, Resistor)`. In v0.1 the general alternative `Reified[ResistorSpec, BJTPorts]` is expressible as a type in Python; not every well-formed type expression denotes a valid constructible occurrence. The trusted definition hook and construction validation MUST ensure that each actual pair represents the definition's declared interface. Do not expose a general unchecked public Reified factory that makes arbitrary pairs authoritative. No assumption of a dependent type relationship between D and P is made.

Composite definitions retain the same conceptual relationship:

```python
type BlockInstance[P] = Reified[Block[P], P]

class Block[P]:
    def instantiate(self, name: str) -> BlockInstance[P]: ...
    # Immutable hierarchy and interface bindings.
    # No public .ports property exposing usable occurrence endpoints.
```

The exact recursive alias implementation may alternatively use a nominal `BlockInstance[P]` class if needed for checker or runtime behavior. The externally observable contract remains the same: a Block[P] produces an instance that is Connectable[P] and retains its definition and hierarchy. Special instance behavior can be implemented by nominal instance classes where genuinely needed; Definition[I] accommodates that without builder changes.

### 8.4 Nominal interface compatibility

Authors declare named nominal interfaces, typically immutable dataclasses. A consumer requiring a specific electrical contract may require that interface type, even if some other interface has the same shape.

```python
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

def requires_voltage_regulator(c: Connectable[VoltageRegulatorPorts]) -> None:
    ...
```

A Connectable[DividerPorts] must be statically rejected. An implementation exposing VoltageRegulatorPorts is accepted. A nominal interface is a declaration of intended electrical contract and naming, not proof of behavior. A composite author may intentionally claim an interface when its implementation is supported by evidence.

### 8.5 Structural interface constraints

Consumers can define minimum requirements themselves without extending the core library:

```python
class PoweredSignalSource(Protocol):
    @property
    def vin(self) -> Port: ...
    @property
    def out(self) -> Port: ...
    @property
    def gnd(self) -> Port: ...

def requires_powered_source[P: PoweredSignalSource](
    source: Connectable[P],
) -> None:
    ...
```

Both DividerPorts and VoltageRegulatorPorts match structurally. A component exposing only two terminals does not. A non-generic parameter Connectable[PoweredSignalSource] is appropriate when the caller's specific type need not be preserved. Structural requirements express only the properties they declare, not electrical functionality.

Consumers may constrain D and P independently:

```python
class HasResistance(Protocol):
    @property
    def resistance(self) -> Resistance: ...

def requires_resistance[D: HasResistance, P](
    c: Reified[D, P],
) -> Resistance:
    return c.definition.resistance

def requires_two_terminal_resistive[D: HasResistance](
    c: Reified[D, TwoTerminalPorts],
) -> Resistance:
    return c.definition.resistance
```

The presence of a resistance property does not prove linear or ohmic behavior. Use nominal specifications or explicit behavioral contracts where the consumer requires those semantics. Do not proliferate classes such as ResistiveTwoTerminalComponent solely for combinatorial constraints.

### 8.6 Variance and type preservation

The intent is covariance for interface types (Connectable[P], Block[P]), for definition results (Definition[I]), for Reified[D,P] and its definition/interface parameters, and for read-only PortVector[P,N]. Mutability or use of a parameter as a consumer input can change inferred variance. Verify actual checker behavior, using explicit Generic/TypeVar declarations if useful. Do not fake variance with unchecked mutation.

Examples of required preservation:

```python
def extract_ports[P](x: Connectable[P]) -> P:
    return x.ports

def require_and_return[P: PoweredSignalSource](x: Connectable[P]) -> Connectable[P]:
    return x

res = b.instantiate("R1", ResistorSpec(10*kOhm))
assert_type(extract_ports(res), NonPolarizedPorts)
```

A concrete alias preserves definition and port types at creation, while a more general consumer may intentionally forget information by widening its parameter type. A function that simply uses one generic parameter in two argument positions is not a proof of equality of the argument types; inference may select a common supertype. Exact type equivalence, width equality, safe orientation and electrical equivalence are distinct conditions.

### 8.7 Cardinality and generalization

```python
from typing import Literal

def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None:
    ...

def requires_any_width[N: int](dac: Connectable[DACPorts[N]]) -> None:
    ...
```

A DACPorts[Literal[4]] or DACPorts[int] of unknown width cannot satisfy an eight-bit requirement. The desired factory preserves N:

```python
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    ...  # §14 has the complete declaration.
```

Use an explicitly literal-typed input in conformance tests. Do not assume a bare literal call automatically retains its literal type in all checkers. No arbitrary arithmetic or shape equality is claimed at the type level. Runtime validation enforces the declared cardinality. If a checker needs finite overloads or an explicit typed width helper, investigate the cost and report the choice before making it normative.

## 9. Primitive component specifications

### 9.1 Independent classification axes

Technology/specification and electrical interface classification are independent. The same electrical interface may be used by a resistor, capacitor, inductor, lamp, abstract element or composite. Capacitors can have polarized or non-polarized interfaces; electrolytic technologies include both polarized and bipolar variants. Do not encode polarity by technology alone.

A common nominal specification base captures capacitance and common ratings, with technology/variant subclasses as needed. It need not itself be constructible as a definition with an unspecified interface; concrete variants implement the appropriate definition hook. Illustrative metadata shape:

```python
@dataclass(frozen=True)
class CapacitorSpec:
    capacitance: Capacitance
    rated_voltage: Voltage | None = None
    tolerance: float | None = None

@dataclass(frozen=True)
class CeramicCapacitorSpec(CapacitorSpec):
    dielectric: str | None = None
    def instantiate(self, name: str) -> CeramicCapacitor: ...

@dataclass(frozen=True)
class FilmCapacitorSpec(CapacitorSpec):
    def instantiate(self, name: str) -> FilmCapacitor: ...

@dataclass(frozen=True)
class ElectrolyticCapacitorSpec(CapacitorSpec):
    # Nominal family, not a commitment to one interface.
    ...

@dataclass(frozen=True)
class PolarizedElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> PolarizedElectrolyticCapacitor: ...

@dataclass(frozen=True)
class BipolarElectrolyticCapacitorSpec(ElectrolyticCapacitorSpec):
    def instantiate(self, name: str) -> BipolarElectrolyticCapacitor: ...

type Capacitor = Reified[CapacitorSpec, TwoTerminalPorts]
type PolarizedCapacitor = Reified[CapacitorSpec, PolarizedPorts]
type NonPolarizedCapacitor = Reified[CapacitorSpec, NonPolarizedPorts]
type CeramicCapacitor = Reified[CeramicCapacitorSpec, NonPolarizedPorts]
type FilmCapacitor = Reified[FilmCapacitorSpec, NonPolarizedPorts]
type PolarizedElectrolyticCapacitor = Reified[PolarizedElectrolyticCapacitorSpec, PolarizedPorts]
type BipolarElectrolyticCapacitor = Reified[BipolarElectrolyticCapacitorSpec, NonPolarizedPorts]

type NonPolarizedCapacitorDef = Definition[NonPolarizedCapacitor]
type PolarizedCapacitorDef = Definition[PolarizedCapacitor]
```

These are proposed library names; the more explicit polarized electrolytic constructor replaces the ambiguous generic constructor in the discussion examples.

```python
def nominal_parallel_capacitance(c1: Capacitor, c2: Capacitor) -> Capacitance:
    return c1.definition.capacitance + c2.definition.capacitance

def requires_polarized_capacitor(c: PolarizedCapacitor) -> None:
    positive, negative = c.ports.positive, c.ports.negative

def requires_electrolytic[P: TwoTerminalPorts](
    c: Reified[ElectrolyticCapacitorSpec, P],
) -> None:
    ...
```

The first function is a nominal ideal calculation, not an instruction to wire capacitors arbitrarily. When orientation affects operation, use PolarizedPorts or explicit terminal mappings.

### 9.2 Initial shared component library for reference examples

These definitions expose their declared instance type through Definition[I]. The table is the minimum common vocabulary assumed by §14, not an instruction to invent device models.

| Spec/definition | Instance/interface | Essential properties |
|---|---|---|
| ResistorSpec | Resistor / NonPolarizedPorts | resistance, optional tolerance/power |
| InductorSpec | Inductor / NonPolarizedPorts | inductance, optional ratings |
| CeramicCapacitorSpec | CeramicCapacitor / NonPolarizedPorts | capacitance, optional ratings/dielectric |
| FilmCapacitorSpec | FilmCapacitor / NonPolarizedPorts | capacitance, optional ratings |
| PolarizedElectrolyticCapacitorSpec | PolarizedElectrolyticCapacitor / PolarizedPorts | capacitance, optional ratings |
| BipolarElectrolyticCapacitorSpec | BipolarElectrolyticCapacitor / NonPolarizedPorts | capacitance, optional ratings |
| DiodeSpec | Diode / DiodePorts | optional identity and known ratings |
| BJTSpec | BJT / BJTPorts | optional device identity |
| NPNTransistorSpec, PNPTransistorSpec | Reified of corresponding specification / BJTPorts | transistor kind, optional part |
| IdealOpAmpSpec, physical op-amp definitions | Connectable[OpAmpPorts] | declared identity and interface |
| IdealComparatorSpec, physical comparator definitions | Connectable[ComparatorPorts] | declared identity and interface |
| IncandescentLampSpec | Reified[IncandescentLampSpec, NonPolarizedPorts] | optional identity/ratings |
| NE555Spec | Connectable[Timer555Ports] | declared part identity, eight logical terminals |
| TimerLatchSpec | Connectable[TimerLatchPorts] | explicit priority/active reset contract |
| OutputBufferSpec | Connectable[BufferPorts] | abstract output buffer contract |
| ControlledSinkSpec | Connectable[ControlledSinkPorts] | active-high controlled sink contract |

Common active interfaces are defined explicitly:

```python
@dataclass(frozen=True)
class OpAmpPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vplus: Port
    vminus: Port

@dataclass(frozen=True)
class ComparatorPorts:
    non_inverting: Port
    inverting: Port
    out: Port
    vcc: Port
    gnd: Port

@dataclass(frozen=True)
class Timer555Ports:
    vcc: Port
    gnd: Port
    trigger: Port
    threshold: Port
    reset: Port
    control: Port
    discharge: Port
    out: Port

type OpAmpDef = Definition[Connectable[OpAmpPorts]]
type Timer555Def = Definition[Connectable[Timer555Ports]]
```

Physical ratings and properties use `dimensional` (Resistance, Capacitance, Inductance, Power, Voltage, etc.). Dimensionless fractional tolerance is optional and explicitly bounded, finite and validated under the declared tolerance convention. A tolerance does not define a probability distribution. Unknown values remain unknown, not fabricated zeroes or generic verified ratings. Positive/finite physical values must satisfy their component-specific domain invariants. A real manufacturer-supplied part reference identifies a part; it does not assert model accuracy or physical pin mapping. Abstract definitions can be valid without any physical part ID.

```python
r = ResistorSpec(10*kOhm, tolerance=0.05, rated_power=250*mW)
c = CeramicCapacitorSpec(100*nF, rated_voltage=50*V)
# ResistorSpec(5*V) must be rejected by a static checker.
# Invalid magnitudes must also be rejected at runtime where necessary.
```

## 10. Composite circuit definitions

A composite is a reusable type-parameterized value representing finite scoped topology and a public interface. A factory returns `Block[P]`; consumer-facing instantiation returns a connectable occurrence preserving P. The block does not have to declare a simulator subcircuit name, model or physical package.

```python
def pass_through_decoupler(cap: NonPolarizedCapacitorDef) -> Block[PassThroughPorts]:
    with BlockBuilder() as b:
        c = b.instantiate("C1", cap)
        power = b.net("power", c.ports.a)
        gnd = b.net("gnd", c.ports.b)
        return b.build(ports=PassThroughPorts(
            vin=b.expose(power),
            vout=b.expose(power),
            gnd=b.expose(gnd),
        ))
```

This example is intentionally a pass-through. The two public power entry names do not duplicate the internal capacitor or create two separate internal nets.

Factory inputs may be primitive definitions, composite definitions or interface-constrained definitions. Caller-facing constraints should be the weakest necessary for the intended electrical design, not merely for making the function type-check.

```python
def use_timer(timer: Timer555Def) -> None:
    ...

use_timer(NE555Spec())
use_timer(ne555_functional())
```

A containing circuit can use a replaceable implementation without knowledge of hidden topology. No implicit discovery, global registration or mutable back-reference is required simply for composition. A named factory and a named instantiation are independent: a Python variable name is not a DSL instance identity.

## 11. Parameterization

Use typed, ordinary Python arguments to express parameterized topology or specification variants. A factory is reusable; repeated calls must be deterministic for the same inputs absent explicitly supplied external values. Factories MAY use normal Python loops, branches, typed collections and helper functions; no special parametric language is needed.

```python
def divider_for_values(top: Resistance, bottom: Resistance) -> Block[DividerPorts]:
    return voltage_divider(ResistorSpec(top), ResistorSpec(bottom))

nominal = divider_for_values(10*kOhm, 10*kOhm)
variant = divider_for_values(10*kOhm, 22*kOhm)
```

Passing a full specification instead of a bare physical quantity lets the caller choose tolerance, ratings, technology and other relevant properties, without expanding the factory signature.

```python
r = ResistorSpec(10*kOhm, tolerance=0.01)
divider = voltage_divider(r, r)
```

Sharing the spec means equal declared nominal values, not equal physical values and not statistically correlated variations. Distinguish:
- A nominal design variant, created by evaluating a factory with different input.
- Independent physical realization variations associated with occurrence addresses.
- Correlated statistical variation defined by an external experiment.
- Topology variation, such as increasing a ladder width.
- Physical layout variation, such as selecting a different breadboard placement.

Factories MAY create parameterized interfaces; widths are preserved as type-level literal parameters when statically known and validated at construction.

```python
n8: Literal[8] = 8
dac = r2r_ladder(n8, 10*kOhm)
# Intended type: Block[DACPorts[Literal[8]]]
```

Symbolic parameter identities, expressions, parameter-binding graphs and design-space search are deferred. The initial DSL need not remember that two equal resistor values originated from the same Python variable. An optimizer may call the typed factory repeatedly with new nominal input values. A future first-class design parameter must not be confused with a probability distribution or occurrence identity.

## 12. Invariants and validation

Validation is layered. Failing electrical analysis is not a malformed circuit declaration; a type-checker pass is not a simulation or safety guarantee.

| Layer | Required validation/evidence | Examples |
|---|---|---|
| Static typing | Definition/instance relationships, physical quantity annotations, interface constraints, preservation of type arguments | Reject a resistor for an eight-bit DAC requirement |
| Specification construction | Finite, meaningful values; legal known tolerance and ratings; correct definition/interface association | Negative or nonfinite capacitance rejected under declared primitive semantics |
| Builder construction | Scoped names, endpoint ownership and role, no duplicate local membership, valid net/exposure references | Reject endpoints from another circuit builder |
| Finalization | Complete local terminal assignments; explicit no-connect; valid interface bindings and vector cardinality; finite hierarchy | Unspecified terminal is an error |
| Interpretation | Required reference, backend model support, package/pin mapping, solver constraints and diagnostics | No simulator model for abstract comparator |
| Scientific/physical validation | Appropriate electrical results, ratings, safety, manufacturer data, test evidence | Output clipping, tolerance failures, layout shorts |

A finalized definition contains no dangling endpoint bindings, unpublished mutable construction state or incorrect cardinalities. A builder may represent partially constructed blocks; these are not yet finalized circuit values. It MUST NOT silently discard endpoints, auto-connect missing terminals, relax constraints, invent model parameters or replace a missing definition with a fallback.

Representative invalid runtime declarations, each in an independent builder/test case:

```python
# Duplicate local occurrence names.
b.instantiate("R1", spec)
b.instantiate("R1", spec)  # Reject.

# Overlapping memberships.
b.net("n1", r1.ports.a)
b.net("n2", r1.ports.a, r2.ports.a)  # Reject.

# Conflicting open status.
b.no_connect(r1.ports.b)
b.net("n3", r1.ports.b)  # Reject.

# Foreign endpoint.
b.net("foreign", endpoint_from_other_builder)  # Reject.

# Net from another scope.
b.expose(net_from_other_builder)  # Reject.

# Deliberate open is lawful.
b.no_connect(component.ports.optional)
```

Error messages SHOULD identify the scoped occurrence/terminal, net name and rule violated. Failed construction should not publish a misleading or partial finalized definition, and should not pollute other builders. Validation must be consistent irrespective of whether detected during a builder operation or on finalization, but no invalid block may escape finalization.

Examples of valid DSL declarations that could be unsupported or invalid for a particular consumer include floating circuits, ideal behavioral primitives, unknown model identity, unallocated physical packages, intentional feedback, open outputs and circuit designs whose operating conditions are not yet specified. The DSL does not forbid connectivity just because a circuit seems electrically unwise.

## 13. Separation from downstream interpretations

The DSL supplies a read-only, inspectable circuit design, sufficient for consumers to traverse blocks, occurrences, specs, local nets, explicit opens and external port bindings. The public inspection contract must be backend-independent; exact traversal/serialization interfaces are deferred until a concrete consumer requires them. Internal addresses support consumer configuration and reporting; they do not grant wiring access to private endpoints.

Each consumer has separate responsibilities:

| Consumer | Information/configuration supplied outside core DSL |
|---|---|
| SPICE | Model selection, reference node, stimulus, time/frequency/DC analysis, simulator options |
| Monte Carlo | Distributions, correlations, seed, occurrence-specific bindings, measurements and failed trials |
| Optimization | Objectives, admissible parameter sets, constraints, budgets and feasibility |
| Breadboard/perfboard | Substrate topology, package and physical lead mapping, inventory, placement and routing constraints |
| KiCad/PCB | Symbol and footprint mapping, board constraints, physical placement, routing and output format |
| Experimental comparison | Actual observations, instrument settings, test bench, reference conventions |

```python
# Illustrative intent; these are not adapter API commitments.
circuit = voltage_divider(ResistorSpec(10*kOhm), ResistorSpec(22*kOhm))
# scenario = ...   # external source between vin and gnd, requested output measurement
# sim = simulate(circuit, scenario=scenario)
# trials = monte_carlo(circuit, distributions=..., bindings=..., seed=...)
# layout = layout_breadboard(circuit, physical_parts=..., substrate=...)
```

A consumer must resolve transitive electrical equivalence arising from local nets and hierarchical aliases as appropriate. It may flatten occurrences or preserve hierarchy, provided it does not lose identity, connectivity or design intent. No simulator/reference node or globally named ground is prescribed by the circuit DSL.

Logical terminals are distinct from physical package pins, board coordinates and model pins. Physical package allocation may map several logical units to one manufactured IC or one logical abstraction to multiple physical devices. Never infer a mapping from a package name alone. An abstract component may be simulated if its behavior has an appropriate model but may be unsupported for physical realization. Report unsupported interpretations rather than silently substituting components. A replacement design exposing the same interface requires independently justified electrical compatibility.

Model provenance, tolerances, uncertainty, electrical limits and failures must be preserved faithfully. No downstream consumer may claim that a declaration, successful numerical convergence or generated layout proves physical behavior or safety.

## 14. Reference DSL examples

The reference fixtures below are proposed normative examples of valid declarations and intended static types. They share the primitives and component library in §§3–9. They are not an executable implementation, parts list, verified operating design or complete experiment. The topology and public interface in each fixture are the acceptance target; do not simplify away interface or scoping cases to make tests pass.

Use the same proposed imports in the reference fixture suite:

```python
from dataclasses import dataclass
from typing import Literal, assert_type
from dimensional import (
    Resistance, Capacitance, Inductance, Voltage, Power,
    Ohm, kOhm, mH, nF, uF, V, mW,
)
# All DSL primitives, component definitions and aliases declared
# in §§3–9 are imported from the eventual public DSL API.
```

The list contains eleven distinct requested circuits (Wheatstone bridge was requested twice), plus a separate astable demonstration of the timer interface. The following interface types are local to their consumer vocabulary; these are intentionally nominal even when their fields have the same names.

### 14.1 Voltage divider

```python
@dataclass(frozen=True)
class DividerPorts:
    vin: Port
    out: Port
    gnd: Port

def voltage_divider(top: ResistorSpec, bottom: ResistorSpec) -> Block[DividerPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", top)
        r2 = b.instantiate("R2", bottom)

        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, r2.ports.a)
        gnd = b.net("gnd", r2.ports.b)

        return b.build(ports=DividerPorts(
            vin=b.expose(vin), out=b.expose(out), gnd=b.expose(gnd)
        ))

r10k = ResistorSpec(10*kOhm)
divider = voltage_divider(r10k, r10k)
assert_type(divider, Block[DividerPorts])
```

Contract: two occurrences and three local nets; two equal specs do not share occurrence identity; all three nets are exposed. The definition is reusable.

### 14.2 RC low-pass

```python
@dataclass(frozen=True)
class FilterPorts:
    vin: Port
    out: Port
    gnd: Port

def rc_lowpass(
    resistor: ResistorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> Block[FilterPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", resistor)
        c1 = b.instantiate("C1", capacitor)
        vin = b.net("vin", r1.ports.a)
        out = b.net("out", r1.ports.b, c1.ports.a)
        gnd = b.net("gnd", c1.ports.b)
        return b.build(ports=FilterPorts(
            vin=b.expose(vin), out=b.expose(out), gnd=b.expose(gnd)
        ))

rc = rc_lowpass(ResistorSpec(10*kOhm), CeramicCapacitorSpec(100*nF))
assert_type(rc, Block[FilterPorts])
```

Contract: a ceramic, film or bipolar electrolytic capacitor definition satisfies the non-polarized interface requirement; a polarized variant is rejected statically. This is one particular filter factory's constraint, not a blanket rule against using polarized capacitors in RC circuits.

### 14.3 RLC low-pass

```python
def rlc_lowpass(
    resistor: ResistorSpec,
    inductor: InductorSpec,
    capacitor: NonPolarizedCapacitorDef,
) -> Block[FilterPorts]:
    with BlockBuilder() as b:
        r1 = b.instantiate("R1", resistor)
        l1 = b.instantiate("L1", inductor)
        c1 = b.instantiate("C1", capacitor)
        vin = b.net("vin", r1.ports.a)
        b.net("rl_junction", r1.ports.b, l1.ports.a)
        out = b.net("out", l1.ports.b, c1.ports.a)
        gnd = b.net("gnd", c1.ports.b)
        return b.build(ports=FilterPorts(
            vin=b.expose(vin), out=b.expose(out), gnd=b.expose(gnd)
        ))

rlc = rlc_lowpass(ResistorSpec(100*Ohm), InductorSpec(10*mH),
                  CeramicCapacitorSpec(100*nF))
assert_type(rlc, Block[FilterPorts])
```

Contract: internal rl_junction is private; RC and RLC implement the same interface but not necessarily the same transfer behavior. A filter consumer may accept `Definition[Connectable[FilterPorts]]`.

### 14.4 Wheatstone bridge (composition)

```python
@dataclass(frozen=True)
class BridgePorts:
    excitation_positive: Port
    excitation_negative: Port
    sense_positive: Port
    sense_negative: Port

def wheatstone_bridge(
    r1: ResistorSpec, r2: ResistorSpec,
    r3: ResistorSpec, r4: ResistorSpec,
) -> Block[BridgePorts]:
    with BlockBuilder() as b:
        left = b.instantiate("LEFT", voltage_divider(r1, r2))
        right = b.instantiate("RIGHT", voltage_divider(r3, r4))
        ep = b.net("exc_positive", left.ports.vin, right.ports.vin)
        en = b.net("exc_negative", left.ports.gnd, right.ports.gnd)
        sp = b.net("sense_positive", left.ports.out)
        sn = b.net("sense_negative", right.ports.out)
        return b.build(ports=BridgePorts(
            excitation_positive=b.expose(ep),
            excitation_negative=b.expose(en),
            sense_positive=b.expose(sp),
            sense_negative=b.expose(sn),
        ))

r = ResistorSpec(10*kOhm)
bridge = wheatstone_bridge(r, r, r, r)
```

Contract: hierarchical occurrences LEFT.R1, LEFT.R2, RIGHT.R1 and RIGHT.R2 are distinct. Excitation and sense are differential pairs with no implicit global reference; privately named child nets acquire electrical equivalence only through parent bindings.

### 14.5 Half-wave rectifier with reservoir and load

```python
@dataclass(frozen=True)
class RectifierPorts:
    ac1: Port
    ac2: Port
    dc_positive: Port
    dc_negative: Port

def half_wave_rectifier(
    diode: DiodeSpec, reservoir: PolarizedCapacitorDef, load: ResistorSpec,
) -> Block[RectifierPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        c1 = b.instantiate("C1", reservoir)
        rl = b.instantiate("RL", load)
        ac1 = b.net("ac1", d1.ports.anode)
        p = b.net("positive", d1.ports.cathode, c1.ports.positive, rl.ports.a)
        n = b.net("negative", c1.ports.negative, rl.ports.b)
        return b.build(ports=RectifierPorts(
            ac1=b.expose(ac1), ac2=b.expose(n),
            dc_positive=b.expose(p), dc_negative=b.expose(n),
        ))

half = half_wave_rectifier(
    DiodeSpec(), PolarizedElectrolyticCapacitorSpec(100*uF), ResistorSpec(10*kOhm)
)
```

Contract: ac2 and dc_negative are distinct public entries exported from the same local net. No AC stimulus or reference is built into the rectifier. A polarized capacitor must expose positive and negative terminals. No operating voltage, safety, ripple or component rating is inferred from the illustrative values.

### 14.6 Full-wave bridge rectifier with reservoir and load

```python
def full_wave_rectifier(
    diode: DiodeSpec, reservoir: PolarizedCapacitorDef, load: ResistorSpec,
) -> Block[RectifierPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        d2 = b.instantiate("D2", diode)
        d3 = b.instantiate("D3", diode)
        d4 = b.instantiate("D4", diode)
        c1 = b.instantiate("C1", reservoir)
        rl = b.instantiate("RL", load)

        ac1 = b.net("ac1", d1.ports.anode, d3.ports.cathode)
        ac2 = b.net("ac2", d2.ports.anode, d4.ports.cathode)
        p = b.net("positive", d1.ports.cathode, d2.ports.cathode,
                  c1.ports.positive, rl.ports.a)
        n = b.net("negative", d3.ports.anode, d4.ports.anode,
                  c1.ports.negative, rl.ports.b)
        return b.build(ports=RectifierPorts(
            ac1=b.expose(ac1), ac2=b.expose(ac2),
            dc_positive=b.expose(p), dc_negative=b.expose(n),
        ))

full = full_wave_rectifier(
    DiodeSpec(), PolarizedElectrolyticCapacitorSpec(100*uF), ResistorSpec(10*kOhm)
)
assert_type(half, Block[RectifierPorts])
assert_type(full, Block[RectifierPorts])
```

Contract: four distinct diode occurrences share one spec; the four public port bindings are different local nets, unlike the half-wave case. These type-compatible implementations may not be substituted if a consumer requires specific internal isolation or rectification behavior.

### 14.7 Common-emitter amplifier

Voltage-divider bias, collector and emitter resistors, non-polarized coupling capacitors, no emitter bypass. The external supply, stimulus and output load are provided by the containing circuit or experiment.

```python
@dataclass(frozen=True)
class AmplifierPorts:
    vin: Port
    out: Port
    vcc: Port
    gnd: Port

def common_emitter(
    transistor: NPNTransistorSpec,
    bias_top: ResistorSpec,
    bias_bottom: ResistorSpec,
    collector: ResistorSpec,
    emitter: ResistorSpec,
    input_cap: NonPolarizedCapacitorDef,
    output_cap: NonPolarizedCapacitorDef,
) -> Block[AmplifierPorts]:
    with BlockBuilder() as b:
        bias = b.instantiate("BIAS", voltage_divider(bias_top, bias_bottom))
        q1 = b.instantiate("Q1", transistor)
        rc = b.instantiate("RC", collector)
        re = b.instantiate("RE", emitter)
        cin = b.instantiate("CIN", input_cap)
        cout = b.instantiate("COUT", output_cap)

        vcc = b.net("vcc", bias.ports.vin, rc.ports.a)
        gnd = b.net("gnd", bias.ports.gnd, re.ports.b)
        b.net("base", bias.ports.out, q1.ports.base, cin.ports.b)
        b.net("collector", rc.ports.b, q1.ports.collector, cout.ports.a)
        b.net("emitter", q1.ports.emitter, re.ports.a)
        vin = b.net("vin", cin.ports.a)
        out = b.net("out", cout.ports.b)

        return b.build(ports=AmplifierPorts(
            vin=b.expose(vin), out=b.expose(out),
            vcc=b.expose(vcc), gnd=b.expose(gnd),
        ))

amplifier = common_emitter(
    NPNTransistorSpec(part="BC547A"),
    ResistorSpec(47*kOhm), ResistorSpec(10*kOhm),
    ResistorSpec(4.7*kOhm), ResistorSpec(1*kOhm),
    FilmCapacitorSpec(1*uF), FilmCapacitorSpec(1*uF),
)
```

Contract: a PNP-only spec is rejected by this factory; internal BIAS.R1 and BIAS.R2 must be inspectable while base, collector and emitter are not exposed. The out net contains one endpoint until connected by a consumer. The values are illustrative and are not an operating-point or gain verification.

### 14.8 Wien bridge oscillator (lamp-stabilized)

A dual-supply op-amp with a series-RC/parallel-RC frequency-selective positive feedback network, and resistive negative feedback whose lower element is an incandescent lamp. The reference node is distinct from both supplies. The lamp model and gain behavior must be supported by a simulation interpreter if simulated. No oscillation startup, amplitude, stability or frequency accuracy is asserted by the mere declaration.

```python
@dataclass(frozen=True)
class DualSupplyOscillatorPorts:
    vplus: Port
    vminus: Port
    ref: Port
    out: Port

def wien_bridge_oscillator(
    opamp: OpAmpDef,
    frequency_resistor: ResistorSpec,
    frequency_capacitor: NonPolarizedCapacitorDef,
    feedback_resistor: ResistorSpec,
    lamp: IncandescentLampSpec,
) -> Block[DualSupplyOscillatorPorts]:
    with BlockBuilder() as b:
        u1 = b.instantiate("U1", opamp)
        rs = b.instantiate("RS", frequency_resistor)
        cs = b.instantiate("CS", frequency_capacitor)
        rp = b.instantiate("RP", frequency_resistor)
        cp = b.instantiate("CP", frequency_capacitor)
        rf = b.instantiate("RF", feedback_resistor)
        rg = b.instantiate("LAMP", lamp)

        out = b.net("out", u1.ports.out, rs.ports.a, rf.ports.a)
        b.net("series_rc", rs.ports.b, cs.ports.a)
        b.net("positive_feedback", cs.ports.b, rp.ports.a, cp.ports.a,
              u1.ports.non_inverting)
        b.net("negative_feedback", rf.ports.b, rg.ports.a, u1.ports.inverting)
        ref = b.net("ref", rp.ports.b, cp.ports.b, rg.ports.b)
        vplus = b.net("vplus", u1.ports.vplus)
        vminus = b.net("vminus", u1.ports.vminus)

        return b.build(ports=DualSupplyOscillatorPorts(
            vplus=b.expose(vplus), vminus=b.expose(vminus),
            ref=b.expose(ref), out=b.expose(out),
        ))
```

Contract: feedback loops do not require special DSL primitives; the three reference/supply nets are distinct by construction; two frequency resistors and two capacitors reuse specs but not occurrences. Abstract op-amp and composite op-amp definitions can implement the same interface. Frequency resistor/capacitor examples of 10 kΩ and 10 nF are reasonable design parameters to explore; feedback resistor and lamp must be selected for a particular model and operating goal rather than inventing a validated design.

### 14.9 R-2R ladder (variable-width voltage-mode DAC)

Use n vertical 2R branches from n distinct ladder junctions to externally driven bit voltages, n-1 horizontal R resistors between adjacent ladder junctions, and a terminating 2R resistor from the final junction to reference. The output is the first ladder junction. Input vector order is MSB first.

```python
def r2r_ladder[N: int](n_bits: N, resistance: Resistance) -> Block[DACPorts[N]]:
    if type(n_bits) is not int or n_bits < 1:
        raise ValueError("At least one bit is required")
    r = ResistorSpec(resistance)
    r2 = ResistorSpec(2 * resistance)

    with BlockBuilder() as b:
        horizontal = [
            b.instantiate(f"R_{i}", r)
            for i in range(n_bits - 1)
        ]
        vertical = [
            b.instantiate(f"2R_{i}", r2)
            for i in range(n_bits)
        ]
        termination = b.instantiate("TERM", r2)

        ladder_nets = []
        for i in range(n_bits):
            endpoints = [vertical[i].ports.a]

            if i > 0:
                endpoints.append(horizontal[i - 1].ports.b)
            if i < n_bits - 1:
                endpoints.append(horizontal[i].ports.a)
            if i == n_bits - 1:
                endpoints.append(termination.ports.a)

            ladder_nets.append(b.net(f"LADDER_{i}", *endpoints))

        bit_nets = [
            b.net(f"BIT_{i}", branch.ports.b)
            for i, branch in enumerate(vertical)
        ]
        gnd = b.net("gnd", termination.ports.b)

        bits = PortVector(
            width=n_bits,
            ports=tuple(b.expose(net) for net in bit_nets),
        )
        # Explicit generic result may be used if checker inference widens N.
        ports: DACPorts[N] = DACPorts(
            bits=bits,
            out=b.expose(ladder_nets[0]),
            gnd=b.expose(gnd),
        )
        return b.build(ports=ports)

width4: Literal[4] = 4
width8: Literal[8] = 8
dac4 = r2r_ladder(width4, 10*kOhm)
dac8 = r2r_ladder(width8, 10*kOhm)
assert_type(dac4, Block[DACPorts[Literal[4]]])
assert_type(dac8, Block[DACPorts[Literal[8]]])
```

Contract: 2n resistor occurrences (including the termination) and n ordered bit ports, plus out and gnd. Test n=1 (no horizontal resistor, two vertical/termination 2R resistors), n=4 and n=8. Reject zero/negative widths and mismatched vector cardinalities. Names must be deterministic. No special DSL loop or parameter arithmetic primitive is required. Dynamic widths remain valid and carry DACPorts[int] rather than falsely claiming a literal width.

### 14.10 Positive voltage doubler (clock-driven charge pump)

Two diodes form a path from vin through an internal pump node to out; the flying capacitor connects the pump node to an external clock; the polarized reservoir connects out to reference. The example assumes a suitable low-voltage external clock between reference and the input supply; the clock source and operating conditions are not part of the declaration.

```python
@dataclass(frozen=True)
class ChargePumpPorts:
    vin: Port
    clock: Port
    out: Port
    gnd: Port

def voltage_doubler(
    diode: DiodeSpec,
    flying_cap: NonPolarizedCapacitorDef,
    reservoir: PolarizedCapacitorDef,
) -> Block[ChargePumpPorts]:
    with BlockBuilder() as b:
        d1 = b.instantiate("D1", diode)
        d2 = b.instantiate("D2", diode)
        cf = b.instantiate("CFLY", flying_cap)
        co = b.instantiate("COUT", reservoir)

        vin = b.net("vin", d1.ports.anode)
        b.net("pump", d1.ports.cathode, d2.ports.anode, cf.ports.a)
        clock = b.net("clock", cf.ports.b)
        out = b.net("out", d2.ports.cathode, co.ports.positive)
        gnd = b.net("gnd", co.ports.negative)

        return b.build(ports=ChargePumpPorts(
            vin=b.expose(vin), clock=b.expose(clock),
            out=b.expose(out), gnd=b.expose(gnd),
        ))

pump = voltage_doubler(
    DiodeSpec(), CeramicCapacitorSpec(1*uF),
    PolarizedElectrolyticCapacitorSpec(10*uF),
)
```

Contract: clock and vin are independent connections, node pump is private, polarity requirements for the two capacitors differ. A valid declaration does not supply time-dependent behavior, voltage rating selection, or guaranteed doubling under load.

### 14.11 NE555 functional composite

A simplified functional representation, not an exact device implementation. Three equal nominal resistors form an internal reference ladder; threshold and trigger comparators drive a timing latch; an output buffer reflects Q and an active-high discharge sink reflects the complementary state.

The timer latch is a deliberately abstract primitive. It must have clear state semantics for the selected functional model: active-low external reset overrides all inputs; otherwise asserted trigger set dominates threshold reset; otherwise threshold reset clears the state; otherwise hold. At threshold equality, undefined input levels or simultaneous transitions, exact behavior remains a model responsibility. Output buffer and controlled sink behavior are likewise interpreter concerns. This approximation reflects the usual 555 functional logic, not comparator hysteresis, offset, propagation delay, input current, transition behavior, drive strength, or transistor-level implementation. A consumer must not assume a manufacturer-verified model merely because the block has Timer555Ports.

Use these additional typed interfaces:

```python
@dataclass(frozen=True)
class TimerLatchPorts:
    trigger_set: Port
    threshold_reset: Port
    reset_n: Port
    q: Port
    qbar: Port
    vcc: Port
    gnd: Port

@dataclass(frozen=True)
class BufferPorts:
    inp: Port
    out: Port
    vcc: Port
    gnd: Port

@dataclass(frozen=True)
class ControlledSinkPorts:
    control: Port
    drain: Port
    gnd: Port
```

The composite:

```python
def ne555_functional() -> Block[Timer555Ports]:
    reference_r = ResistorSpec(5*kOhm)  # nominal idealized ladder

    with BlockBuilder() as b:
        r1 = b.instantiate("R1", reference_r)
        r2 = b.instantiate("R2", reference_r)
        r3 = b.instantiate("R3", reference_r)

        upper = b.instantiate("UPPER", IdealComparatorSpec())
        lower = b.instantiate("LOWER", IdealComparatorSpec())
        latch = b.instantiate("LATCH", TimerLatchSpec())
        buffer = b.instantiate("BUFFER", OutputBufferSpec())
        discharge = b.instantiate("DISCHARGE", ControlledSinkSpec())

        vcc = b.net("vcc", r1.ports.a, upper.ports.vcc, lower.ports.vcc,
                    latch.ports.vcc, buffer.ports.vcc)
        gnd = b.net("gnd", r3.ports.b, upper.ports.gnd, lower.ports.gnd,
                    latch.ports.gnd, buffer.ports.gnd, discharge.ports.gnd)

        control = b.net("reference_upper", r1.ports.b, r2.ports.a,
                        upper.ports.inverting)
        b.net("reference_lower", r2.ports.b, r3.ports.a,
              lower.ports.non_inverting)

        threshold = b.net("threshold", upper.ports.non_inverting)
        trigger = b.net("trigger", lower.ports.inverting)

        b.net("threshold_reset", upper.ports.out, latch.ports.threshold_reset)
        b.net("trigger_set", lower.ports.out, latch.ports.trigger_set)
        reset = b.net("reset", latch.ports.reset_n)

        b.net("output_state", latch.ports.q, buffer.ports.inp)
        b.net("discharge_state", latch.ports.qbar, discharge.ports.control)
        out = b.net("out", buffer.ports.out)
        disch = b.net("discharge", discharge.ports.drain)

        return b.build(ports=Timer555Ports(
            vcc=b.expose(vcc), gnd=b.expose(gnd),
            trigger=b.expose(trigger), threshold=b.expose(threshold),
            reset=b.expose(reset), control=b.expose(control),
            discharge=b.expose(disch), out=b.expose(out),
        ))

timer_functional = ne555_functional()
assert_type(timer_functional, Block[Timer555Ports])
```

Contract: 8 child occurrences comprising three resistor occurrences and five distinct functional primitives. All eight externally exposed timer ports exist; upper reference is also control; lower reference is private; latch state and complement are private. Component specs with no physical realization remain legitimate. The entire hierarchy is inspectable. Replacing comparator or latch definitions with smaller composite implementations must be possible through compatible interfaces, but a replacement requires behavioral evidence for the intended use.

### 14.12 NE555 astable as a consumer of interchangeable timer definitions

This verifies that component instances and composite block instances are interchangeable by explicit electrical interface, with no simulation-specific syntax.

```python
@dataclass(frozen=True)
class AstablePorts:
    vcc: Port
    gnd: Port
    out: Port

def timer555_astable(
    timer: Timer555Def,
    ra: ResistorSpec,
    rb: ResistorSpec,
    timing_cap: PolarizedCapacitorDef,
    control_cap: NonPolarizedCapacitorDef,
) -> Block[AstablePorts]:
    with BlockBuilder() as b:
        u1 = b.instantiate("U1", timer)
        r1 = b.instantiate("RA", ra)
        r2 = b.instantiate("RB", rb)
        ct = b.instantiate("CT", timing_cap)
        cc = b.instantiate("CC", control_cap)

        vcc = b.net("vcc", u1.ports.vcc, u1.ports.reset, r1.ports.a)
        b.net("discharge", u1.ports.discharge, r1.ports.b, r2.ports.a)
        b.net("timing", r2.ports.b, ct.ports.positive,
              u1.ports.trigger, u1.ports.threshold)
        b.net("control", u1.ports.control, cc.ports.a)
        gnd = b.net("gnd", u1.ports.gnd, ct.ports.negative, cc.ports.b)
        out = b.net("out", u1.ports.out)
        return b.build(ports=AstablePorts(
            vcc=b.expose(vcc), gnd=b.expose(gnd), out=b.expose(out)
        ))

ra = ResistorSpec(1*kOhm)
rb = ResistorSpec(68*kOhm)
ct = PolarizedElectrolyticCapacitorSpec(10*uF)
cc = CeramicCapacitorSpec(10*nF)

clock_ic = timer555_astable(NE555Spec(), ra, rb, ct, cc)
clock_functional = timer555_astable(ne555_functional(), ra, rb, ct, cc)

assert_type(clock_ic, Block[AstablePorts])
assert_type(clock_functional, Block[AstablePorts])
```

Contract: two different definitions satisfy Timer555Def without a special builder case; both preserve the same exposed astable interface. In the composite instance, U1.R1 and U1.LATCH have stable internal addresses. The oscillator declaration alone does not prove the intended ~1 Hz behavior or equivalence of the two models.

### 14.13 Coverage matrix and reference context

| Fixture | Primary DSL properties |
|---|---|
| Divider | Explicit instantiation, shared spec, singleton ports |
| RC filter | Non-polarized component restrictions |
| RLC filter | Same interface as RC with private extra net |
| Wheatstone bridge | Composite reuse, separate nested identities, differential signals |
| Half-wave rectifier | Port aliases, polarized capacitor and diode orientation |
| Full-wave rectifier | Four equal diode specs, same public interface with different internal equivalence |
| Common-emitter amplifier | Nominal component restriction, typed terminals, private hierarchical signals |
| Wien bridge | Feedback cycles, abstract active element, three power/reference nodes |
| R-2R ladder | Finite generated topology, cardinality, branch edge cases, literal propagation |
| Voltage pump | External time-dependent stimulus, different capacitor interfaces |
| Functional timer | Abstract primitives and hierarchical functional wiring |
| Astable timer | Interchangeability of primitive vs composite definitions |

Technical context for selected circuit choices (not external requirements on the DSL):
- Texas Instruments, NE555 product documentation and data sheet: https://www.ti.com/product/NE555 and https://www.ti.com/lit/ds/symlink/ne555.pdf
- Analog Devices, Wien bridge oscillator educational activity (lamp stabilized): https://developer.analog.com/docs/system-level/university/active_learning/wien_bridge_oscillator/index.html
- Analog Devices, voltage doubler definition: https://www.analog.com/en/resources/glossary/voltage_doubler.html
- Nichicon, general description of aluminum electrolytics (including bipolar types): https://www.nichicon.co.jp/english/products/pdf/aluminum.pdf

The above references inform the topological and functional choices; they do not certify these illustrative component choices or test results.

## 15. Positive and negative typing contracts

A minimal typing-only prototype is the next implementation milestone, before developing the actual graph implementation or adapters. The implementer should create interface stubs or minimal real values for these contracts and run both mypy and Pyright under the workspace's supported locked versions. The reference snippets must eventually type-check using their actual inferred types, not annotations that merely silence problems.

### 15.1 Positive static fixtures

```python
from typing import assert_type, Literal

def requires_resistor(r: Resistor) -> None: ...
def requires_capacitor(c: Capacitor) -> None: ...
def requires_polarized(c: PolarizedCapacitor) -> None: ...
def requires_nonpolarized(c: NonPolarizedCapacitor) -> None: ...
def requires_two_terminals(c: Connectable[TwoTerminalPorts]) -> None: ...
def requires_regulator(c: Connectable[VoltageRegulatorPorts]) -> None: ...
def requires_powered[P: PoweredSignalSource](c: Connectable[P]) -> None: ...
def requires_8bits(dac: Connectable[DACPorts[Literal[8]]]) -> None: ...
def accepts_any_dac[N: int](dac: Connectable[DACPorts[N]]) -> N:
    return dac.ports.bits.width

def exercise_types(b: BlockBuilder) -> None:
    s = ResistorSpec(10*kOhm)
    r = b.instantiate("R1", s)
    c = b.instantiate("C1", CeramicCapacitorSpec(100*nF))
    e = b.instantiate("C2", PolarizedElectrolyticCapacitorSpec(10*uF))
    d = b.instantiate("D1", DiodeSpec())

    assert_type(r, Resistor)
    assert_type(r.definition, ResistorSpec)
    assert_type(r.ports, NonPolarizedPorts)
    assert_type(c, CeramicCapacitor)
    assert_type(c.ports, NonPolarizedPorts)
    assert_type(e, PolarizedElectrolyticCapacitor)
    assert_type(e.ports, PolarizedPorts)
    assert_type(d.ports, DiodePorts)

    requires_resistor(r)
    requires_capacitor(c)
    requires_capacitor(e)
    requires_nonpolarized(c)
    requires_polarized(e)
    requires_two_terminals(r)
    requires_two_terminals(c)
    requires_two_terminals(e)
    requires_two_terminals(d)

    vd = b.instantiate("VD", voltage_divider(s, s))
    assert_type(vd, BlockInstance[DividerPorts])
    assert_type(vd.ports, DividerPorts)
    assert_type(extract_ports(vd), DividerPorts)
    requires_powered(vd)

    width: Literal[8] = 8
    dac = b.instantiate("DAC", r2r_ladder(width, 10*kOhm))
    assert_type(dac, BlockInstance[DACPorts[Literal[8]]])
    assert_type(dac.ports.bits.width, Literal[8])
    requires_8bits(dac)
    assert_type(accepts_any_dac(dac), Literal[8])

    ic = b.instantiate("IC", NE555Spec())
    functional = b.instantiate("FUNC", ne555_functional())
    assert_type(ic.ports, Timer555Ports)
    assert_type(functional.ports, Timer555Ports)
```

These fixtures intentionally exercise typing without finalizing the partially constructed builder. Runtime tests must assign all terminal statuses before calling build. Separate tests must verify the typed builder when passed a variable annotated as a structurally compatible Definition[Connectable[P]], including correct availability of interface members even when concrete implementation type is intentionally erased.

A generic implementation must allow structural constraints defined outside the DSL library. Test a third-party nominal interface with vin/out/gnd to show it satisfies PoweredSignalSource without explicit inheritance. Test non-polarized film and bipolar electrolytic spec as RC inputs and a different compatible timer implementation as a timer factory input.

### 15.2 Negative static fixtures

Each marked line below represents an independent expected error. Use checker-specific fixtures or a harness asserting actual errors and locations; do not combine them with normal passing fixtures. If suppression comments are used for test mechanics, enable unused-ignore detection and ensure the expected specific error occurs, not an unrelated error.

```python
def rejected_types(
    b: BlockBuilder,
    s: ResistorSpec,
    r: Resistor,
    c: CeramicCapacitor,
    e: PolarizedElectrolyticCapacitor,
    vd: Connectable[DividerPorts],
) -> None:
    requires_resistor(c)             # ERROR: different definition
    requires_capacitor(r)            # ERROR: not a capacitor
    requires_polarized(c)            # ERROR: wrong interface
    requires_nonpolarized(e)         # ERROR: wrong interface
    requires_resistor(s)             # ERROR: definition is not occurrence
    requires_two_terminals(s)        # ERROR: definition is not connectable
    requires_regulator(vd)           # ERROR: nominal interface mismatch
    requires_powered(r)              # ERROR: missing vin/out/gnd
    _ = r.ports.base                  # ERROR: terminal not provided
    _ = c.ports.positive              # ERROR: no such terminal
    _ = r.definition.capacitance      # ERROR: no such property
    b.net("n", s, r.ports.a)           # ERROR: not a Port
    ResistorSpec(5*V)                 # ERROR: incorrect physical quantity
    rc_lowpass(s, PolarizedElectrolyticCapacitorSpec(10*uF))  # ERROR

    width4: Literal[4] = 4
    dac4 = b.instantiate("DAC4", r2r_ladder(width4, 10*kOhm))
    requires_8bits(dac4)               # ERROR: width differs

def rejects_unknown_width(dac: Connectable[DACPorts[int]]) -> None:
    requires_8bits(dac)               # ERROR: cannot establish exactly 8
```

Additional expected rejection: a bare Block[DividerPorts] must not satisfy Connectable[DividerPorts] or allow direct endpoint access before instantiation. Nominal component aliases with different specification arguments must not be accepted by exact-component consumers even if P is identical. PNP specifications must not satisfy the NPN-only common emitter factory. Incorrect powered-source structural fields or port types must fail. Definition and interface types must not be silently erased by builder inference.

Do not claim static rejection of arbitrary inconsistent Reified[D,P] type parameters, unknown literal cardinality in actual tuples, unrelated scopes, duplicate names, duplicate endpoint membership, hidden electrical shorts, model support, or invalid operational ratings unless a real tested mechanism exists. These are currently runtime validation or electrical analysis responsibilities.

### 15.3 Runtime conformance fixtures

Every test must be isolated so a prior rejection does not contaminate later construction state.

| Test | Expected outcome |
|---|---|
| Instantiate one ResistorSpec twice | Distinct occurrences, same nominal spec |
| Instantiate same composite twice | Fresh scoped endpoints and distinct descendants, stable local names |
| Construct equivalent blocks independently | Same contextual addresses, no shared connectable identity |
| Duplicate occurrence or net name | Reject with useful local context |
| Repeated endpoint within a net | Reject |
| Endpoint assigned to two local nets | Reject |
| Foreign endpoint passed to local net | Reject |
| Export handle passed as local child endpoint | Reject |
| Empty net declaration in v0.1 | Reject; singleton net accepted |
| Endpoint both no-connect and wired | Reject |
| Finalize with unassigned terminal | Reject |
| Finalize intentionally open endpoint | Accept |
| Public interface exposes a local singleton | Accept |
| Two public interface entries bind same local net | Accept, preserve both bindings |
| Child aliases connect two parent local groups | Accept locally; consumer resolves equivalence |
|_same local names in separate child blocks_ | Accept; no implicit connectivity |
| Same-name ground ports not wired | No electrical connection inferred |
| Finite feedback cycle | Accept |
| Infinite structural expansion/cyclic containment | Reject |
| PortVector width 8 with 7 endpoints | Reject |
| PortVector width zero, negative or bool | Reject |
| PortVector with valid immutable ordered ports | Preserve cardinality, order and binding under instantiation |
| r2r_ladder for n=1,4,8 | 2n resistor occurrences, n bit ports plus out/gnd |
| Abstract comparator or timer | Valid DSL; unsupported consumer reports explicit failure |
| Try wiring an inspected private child endpoint | Reject local-scope violation |
| Rebuild reference fixtures | Equivalent topology and deterministic scoped names |

Consumer-facing conformance tests eventually need an independently expected connectivity mapping for each reference circuit, including the half/full rectifier alias distinction, duplicated divider identity and 555 internal clock topology. They must not rely only on snapshots generated from the implementation under test.

### 15.4 Typing prototype gate

Before graph/adapters, verify at least:
- Python 3.14 importability and intended syntax.
- Covariance of Connectable, Definition, Reified, Block and PortVector.
- Accurate inference from Definition[I] through builder instantiation.
- Preservation of nominal aliases, composite interface types and literal width.
- Structural constraints from third-party protocols with read-only properties.
- Positive/negative assignability for the capacitor technology/interface matrix.
- Explicit runtime strategy for inconsistent definition/interface combinations and cross-scope endpoints.
- Valid typing of all reference fixture declarations.

Report exact checker versions, commands and outcomes. If inference of a bare literal widens to int, prefer a typed-literal input or a small explicit helper rather than asserting an unsound type. The existing dimensional package supplies a useful precedent for two-checker positive and negative contracts, generated types only where justified, and runtime/static consistency checks.

## 16. Unresolved decisions and deferred features

### 16.1 Approved semantic decisions (locked for v0.1)

1. Circuit definitions and downstream interpretation are separate; net equivalence across hierarchical compositions is resolved by consumers.
2. Explicit net declarations express complete local junctions; conflicting duplicate endpoint membership is rejected.
3. Every finalized local occurrence terminal is assigned to a declared net or marked intentionally unconnected. An exposed net may have one endpoint.
4. Distinct port names may expose one local net; different local net names need not remain electrically distinct after hierarchy is composed.
5. No name, component type or role implies global connectivity.
6. Local occurrence names are unique, repeated instantiations distinct, equivalent constructions deterministically addressable, separate builds isolated, and internal paths inspectable without public wiring access.
7. Abstract components are lawful definitions; downstream support/realizability is not a DSL validity criterion.
8. Typed hierarchical interfaces combine nominal and structural requirements; definitions and occurrences are distinct; the hybrid named aliases over Reified[D,P] are the intended public convention.
9. Port vectors preserve a width parameter when statically known and validate cardinality at runtime.

### 16.2 Open public API details to settle in the prototype

| Issue | Current proposal | Acceptance/evidence |
|---|---|---|
| Explicit declaration-side vs occurrence-side handle types | Common Port surface with runtime role/scope enforcement | Do not sacrifice precise typed public interfaces or allow foreign/private endpoints; investigate stronger typing only if straightforward |
| Definition[I] construction hook | Method/factory produces fresh I; builder registers and validates | Exact instance type inference in both checkers, no unchecked public construction |
| Reified and block instance representation | Named aliases over generic Reified; concrete BlockInstance alternative allowed | Correct variance, definition preservation and public interface inference |
| Scope identity, equality, hash and paths | Separate value specs from scoped occurrence IDs | Distinct endpoints, deterministic addresses, no cross-build identity leakage |
| Supported interface containers | Frozen dataclasses, ordered immutable tuples, PortVector | Explicit traversal and binding/reification semantics, validate unknown containers |
| Port vector cardinality | Literal-typed N plus runtime check | Correct 4/8/unknown rejection; no unsound literal arithmetic |
| Runtime pairing D/P | Trusted definition hook and validated construction | No forged instance/interface combinations accepted by builder |
| Builder lifecycle | Explicit build within context manager | Predictable failure handling, no implicit build or leaked state |
| Ergonomics | net(name,*ports), expose(net), build(ports=...) | Retain explicit semantics; consider sugar deliberately only after fixtures |

These are not permission to redesign the approved semantics. The implementer should present proposed adjustments and checker evidence if a desired signature fails. Preserve the user-visible intent and negative tests wherever possible.

### 16.3 Deliberately deferred

- Internal graph/AST/relational representation, flattening algorithm and serialization.
- Exact package and module layout, component catalog integration and naming namespaces.
- Optional role-specific terminal types beyond the agreed interfaces, direction systems and electrical contract refinements.
- General symbolic design parameters, parameter provenance and shared parameter binding graphs.
- Dependent arithmetic for widths, arbitrary nested buses, dynamic interface schemas beyond initial examples, and static range/length proofs.
- Device models, simulator adapter contracts, statistical distributions, optimizers and reporting APIs.
- Physical unit/package allocation, pin mappings, geometry, board substrate models, inventory integration, routing and KiCad integration.
- Component behavioral equivalence, electrical ratings verification and model proof systems.
- GUI, separate DSL parser, specialized wiring operators, automatic physical substitutions and implicit construction.

### 16.4 Next implementation step

The first new implementation task should be a typing-only proof of concept, not a simulator integration. Create minimal public interface/value stubs, verify the type contracts in §15, write executable positive/negative fixtures, and report disagreements between mypy and Pyright. Then implement immutable definitions, scoped occurrences, net validation, public interface binding and hierarchical inspection with independent tests. Only once these semantics are stable should consumers be implemented one at a time according to concrete experiments.

The purpose remains a reusable language for electronics experiments. An implementation must serve this goal, not force circuit authors to adopt a particular backend or introduce extra abstraction without evidence.

---

**Specification status:** this v0.1 document consolidates the agreed language design and circuit examples. The public API syntax, type inference and proposed component library have not been independently executed or type-checked; the reference circuits have not been simulated or physically verified. The document does not authorize backend implementation or claim electrical performance. It adds the more explicit polarized electrolytic specification name and a validated export binding/port-vector surface as proposed refinements to the discussion.
