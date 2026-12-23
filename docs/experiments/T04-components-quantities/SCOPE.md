# T04 — Component specification inheritance, aliases, and dimensional inputs

Read specification §§8.3, 9.1–9.3, 12, 14.2–14.3, 14.5–14.6, 14.9–14.11,
15.1–15.3 and 15.4. Own only `docs/experiments/T04-components-quantities/`.

Model the full capacitor specification/interface family and enough of the
resistor/diode/transistor/op-amp/timer vocabulary to test the requirements.
Use the real `dimensional` package for Resistance, Capacitance, Voltage, etc.

Static experiments:
- Preserve exact `CeramicCapacitor`, polarized/bipolar electrolytic aliases,
  `.definition` subclass and `.ports` nominal interface. Accept ceramic, film,
  and bipolar electrolytic as `NonPolarizedCapacitorDef`; reject polarized in
  that factory and vice versa. Check covariance of broad `Capacitor` aliases,
  `CapacitorSpec` common fields, `requires_electrolytic[P: TwoTerminalPorts]`,
  and all two-terminal structural consumers.
- Prove identical P does not make distinct specification arguments acceptable
  to exact consumers. Test NPN vs PNP, BJT covariance, ideal vs physical op-amp
  and comparator definitions, timer and compatible composite substitutions.
- Use real dimensional annotations in specs/factories. Reject `ResistorSpec(5*V)`
  and wrong capacitance/inductance/resistance inputs. Confirm runtime dimensional
  behavior separately. Investigate dataclass inheritance defaults and required
  subclass fields; recommend constructor-compatible field ordering or explicit
  `@dataclass(kw_only=True)` only if evidence requires it.
- Test aliases as static annotations versus constructors/runtime discrimination;
  arbitrary mismatched Reified D/P must not become a trusted runtime component.

Runtime experiments:
- Construct real quantities and verify meaningful invalid dimensions fail.
  Instantiate all capacitor variants, preserve concrete spec/interface values,
  and demonstrate common capacitance access and correct polarity without
  equating nominal interface with electrical equivalence. If broad covariance
  allows definition field narrowing/widening, describe exact runtime guarantees.

Run all six static checkers per `../README.md`; write `report.md` including an
assignability matrix, real dimensional results, and recommended alias/base
declarations. Do not implement unrelated component catalog or simulation logic.
