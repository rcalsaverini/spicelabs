# Physical netlist contract

A device under test (DUT) contains the components and connections intended
for physical assembly, plus the interfaces through which it connects to
external equipment. A simulation bench supplies stimuli, power, loads and
measurements under a specific set of experimental conditions.

## Authoring a DUT and bench

Build the DUT with ordinary SKiDL parts and nets. Annotate each part with
`physical_part(part, catalog_key)`, then call `declare_dut` with a stable
design name and its external terminals. Give parts stable references and
use explicit names for reusable block instances. A terminal declaration
pairs an interface label with a SKiDL net and an `InterfaceKind` of
`power`, `ground`, `input`, `output` or `bidirectional`.

```python
from skidl.pyspice import Net, R, V

from spicelab import (
    InterfaceKind,
    SimulationRole,
    declare_dut,
    physical_netlist,
    physical_part,
    simulation_part,
)


def resistor_dut():
    signal = Net("INPUT")
    ground = Net.fetch("0", fixed_name=True)
    resistor = physical_part(R(value=1_000), "axial-resistor")
    resistor.ref = "RLOAD"
    resistor[1] += signal
    resistor[2] += ground
    declare_dut(
        "resistor_load",
        interfaces={
            "input": (signal, InterfaceKind.INPUT),
            "return": (ground, InterfaceKind.GROUND),
        },
    )
    return signal, ground


def bench():
    signal, ground = resistor_dut()
    drive = simulation_part(V(value=5), SimulationRole.STIMULUS)
    drive["p"] += signal
    drive["n"] += ground


assert physical_netlist(bench) == physical_netlist(resistor_dut)
```

Declare the DUT after creating and connecting its physical parts, then
add any fixtures to the returned nets. The declaration captures the
physical connectivity at that point. A later fixture alias or wire can
change simulated connectivity or solver names without rewriting DUT
connectivity. Establish physical part references, nominal values and model
names before the declaration as well. Physical extraction rejects any
later change to those attributes on the SKiDL parts.

Annotate each excluded part with its purpose. Use `STIMULUS` for a drive
signal, `IDEAL_SOURCE` for an ideal supply or bias, `INSTRUMENT` for
simulation probes or meters, `EXTERNAL_LOAD` for a load connected from the
bench side, and `FIXTURE` for other test setup parts. A resistor intended
to be assembled in the DUT is a `physical_part` even when its electrical
function is to load an output. Mark a virtual substitute for DUT behavior
as `BEHAVIORAL`. Physical extraction fails until there is a physical
implementation. Ideal source and behavioral primitives cannot be made
physical by supplying a catalog key. Bench commands that only simulate
can continue to use ordinary SKiDL without a DUT declaration.

## Consumer contract for placement and schematic rendering

- `Netlist.name` is the declared design name. `components` is a tuple
  sorted by case-insensitive component reference. Each component has a
  stable `ref`, a `catalog_key` and validated `category`, and its authored
  `value` and simulation `model` when available. Resolve physical part
  metadata through the same component catalog key.
- `Component.terminals` maps **logical catalog terminal IDs** to net IDs
  or `None` for open and explicitly no-connect terminals. The default
  binding matches a logical terminal ID to a SKiDL pin name or number,
  case-insensitively. Use `terminal_pins={"A": "1", "K": "2"}` when
  the symbol and catalog use different labels. These numbers select pins
  on the SKiDL symbol. The catalog's documented physical pin mapping is
  the source for assembly pin numbers.
- `Netlist.interfaces` is a tuple of `ExternalTerminal(name, net, kind)`
  records sorted by case-insensitive interface label. Different interface
  labels may refer to the same electrical net when that connection is
  intentional. A net referenced only by an interface is still part of the
  contract. There is no inferred supply map from voltage-source references.
- Net IDs are the lower-case SPICE spellings at declaration. Intentional
  SKiDL connections merge segments. Two distinct electrical groups whose
  names normalize to the same ID raise an error with the conflicting
  names. Ground node `0` and a separate net named `GND` have distinct IDs
  unless the DUT explicitly connects them.
- Missing role declarations, duplicate component or interface identities,
  unknown catalog keys, contradictory catalog claims, ambiguous logical
  terminal bindings and connected symbol pins without a logical terminal
  are errors. The graph omits fixture components and fixture-only nets.

The existing breadboard adapter can preview the two-lead nonpolar RC
example using its generic two-lead footprint. Physical pin mapping,
footprint verification, board constraints and schematic rendering are
separate consumers of this graph. The RC report is a layout preview with
generic component descriptions. The behavioral comparator experiment
produces its simulation plot, and a physical planning request for it fails.
