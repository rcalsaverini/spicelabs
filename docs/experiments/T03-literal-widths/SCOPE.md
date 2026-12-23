# T03 — Literal integer ports, width inference, and cardinality

Read specification §§8.7, 13, 14.9, 15.1–15.4 and 16.1(9)/16.2.
Own only `docs/experiments/T03-literal-widths/`.

Implement a minimal `PortVector[P,N]` (read-only `ports`, `width`), generic
`DACPorts[N]`, `r2r_ladder`-shaped width factory (no actual graph required), and
`accepts_any_dac`. Use `Literal[4]`, `Literal[8]`, unknown `int`, literal and
Final arguments, generic N arguments, and inferred list/tuple results where
relevant.

Static experiments:
- Assert exact `PortVector[Port, Literal[8]]`, `DACPorts[Literal[8]]`, returned
  `Block[DACPorts[Literal[8]]]`, `.bits.width`, and factory generic return.
  Test `Literal[8]` arguments against `Literal[4]` consumers, unknown int
  against literal consumers, and `bool` where typing can distinguish it.
- Compare constructor `PortVector(width=width, ports=...)` inference,
  explicitly annotated result, generic function return, and any proposed helper.
  Determine whether a checker ever proves tuple length. Test valid and invalid
  literal/tuple combinations independently; expected static tuple-length
  rejection is not required unless a real sound mechanism exists.
- Determine whether read-only PortVector and DACPorts infer covariance in P and
  N and whether covariance in integer literals is useful/sound. Test `N: int`
  upper-bound behavior and dynamic widths without unsound casts.

Runtime experiments on real 3.14:
- Enforce `type(width) is int`, positive width, tuple storage, exact count,
  order, immutable published ports, and `width == len(ports)`. Reject bool,
  zero, negative, non-int, list input if immutable tuples are required, and
  mismatched counts including width 8/count 7 and literal 1/0 cases.
- Record generic alias construction/runtime `__orig_class__` behavior, but do
  not use it as a trusted substitute for runtime width validation. Test 1, 4,
  8 occurrence-count formulas in a lightweight ladder prototype if included.

Run all six static checkers per `../README.md` and write `report.md` with exact
signatures and an explicit static/runtime responsibility boundary.
