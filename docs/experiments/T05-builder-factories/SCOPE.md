# T05 — Builder/build inference and all reference factory signatures

Read all of §14 plus §§3, 7, 8.2, 8.6, 10, 11, 12, 15 and 16.2.
Own only `docs/experiments/T05-builder-factories/`.

Create lightweight static-only stubs and declarations that exercise every §14
factory's typed public contract. Runtime graph algorithms belong to T06/T07, not
this task; use `...` bodies only where checking declarations rather than running
them, and include executable factory bodies where inference is under test.

Experiments:
- Reproduce voltage_divider, rc_lowpass, rlc_lowpass, wheatstone_bridge,
  common_emitter, precision_rectifier (half and full), r2r_ladder signature,
  voltage_doubler, ne555_functional, and oscillator. Include all named port
  dataclasses, related specs, typed aliases, and `assert_type` on externally
  visible results. Focus on inference, not electrical modeling.
- Exercise `b.instantiate` for primitives, blocks, abstract comparator/timer/
  latch/buffer/controlled-sink definitions; preserve fields for nominal and
  structural consumers. Show `b.build(ports=P)` returns exactly `Block[P]` and
  rejects wrong or incomplete interface constructor arguments where typing can.
- Test both `.expose(net)` bindings and interface construction; connect Port but
  reject Net, Definition, Block, arbitrary object, and known wrong endpoints.
  Keep roles/scopes as runtime responsibilities unless a sound static refinement
  passes required tools.
- Check factory arguments annotated `Definition[Connectable[P]]` accept distinct
  primitive/composite implementations, exact nominal constraints still reject
  wrong shapes, and type erasure at an API boundary retains P's members. Test
  branch-dependent unions of definitions and generic inference widening; report
  any unexpected return-type erasure.
- Translate independent §15.2 cases involving factories into marked negatives.
  Verify that static fixtures do not call `build()` at runtime with unfinished
  statuses. Do not weaken annotations just to force all §14 code to type-check.

Run all six tools using `../README.md`; write `report.md` mapping every §14
factory and §15 negative case to evidence. List examples needing spec correction
(e.g. missing types or signatures) separately from checker incompatibilities.
Recommend exact overload/generic signatures only if experiments justify them.
