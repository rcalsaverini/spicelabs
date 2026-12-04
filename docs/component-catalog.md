# Component catalog

`electronics/models/parts.toml` is the metadata source. Read it through
`spicelab.adapters.parts_catalog.PartsCatalog(models_dir)`. Look up a catalog
key with `lookup(key)` (case-insensitive). It returns a detached dictionary or
`None` for an unknown key. A missing file gives an empty catalog. Invalid or
ambiguous records raise `spicelab.domain.parts.CatalogError` at load time with
the file path and, for record errors, the catalog key.

## Record fields

| Field | Meaning |
| --- | --- |
| Catalog key | Stable selection key. Select an exact variant explicitly. |
| `category` | Required. One of `axial_resistor`, `nonpolar_capacitor`, `electrolytic_capacitor`, `diode`, `led`, `bjt`, `dip_device`, `tactile_switch`, or `trimmer`. |
| `terminals` | Required list of distinct logical terminal IDs. List order carries no physical or SPICE positional meaning. |
| `polarity` | Optional `polarized` or `nonpolar`. Terminal roles are identified by their logical names. Read the variant's orientation for physical markings. |
| `spice` | Optional `name`, local library `file`, SPICE declaration `type`, `provenance`, `source`, and optional `conditions`. Provenance is `idealized`, `generic`, `manufacturer_supplied`, or `experimentally_fitted`. The simulator still owns include resolution. |
| `physical` | Optional manufacturer, manufacturer part number (`mpn`), package, variant, datasheet URL (`source`), and section or drawing (`reference`). |
| `physical.transistor_type` | Optional sourced BJT type, `NPN` or `PNP`. Omission means the manufactured part type is unknown. |
| `physical.pins` | Map from datasheet pin identifiers (strings, including numeric labels) to logical terminals. Multiple physical pins may implement the same terminal. |
| `physical.pin_count`, `physical.pin_order`, `physical.orientation` | Optional total pin count, ordered list of mapped pin IDs, and description of the viewing frame and identifying marks. The order is relative to the documented orientation and can describe numbered order around a DIP. |
| `physical.dimensions_mm`, `physical.lead_spacing_mm` | Optional maps of named positive millimetre values. Identify the relevant axis and min/max qualifiers in the names where applicable. |
| `nominal`, `ratings` | An optional nominal quantity and a map of named ratings. Each quantity has a finite numeric `value`, explicit `unit` (use SI), and optional `conditions`. Record derating and test conditions with the rating where applicable. |
| `tolerance_fraction` | Optional symmetric fractional tolerance on the nominal value, e.g. `0.05` for ±5%. It carries no distribution assumption. |

Omitted optional keys mean **unknown or unspecified**. In particular, an
absent mapping, order, geometry, rating or tolerance has no implicit default.
A mapping can be partial. An order, when supplied, lists each mapped pin once.
A known count can exceed the number of mapped pins. Before use in physical
extraction (#8), planning (#10), or component selection (#12), consumers need
to check that the record provides the particular facts their operation requires.
Use exact terminal IDs and require independent evidence for any missing data.
A generic record or package label cannot establish the mapping for a physical
part. A verified physical variant does not certify a SPICE model. Consumers can
use `check_bjt_model_type(record, model_type)` from `spicelab.domain.parts`
when a SPICE declaration kind is available. It raises for contradictory
known NPN/PNP types, returns `True` for a type match, and returns `None`
when this check is unavailable or inapplicable.

A pin claim requires manufacturer, MPN, package, variant, source, reference,
and orientation. The loader rejects duplicate catalog keys, duplicate
manufacturer/MPN/variant identities, conflicting TOML pin assignments, and
invalid terminal references or orderings. Validation checks the structure and
consistency of claims. Datasheet review establishes their factual basis.

The flat `kind`, `package`, and `pin_labels` fields are the existing SKiDL
reader's metadata. Use `category`, `terminals`, and `physical` for new
consumers. The older flat `model` field has moved to `spice.name`. InSpice builds
local YAML index sidecars when SKiDL scans the model libraries. Those caches
include machine-local paths and are ignored by Git. The original library
contents and simulation include paths are preserved.

## Category-specific electrical rules

Terminal roles in the table are exact IDs and may appear in any order.
Polarity is optional and must agree with the listed value when supplied.

| Category | Logical terminals | Polarity if supplied | Nominal unit if supplied |
| --- | --- | --- | --- |
| Axial resistor | Two distinct IDs | Nonpolar | `ohm` or `Ω` |
| Nonpolar capacitor | Two distinct IDs | Nonpolar | `F` |
| Electrolytic capacitor | `+`, `-` | Polarized | `F` |
| Diode or LED | `A`, `K` | Polarized | — |
| Discrete BJT | `C`, `B`, `E` | Polarized | — |
| DIP device | At least two device-specific IDs | Device-specific | — |
| Tactile switch | At least two contact IDs, including three-terminal changeover switches | Nonpolar | — |
| Trimmer | `end_1`, `wiper`, `end_2` | Nonpolar | `ohm` or `Ω` |

Resistance and capacitance nominal values must be strictly positive. Express
prefixes in the numeric value, for example `{ value = 4.7e-6, unit = "F" }`
for 4.7 µF. A dash indicates no category-specific nominal unit rule. Ratings
retain their signed values, including negative PNP transistor limits.
Terminal counts refer to logical terminals. A tactile switch can still map
several physical pins to each contact.

## Shipped evidence

- The BC547, BC557 and 1N4148 model headers identify the libraries as generic
  approximations. Upstream parameter provenance is unknown.
- onsemi BC557BTA uses leadformed case 135AR. The pin diagram and ordering
  table document the collector, base and emitter assignments for this variant. [onsemi BC556BTA/D](https://www.onsemi.com/pdf/datasheet/bc556bta-d.pdf)
- Texas Instruments LM393P uses the P (PDIP-8) package. Figure 4-1 and Table
  4-1 document the package orientation and all eight terminal assignments. [TI LM393 datasheet](https://www.ti.com/lit/ds/symlink/lm393.pdf)
- Vishay 1N4148-TAP uses the axial DO-35 (DO-204AH) case. The datasheet
  identifies the cathode band and records body dimensions and ratings. The
  catalog leaves numbered pins and mounted lead spacing unspecified. [Vishay 81857](https://www.vishay.com/docs/81857/1n4148.pdf)

Generic passive, LED, switch and trimmer entries describe terminal roles.
Their ordering, geometry, ratings and tolerances depend on the selected part.
