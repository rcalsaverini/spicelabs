"""Asserted runtime checks for T04 component specifications and quantities.

Run from the repository root:

UV_CACHE_DIR=/tmp/uv-cache-spicelabs \
PYTHONPATH=circuit/src:dimensional/src:docs/experiments/T04-components-quantities \
  uv run python docs/experiments/T04-components-quantities/runtime_probe.py

These are disposable probes, not production behavior or electrical validation.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, fields
from typing import TypeAliasType

from dimensional import (
    Capacitance,
    Current,
    DimensionError,
    Inductance,
    Power,
    Quantity,
    Resistance,
    Time,
    V,
    Voltage,
    kOhm,
    mA,
    mH,
    mW,
    nF,
    Ohm,
    uF,
    uH,
)

from prototype import (
    BJTPorts,
    BJTSpec,
    BipolarElectrolyticCapacitorSpec,
    Capacitor,
    CapacitorSpec,
    CeramicCapacitor,
    CeramicCapacitorSpec,
    ComparatorPorts,
    ComparatorSpec,
    CompositeComparatorSpec,
    CompositeOpAmpSpec,
    DiodePorts,
    DiodeSpec,
    ElectrolyticCapacitorSpec,
    FilmCapacitorSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    InductorSpec,
    NE555,
    NE555Functional,
    NE555Spec,
    NPNTransistor,
    NPNTransistorSpec,
    NonPolarizedCapacitor,
    NonPolarizedCapacitorDef,
    NonPolarizedPorts,
    OpAmpPorts,
    OpAmpSpec,
    PNPTransistorSpec,
    PolarizedCapacitor,
    PolarizedCapacitorDef,
    PolarizedElectrolyticCapacitorSpec,
    PolarizedPorts,
    Port,
    Reified,
    Resistor,
    ResistorSpec,
    Timer555Ports,
    TwoTerminalPorts,
    accept_non_polarized,
    accept_polarized,
    comparator_ports,
    half_wave_reservoir,
    instantiate_definition,
    nominal_parallel_capacitance,
    npn_stage,
    opamp_ports,
    pnp_stage,
    rc_lowpass_design,
    requires_bjt,
    requires_capacitor,
    requires_comparator,
    requires_electrolytic,
    requires_ideal_comparator,
    requires_ideal_opamp,
    requires_nonpolarized,
    requires_nonpolarized_interface,
    requires_npn,
    requires_opamp,
    requires_pnp,
    requires_polarized,
    requires_polarized_interface,
    requires_resistor,
    requires_timer555,
    requires_two_terminal_resistive,
    requires_two_terminals,
    rlc_lowpass_design,
    timer555_astable_parts,
    timer555_ports,
)

_checks = 0


def check(condition: bool, label: str) -> None:
    global _checks
    _checks += 1
    assert condition, label


def expect_raises(
    error_type: type[Exception],
    function: Callable[[], object],
    message_fragment: str,
    label: str,
) -> None:
    global _checks
    _checks += 1
    try:
        function()
    except error_type as error:
        assert message_fragment in str(error), (
            f"{label}: expected {message_fragment!r} in {error!r}"
        )
    else:
        raise AssertionError(f"{label}: expected {error_type.__name__}")


def probe_dimensional_core() -> None:
    check(10 * kOhm == Resistance(10_000.0), "10 kOhm value")
    check(10 * kOhm == 10_000 * Ohm, "kOhm vs Ohm")
    check(kOhm == Resistance(1_000.0), "kOhm definition")
    check(isinstance(10 * kOhm, Resistance), "kOhm is Resistance")
    check(not isinstance(10 * kOhm, Voltage), "Resistance is not Voltage")
    check((100 * nF).is_close(Capacitance(1e-7)), "100 nF value")
    check((10 * uF).is_close(Capacitance(1e-5)), "10 uF value")
    check((10 * uH).is_close(Inductance(1e-5)), "10 uH value")
    check(10 * mH == Inductance(1e-2), "10 mH value")
    check(50 * V == Voltage(50.0), "50 V value")
    check(250 * mW == Power(0.25), "250 mW value")
    check(200 * mA == Current(0.2), "200 mA value")

    check((100 * nF + 100 * nF).is_close(Capacitance(2e-7)), "parallel ideal sum")
    check(
        (5 * V / (10 * kOhm)).is_close(Current(0.0005)),
        "Ohm law voltage/resistance",
    )
    check(
        (10 * kOhm * 100 * nF).is_close(Time(1e-3)),
        "RC time constant",
    )
    check(
        (5 * V * 200 * mA).is_close(Power(1.0)),
        "voltage * current = power",
    )

    # Invalid addition/subtraction fails; derived multiplication/division is
    # meaningful dimensional algebra, not an error.
    expect_raises(
        DimensionError,
        lambda: Resistance(10) + Voltage(5),
        "Incompatible quantities: Resistance and Voltage",
        "Resistance + Voltage",
    )
    expect_raises(
        DimensionError,
        lambda: 10 * kOhm + 10 * nF,
        "Incompatible quantities: Resistance and Capacitance",
        "Resistance + Capacitance",
    )
    derived = 5 * V / (10 * nF)
    check(isinstance(derived, Quantity), "derived dimension is a Quantity")
    check(derived.value == 5e8, "derived V/F magnitude")

    expect_raises(
        TypeError,
        lambda: Resistance(True),
        "Magnitude must be a real scalar",
        "bool magnitude",
    )
    expect_raises(
        TypeError,
        lambda: Resistance("10"),
        "Magnitude must be a real scalar",
        "string magnitude",
    )
    expect_raises(
        ValueError,
        lambda: Resistance(float("nan")),
        "Magnitude must be finite",
        "NaN magnitude",
    )
    expect_raises(
        ValueError,
        lambda: Resistance(float("inf")),
        "Magnitude must be finite",
        "infinite magnitude",
    )


def probe_component_validation() -> None:
    resistor = ResistorSpec(10 * kOhm, tolerance=0.05, rated_power=250 * mW)
    check(resistor.resistance == 10 * kOhm, "resistor resistance preserved")
    check(resistor.tolerance == 0.05, "resistor tolerance preserved")
    check(resistor.rated_power == 250 * mW, "resistor power preserved")
    inductor = InductorSpec(10 * mH, tolerance=0.1)
    check(inductor.inductance == 10 * mH, "inductor inductance preserved")
    check(inductor.tolerance == 0.1, "inductor tolerance preserved")
    ceramic = CeramicCapacitorSpec(
        100 * nF, rated_voltage=50 * V, tolerance=0.1, dielectric="X7R"
    )
    check(ceramic.capacitance == 100 * nF, "ceramic capacitance preserved")
    check(ceramic.rated_voltage == 50 * V, "ceramic voltage preserved")
    check(ceramic.dielectric == "X7R", "ceramic dielectric preserved")
    diode = DiodeSpec(
        part="1N4148",
        max_reverse_voltage=100 * V,
        max_forward_current=200 * mA,
    )
    check(diode.part == "1N4148", "diode part preserved")
    check(diode.max_reverse_voltage == 100 * V, "diode voltage preserved")
    check(diode.max_forward_current == 200 * mA, "diode current preserved")
    check(DiodeSpec().max_reverse_voltage is None, "unknown voltage stays None")
    check(DiodeSpec().max_forward_current is None, "unknown current stays None")

    expect_raises(
        TypeError,
        lambda: ResistorSpec(5 * V),
        "resistance must be Resistance",
        "Voltage as resistance",
    )
    expect_raises(
        TypeError,
        lambda: ResistorSpec(5.0),
        "resistance must be Resistance",
        "bare float as resistance",
    )
    expect_raises(
        TypeError,
        lambda: InductorSpec(10 * nF),
        "inductance must be Inductance",
        "Capacitance as inductance",
    )
    expect_raises(
        TypeError,
        lambda: InductorSpec(5 * V),
        "inductance must be Inductance",
        "Voltage as inductance",
    )
    expect_raises(
        TypeError,
        lambda: CeramicCapacitorSpec(10 * kOhm),
        "capacitance must be Capacitance",
        "Resistance as ceramic capacitance",
    )
    expect_raises(
        TypeError,
        lambda: FilmCapacitorSpec(10 * uH),
        "capacitance must be Capacitance",
        "Inductance as film capacitance",
    )
    expect_raises(
        TypeError,
        lambda: PolarizedElectrolyticCapacitorSpec(5 * V),
        "capacitance must be Capacitance",
        "Voltage as polarized capacitance",
    )
    expect_raises(
        TypeError,
        lambda: CeramicCapacitorSpec(100 * nF, rated_voltage=5 * Ohm),
        "rated_voltage must be Voltage",
        "Resistance as rated_voltage",
    )
    expect_raises(
        TypeError,
        lambda: ResistorSpec(10 * kOhm, rated_power=5 * V),
        "rated_power must be Power",
        "Voltage as rated_power",
    )
    expect_raises(
        TypeError,
        lambda: DiodeSpec(max_reverse_voltage=5 * Ohm),
        "max_reverse_voltage must be Voltage",
        "Resistance as diode voltage",
    )
    expect_raises(
        TypeError,
        lambda: DiodeSpec(max_forward_current=5 * V),
        "max_forward_current must be Current",
        "Voltage as diode current",
    )
    expect_raises(
        TypeError,
        lambda: CeramicCapacitorSpec(100 * nF, tolerance=5 * V),
        "tolerance must be a float",
        "Voltage as tolerance",
    )
    expect_raises(
        TypeError,
        lambda: ResistorSpec(10 * kOhm, tolerance=True),
        "tolerance must be a float",
        "bool as tolerance",
    )
    expect_raises(
        TypeError,
        lambda: ResistorSpec(10 * kOhm, tolerance="5%"),
        "tolerance must be a float",
        "string as tolerance",
    )

    expect_raises(
        ValueError,
        lambda: ResistorSpec(Resistance(0)),
        "resistance must be positive and finite",
        "zero resistance",
    )
    expect_raises(
        ValueError,
        lambda: ResistorSpec(Resistance(-1)),
        "resistance must be positive and finite",
        "negative resistance",
    )
    expect_raises(
        ValueError,
        lambda: InductorSpec(Inductance(0)),
        "inductance must be positive and finite",
        "zero inductance",
    )
    expect_raises(
        ValueError,
        lambda: CeramicCapacitorSpec(Capacitance(0)),
        "capacitance must be positive and finite",
        "zero ceramic capacitance",
    )
    expect_raises(
        ValueError,
        lambda: FilmCapacitorSpec(Capacitance(-1e-9)),
        "capacitance must be positive and finite",
        "negative film capacitance",
    )
    expect_raises(
        ValueError,
        lambda: PolarizedElectrolyticCapacitorSpec(Capacitance(0)),
        "capacitance must be positive and finite",
        "zero polarized capacitance",
    )
    expect_raises(
        ValueError,
        lambda: BipolarElectrolyticCapacitorSpec(Capacitance(0)),
        "capacitance must be positive and finite",
        "zero bipolar capacitance",
    )
    expect_raises(
        ValueError,
        lambda: CeramicCapacitorSpec(100 * nF, rated_voltage=Voltage(0)),
        "rated_voltage must be positive and finite",
        "zero rated voltage",
    )
    expect_raises(
        ValueError,
        lambda: ResistorSpec(10 * kOhm, rated_power=Power(0)),
        "rated_power must be positive and finite",
        "zero rated power",
    )
    expect_raises(
        ValueError,
        lambda: DiodeSpec(max_reverse_voltage=Voltage(-1)),
        "max_reverse_voltage must be positive and finite",
        "negative diode voltage",
    )
    expect_raises(
        ValueError,
        lambda: DiodeSpec(max_forward_current=Current(0)),
        "max_forward_current must be positive and finite",
        "zero diode current",
    )

    check(ResistorSpec(10 * kOhm, tolerance=0.0).tolerance == 0.0, "zero tolerance")
    check(
        ResistorSpec(10 * kOhm, tolerance=0.999).tolerance == 0.999,
        "near-one tolerance",
    )
    for bad_tolerance in (-0.01, 1.0, 1.5, float("nan"), float("inf")):
        expect_raises(
            ValueError,
            lambda bad=bad_tolerance: ResistorSpec(10 * kOhm, tolerance=bad),
            "tolerance must be finite and in [0, 1)",
            f"tolerance {bad_tolerance!r}",
        )


def probe_capacitor_matrix() -> None:
    ceramic_spec = CeramicCapacitorSpec(
        100 * nF, rated_voltage=50 * V, tolerance=0.1, dielectric="X7R"
    )
    film_spec = FilmCapacitorSpec(1 * uF, rated_voltage=63 * V, tolerance=0.05)
    polarized_spec = PolarizedElectrolyticCapacitorSpec(10 * uF, rated_voltage=25 * V)
    bipolar_spec = BipolarElectrolyticCapacitorSpec(10 * uF, tolerance=0.2)

    ceramic = ceramic_spec.instantiate("C1")
    film = film_spec.instantiate("C2")
    polarized = polarized_spec.instantiate("C3")
    bipolar = bipolar_spec.instantiate("C4")

    for occurrence, spec, concrete, ports_type, expected in (
        (ceramic, ceramic_spec, CeramicCapacitorSpec, NonPolarizedPorts, 100 * nF),
        (film, film_spec, FilmCapacitorSpec, NonPolarizedPorts, 1 * uF),
        (
            polarized,
            polarized_spec,
            PolarizedElectrolyticCapacitorSpec,
            PolarizedPorts,
            10 * uF,
        ),
        (
            bipolar,
            bipolar_spec,
            BipolarElectrolyticCapacitorSpec,
            NonPolarizedPorts,
            10 * uF,
        ),
    ):
        check(isinstance(occurrence, Reified), f"{concrete.__name__} is Reified")
        check(occurrence.definition is spec, f"{concrete.__name__} spec preserved")
        check(type(occurrence.definition) is concrete, f"{concrete.__name__} concrete")
        check(
            isinstance(occurrence.definition, CapacitorSpec),
            f"{concrete.__name__} is CapacitorSpec",
        )
        check(type(occurrence.ports) is ports_type, f"{concrete.__name__} ports type")
        check(
            occurrence.definition.capacitance == expected,
            f"{concrete.__name__} common capacitance",
        )
        check(
            isinstance(occurrence.ports, TwoTerminalPorts),
            f"{concrete.__name__} structurally two-terminal",
        )

    check(
        ceramic.ports.terminals == (ceramic.ports.a, ceramic.ports.b),
        "non-polarized terminal order",
    )
    check(ceramic.ports.a is not ceramic.ports.b, "non-polarized endpoints distinct")
    check(
        polarized.ports.terminals
        == (polarized.ports.positive, polarized.ports.negative),
        "polarized terminal order positive then negative",
    )
    check(
        polarized.ports.positive is not polarized.ports.negative,
        "polarized endpoints distinct",
    )
    check(not isinstance(polarized.ports, NonPolarizedPorts), "polarized not nonpolarized")
    check(not isinstance(ceramic.ports, PolarizedPorts), "nonpolarized not polarized")
    check(hasattr(polarized.ports, "positive"), "polarized exposes positive")
    check(not hasattr(ceramic.ports, "positive"), "nonpolarized has no positive")

    check(
        nominal_parallel_capacitance(ceramic, polarized).is_close(
            Capacitance(10.1e-6)
        ),
        "nominal 100 nF + 10 uF = 10.1 uF",
    )
    check(
        nominal_parallel_capacitance(film, bipolar).is_close(Capacitance(11e-6)),
        "nominal 1 uF + 10 uF = 11 uF",
    )

    # Factory input contract: accept concrete variants, preserve the runtime
    # definition object, and reject the opposite nominal interface.
    for spec, concrete, expected in (
        (ceramic_spec, CeramicCapacitorSpec, 100 * nF),
        (film_spec, FilmCapacitorSpec, 1 * uF),
        (bipolar_spec, BipolarElectrolyticCapacitorSpec, 10 * uF),
    ):
        accepted = accept_non_polarized(spec)
        check(accepted.definition is spec, "nonpolarized factory keeps spec object")
        check(type(accepted.definition) is concrete, "nonpolarized factory concrete")
        check(
            isinstance(accepted.definition, CapacitorSpec),
            "nonpolarized factory common base",
        )
        check(type(accepted.ports) is NonPolarizedPorts, "nonpolarized factory ports")
        check(
            accepted.definition.capacitance == expected,
            "nonpolarized factory capacitance",
        )
    accepted_polarized = accept_polarized(polarized_spec)
    check(
        accepted_polarized.definition is polarized_spec,
        "polarized factory keeps spec object",
    )
    check(type(accepted_polarized.ports) is PolarizedPorts, "polarized factory ports")
    check(
        accepted_polarized.ports.positive
        is accepted_polarized.ports.terminals[0],
        "polarized factory preserves positive orientation",
    )

    expect_raises(
        TypeError,
        lambda: accept_non_polarized(polarized_spec),
        "factory requires a non-polarized capacitor definition",
        "polarized rejected by nonpolarized factory",
    )
    expect_raises(
        TypeError,
        lambda: rc_lowpass_design(ResistorSpec(10 * kOhm), polarized_spec),
        "factory requires a non-polarized capacitor definition",
        "polarized rejected by RC factory",
    )
    expect_raises(
        TypeError,
        lambda: accept_polarized(ceramic_spec),
        "factory requires a polarized capacitor definition",
        "ceramic rejected by polarized factory",
    )
    expect_raises(
        TypeError,
        lambda: accept_polarized(film_spec),
        "factory requires a polarized capacitor definition",
        "film rejected by polarized factory",
    )
    expect_raises(
        TypeError,
        lambda: accept_polarized(bipolar_spec),
        "factory requires a polarized capacitor definition",
        "bipolar rejected by polarized factory",
    )
    expect_raises(
        TypeError,
        lambda: half_wave_reservoir(ceramic_spec),
        "factory requires a polarized capacitor definition",
        "ceramic rejected as rectifier reservoir",
    )

    parts = rc_lowpass_design(ResistorSpec(10 * kOhm), ceramic_spec)
    check(parts.resistor.name == "R1", "RC resistor occurrence name")
    check(parts.capacitor.name == "C1", "RC capacitor occurrence name")
    check(parts.resistor.definition.resistance == 10 * kOhm, "RC resistance")
    check(parts.capacitor.definition is ceramic_spec, "RC ceramic spec preserved")
    check(
        isinstance(parts.capacitor.definition, CeramicCapacitorSpec),
        "RC ceramic concrete runtime definition",
    )
    time_constant = (
        parts.resistor.definition.resistance
        * parts.capacitor.definition.capacitance
    )
    check(isinstance(time_constant, Time), "RC time constant has Time dimension")
    check(time_constant.is_close(Time(1e-3)), "10 kOhm * 100 nF = 1 ms")
    film_parts = rc_lowpass_design(ResistorSpec(10 * kOhm), film_spec)
    bipolar_parts = rc_lowpass_design(ResistorSpec(10 * kOhm), bipolar_spec)
    check(
        isinstance(film_parts.capacitor.definition, FilmCapacitorSpec),
        "RC film concrete runtime definition",
    )
    check(
        isinstance(
            bipolar_parts.capacitor.definition,
            BipolarElectrolyticCapacitorSpec,
        ),
        "RC bipolar concrete runtime definition",
    )
    rlc_parts = rlc_lowpass_design(
        ResistorSpec(100 * kOhm), InductorSpec(10 * mH), ceramic_spec
    )
    check(rlc_parts.resistor.name == "R1", "RLC resistor occurrence name")
    check(rlc_parts.inductor.name == "L1", "RLC inductor occurrence name")
    check(
        rlc_parts.inductor.definition.inductance == 10 * mH,
        "RLC inductance preserved",
    )
    check(
        rlc_parts.capacitor.definition is ceramic_spec,
        "RLC ceramic spec preserved",
    )
    check(
        isinstance(rlc_parts.capacitor.definition, CeramicCapacitorSpec),
        "RLC ceramic concrete runtime definition",
    )
    expect_raises(
        TypeError,
        lambda: rlc_lowpass_design(
            ResistorSpec(100 * kOhm), InductorSpec(10 * mH), polarized_spec
        ),
        "factory requires a non-polarized capacitor definition",
        "polarized rejected by RLC factory",
    )

    reservoir = half_wave_reservoir(polarized_spec)
    check(reservoir.definition is polarized_spec, "reservoir spec preserved")
    check(type(reservoir.ports) is PolarizedPorts, "reservoir polarized ports")
    check(
        reservoir.ports.terminals
        == (reservoir.ports.positive, reservoir.ports.negative),
        "reservoir polarity order",
    )

    # Broad covariance widens only the static view; it does not slice or copy
    # the occurrence, its definition, or its nominal ports at runtime.
    broad: Capacitor = ceramic
    check(broad.definition is ceramic_spec, "broad view keeps definition object")
    check(
        isinstance(broad.definition, CeramicCapacitorSpec),
        "broad view keeps concrete subclass",
    )
    check(broad.definition.dielectric == "X7R", "broad view keeps subclass field")
    nonpolarized_view: NonPolarizedCapacitor = ceramic
    check(
        nonpolarized_view.definition is ceramic_spec,
        "nonpolarized view keeps definition object",
    )
    check(
        type(nonpolarized_view.ports) is NonPolarizedPorts,
        "nonpolarized view keeps ports object",
    )
    broad_polarized: Capacitor = polarized
    check(
        type(broad_polarized.ports) is PolarizedPorts,
        "broad polarized view keeps nominal ports",
    )
    check(
        not isinstance(broad_polarized.ports, NonPolarizedPorts),
        "broad polarized view does not become nonpolarized",
    )

    check(requires_capacitor(ceramic) is ceramic_spec, "requires_capacitor definition")
    check(requires_polarized(polarized) is polarized.ports, "requires_polarized ports")
    check(
        requires_nonpolarized(ceramic) is ceramic.ports,
        "requires_nonpolarized ports",
    )
    check(
        requires_nonpolarized_interface(film) is film.ports,
        "nonpolarized interface ports",
    )
    check(
        requires_polarized_interface(polarized) is polarized.ports,
        "polarized interface ports",
    )
    check(
        requires_two_terminals(polarized)
        == (polarized.ports.positive, polarized.ports.negative),
        "two-terminal order for polarized",
    )
    check(
        requires_two_terminals(ceramic)
        == (ceramic.ports.a, ceramic.ports.b),
        "two-terminal order for ceramic",
    )
    diode = DiodeSpec().instantiate("D1")
    check(type(diode.ports) is DiodePorts, "diode nominal ports")
    check(diode.ports.terminals == (diode.ports.anode, diode.ports.cathode), "diode order")
    check(
        requires_two_terminals(diode) == (diode.ports.anode, diode.ports.cathode),
        "diode structurally two-terminal",
    )
    resistor = ResistorSpec(10 * kOhm).instantiate("R1")
    check(requires_resistor(resistor) is resistor.definition, "requires_resistor spec")
    check(
        requires_two_terminal_resistive(resistor) == 10 * kOhm,
        "resistive two-terminal consumer",
    )
    check(
        requires_two_terminals(resistor)
        == (resistor.ports.a, resistor.ports.b),
        "resistor structurally two-terminal",
    )
    check(
        requires_electrolytic(polarized) is polarized_spec,
        "polarized is electrolytic",
    )
    check(
        requires_electrolytic(bipolar) is bipolar_spec,
        "bipolar is electrolytic",
    )
    check(
        isinstance(polarized.ports, TwoTerminalPorts)
        and isinstance(bipolar.ports, TwoTerminalPorts),
        "electrolytic interfaces are structurally two-terminal",
    )

    # Direct Reified construction is validated against declared pairing.
    bjt_ports = BJTPorts(Port(), Port(), Port())
    expect_raises(
        TypeError,
        lambda: Reified("Q1", ceramic_spec, bjt_ports),
        "requires NonPolarizedPorts",
        "ceramic with BJT ports rejected",
    )
    expect_raises(
        TypeError,
        lambda: Reified("C1", polarized_spec, NonPolarizedPorts(Port(), Port())),
        "requires PolarizedPorts",
        "polarized with nonpolarized ports rejected",
    )
    expect_raises(
        TypeError,
        lambda: Reified("R1", ResistorSpec(10 * kOhm), PolarizedPorts(Port(), Port())),
        "requires NonPolarizedPorts",
        "resistor with polarized ports rejected",
    )
    expect_raises(
        TypeError,
        lambda: Reified(
            "C1", ElectrolyticCapacitorSpec(10 * uF), NonPolarizedPorts(Port(), Port())
        ),
        "has no declared occurrence interface",
        "electrolytic family base has no interface",
    )
    expect_raises(
        TypeError,
        lambda: Reified(
            "C1", CapacitorSpec(100 * nF), NonPolarizedPorts(Port(), Port())
        ),
        "has no declared occurrence interface",
        "capacitor base has no interface",
    )
    expect_raises(
        TypeError,
        lambda: Reified(
            "U1", IdealOpAmpSpec(), ComparatorPorts(Port(), Port(), Port(), Port(), Port())
        ),
        "requires OpAmpPorts",
        "opamp spec with comparator ports rejected",
    )
    expect_raises(
        TypeError,
        lambda: Reified(
            "U1",
            NE555Functional(),
            ComparatorPorts(Port(), Port(), Port(), Port(), Port()),
        ),
        "requires Timer555Ports",
        "functional timer with comparator ports rejected",
    )
    expect_raises(
        TypeError,
        lambda: Reified(
            "U3",
            CompositeComparatorSpec(),
            OpAmpPorts(Port(), Port(), Port(), Port(), Port()),
        ),
        "requires ComparatorPorts",
        "comparator spec with opamp ports rejected",
    )
    expect_raises(
        TypeError,
        lambda: Reified("Q1", NPNTransistorSpec(), NonPolarizedPorts(Port(), Port())),
        "requires BJTPorts",
        "NPN spec with nonpolarized ports rejected",
    )

    # A matching direct pair is constructible; scope/trusted-hook gating is
    # outside T04 (see report limitations).
    valid_pair = Reified(
        "R1", ResistorSpec(10 * kOhm), NonPolarizedPorts(Port(), Port())
    )
    check(isinstance(valid_pair, Reified), "valid direct pair constructible")

    # A duck-typed definition returning a valid non-capacitor occurrence is
    # rejected by the factory runtime guard.
    @dataclass(frozen=True, slots=True)
    class ForgedResistorDefinition:
        def instantiate(self, name: str) -> Reified[ResistorSpec, NonPolarizedPorts]:
            return Reified(
                name, ResistorSpec(10 * kOhm), NonPolarizedPorts(Port(), Port())
            )

    expect_raises(
        TypeError,
        lambda: accept_non_polarized(ForgedResistorDefinition()),
        "factory requires a non-polarized capacitor definition",
        "forged definition rejected by factory guard",
    )


def probe_active_substitutions() -> None:
    npn_spec = NPNTransistorSpec(part="BC547A")
    pnp_spec = PNPTransistorSpec(part="BC557")
    generic_spec = BJTSpec(part="2N2222")
    npn = npn_stage(npn_spec)
    pnp = pnp_stage(pnp_spec)
    generic = generic_spec.instantiate("Q2")

    check(npn.name == "Q1", "NPN stage name")
    check(type(npn.definition) is NPNTransistorSpec, "NPN concrete definition")
    check(npn.definition.part == "BC547A", "NPN part preserved")
    check(type(pnp.definition) is PNPTransistorSpec, "PNP concrete definition")
    check(type(generic.definition) is BJTSpec, "generic BJT concrete definition")
    check(type(npn.ports) is BJTPorts, "NPN BJT ports")
    check(type(pnp.ports) is BJTPorts, "PNP BJT ports")
    check(type(generic.ports) is BJTPorts, "generic BJT ports")
    check(npn.ports.base is not pnp.ports.base, "distinct BJT endpoints")
    check(not hasattr(npn.ports, "terminals"), "BJT is not structurally two-terminal")
    check(requires_bjt(npn) is npn_spec, "requires_bjt returns NPN spec")
    check(requires_bjt(pnp) is pnp_spec, "requires_bjt returns PNP spec")
    check(requires_bjt(generic) is generic_spec, "requires_bjt returns BJT spec")
    check(requires_npn(npn) is npn_spec, "requires_npn returns NPN spec")
    check(requires_pnp(pnp) is pnp_spec, "requires_pnp returns PNP spec")
    check(isinstance(npn, Reified), "NPN occurrence is Reified")
    check(isinstance(generic, Reified), "generic BJT occurrence is Reified")
    check(isinstance(pnp, Reified), "PNP occurrence is Reified")

    ideal_opamp = IdealOpAmpSpec().instantiate("U1")
    physical_opamp = OpAmpSpec("OPA197").instantiate("U2")
    composite_opamp = CompositeOpAmpSpec().instantiate("U3")
    check(type(ideal_opamp.definition) is IdealOpAmpSpec, "ideal opamp definition")
    check(type(physical_opamp.definition) is OpAmpSpec, "physical opamp definition")
    check(
        physical_opamp.definition.part == "OPA197",
        "physical opamp part identity",
    )
    check(
        type(composite_opamp.definition) is CompositeOpAmpSpec,
        "composite opamp definition",
    )
    check(
        not isinstance(composite_opamp.definition, IdealOpAmpSpec),
        "composite opamp is not ideal opamp",
    )
    for occurrence in (ideal_opamp, physical_opamp, composite_opamp):
        check(type(occurrence.ports) is OpAmpPorts, "opamp ports nominal type")
        check(
            {item.name for item in fields(OpAmpPorts)}
            == {"non_inverting", "inverting", "out", "vplus", "vminus"},
            "opamp port field set",
        )

    ideal_comparator = IdealComparatorSpec().instantiate("U1")
    physical_comparator = ComparatorSpec("LM393").instantiate("U2")
    composite_comparator = CompositeComparatorSpec().instantiate("U3")
    check(
        type(ideal_comparator.definition) is IdealComparatorSpec,
        "ideal comparator definition",
    )
    check(
        type(physical_comparator.definition) is ComparatorSpec,
        "physical comparator definition",
    )
    check(
        physical_comparator.definition.part == "LM393",
        "physical comparator part identity",
    )
    check(
        type(composite_comparator.definition) is CompositeComparatorSpec,
        "composite comparator definition",
    )
    for occurrence in (ideal_comparator, physical_comparator, composite_comparator):
        check(type(occurrence.ports) is ComparatorPorts, "comparator ports type")
        check(
            {item.name for item in fields(ComparatorPorts)}
            == {"non_inverting", "inverting", "out", "vcc", "gnd"},
            "comparator port field set",
        )

    ic = NE555Spec().instantiate("U1")
    functional = NE555Functional().instantiate("U2")
    check(type(ic.definition) is NE555Spec, "NE555 definition")
    check(type(functional.definition) is NE555Functional, "functional timer definition")
    check(ic.definition.part == "NE555", "NE555 default part identity")
    check(NE555Spec("NE555P").part == "NE555P", "NE555 explicit part identity")
    check(type(ic.ports) is Timer555Ports, "NE555 ports type")
    check(type(functional.ports) is Timer555Ports, "functional timer ports type")
    timer_field_names = tuple(item.name for item in fields(Timer555Ports))
    check(
        timer_field_names
        == (
            "vcc",
            "gnd",
            "trigger",
            "threshold",
            "reset",
            "control",
            "discharge",
            "out",
        ),
        "timer port field order",
    )
    for occurrence in (ic, functional):
        check(
            all(
                isinstance(getattr(occurrence.ports, name), Port)
                for name in timer_field_names
            ),
            "all timer ports are Port",
        )
        check(type(occurrence.ports) is Timer555Ports, "nominal timer ports")
    check(ic.ports.vcc is not functional.ports.vcc, "distinct timer endpoints")

    # Consumers and definition substitution smoke checks.
    check(requires_ideal_opamp(IdealOpAmpSpec()) is None, "ideal opamp consumer")
    check(requires_opamp(IdealOpAmpSpec()) is None, "ideal opamp as OpAmpDef")
    check(requires_opamp(OpAmpSpec("OPA197")) is None, "physical opamp as OpAmpDef")
    check(
        requires_opamp(CompositeOpAmpSpec()) is None,
        "composite opamp as OpAmpDef",
    )
    check(
        requires_ideal_comparator(IdealComparatorSpec()) is None,
        "ideal comparator consumer",
    )
    check(
        requires_comparator(IdealComparatorSpec()) is None,
        "ideal comparator as ComparatorDef",
    )
    check(
        requires_comparator(ComparatorSpec("LM393")) is None,
        "physical comparator as ComparatorDef",
    )
    check(
        requires_comparator(CompositeComparatorSpec()) is None,
        "composite comparator as ComparatorDef",
    )
    check(requires_timer555(NE555Spec()) is None, "NE555 as Timer555Def")
    check(
        requires_timer555(NE555Functional()) is None,
        "functional timer as Timer555Def",
    )

    for definition in (
        IdealOpAmpSpec(),
        OpAmpSpec("OPA197"),
        CompositeOpAmpSpec(),
    ):
        ports = opamp_ports(definition)
        check(type(ports) is OpAmpPorts, "opamp_ports returns OpAmpPorts")
        check(isinstance(ports.out, Port), "opamp_ports out is Port")
    for definition in (
        IdealComparatorSpec(),
        ComparatorSpec("LM393"),
        CompositeComparatorSpec(),
    ):
        ports = comparator_ports(definition)
        check(type(ports) is ComparatorPorts, "comparator_ports returns ComparatorPorts")
        check(isinstance(ports.out, Port), "comparator_ports out is Port")
    for definition in (NE555Spec(), NE555Functional()):
        ports = timer555_ports(definition)
        check(type(ports) is Timer555Ports, "timer555_ports returns Timer555Ports")
        check(isinstance(ports.out, Port), "timer555_ports out is Port")

    ra = ResistorSpec(1 * kOhm)
    rb = ResistorSpec(68 * kOhm)
    timing = PolarizedElectrolyticCapacitorSpec(10 * uF)
    control = CeramicCapacitorSpec(10 * nF)
    film = FilmCapacitorSpec(1 * uF)
    bipolar = BipolarElectrolyticCapacitorSpec(1 * uF)

    ic_parts = timer555_astable_parts(NE555Spec(), ra, rb, timing, control)
    functional_parts = timer555_astable_parts(
        NE555Functional(), ra, rb, timing, control
    )
    film_parts = timer555_astable_parts(NE555Spec(), ra, rb, timing, film)
    bipolar_parts = timer555_astable_parts(
        NE555Functional(), ra, rb, timing, bipolar
    )

    for parts, expected_definition in (
        (ic_parts, NE555Spec),
        (functional_parts, NE555Functional),
    ):
        check(isinstance(parts.timer, Reified), "astable timer is Reified")
        check(
            type(parts.timer.definition) is expected_definition,
            "astable timer concrete definition",
        )
        check(
            type(parts.timer.ports) is Timer555Ports,
            "astable timer nominal interface",
        )
        check(parts.ra.definition is ra, "astable RA spec preserved")
        check(parts.rb.definition is rb, "astable RB spec preserved")
        check(parts.timing_cap.definition is timing, "astable timing spec preserved")
        check(isinstance(parts.timing_cap, Reified), "timing cap is Reified")
        check(
            type(parts.timing_cap.definition) is PolarizedElectrolyticCapacitorSpec,
            "timing cap polarized concrete definition",
        )
        check(
            type(parts.control_cap.definition) is CeramicCapacitorSpec,
            "control cap ceramic concrete definition",
        )
        check(
            parts.control_cap.definition is control,
            "astable control spec preserved",
        )
    check(
        type(ic_parts.timer.definition) is not type(functional_parts.timer.definition),
        "IC and functional timers are distinct definitions",
    )
    check(
        film_parts.control_cap.definition is film,
        "film control cap preserved",
    )
    check(
        bipolar_parts.control_cap.definition is bipolar,
        "bipolar control cap preserved",
    )
    check(
        isinstance(film_parts.control_cap.definition, FilmCapacitorSpec),
        "film control cap concrete runtime definition",
    )
    check(
        isinstance(
            bipolar_parts.control_cap.definition,
            BipolarElectrolyticCapacitorSpec,
        ),
        "bipolar control cap concrete runtime definition",
    )

    check(
        instantiate_definition("C9", CeramicCapacitorSpec(1 * nF)).definition
        == CeramicCapacitorSpec(1 * nF),
        "generic definition helper preserves concrete outcome",
    )
    check(
        type(instantiate_definition("U9", NE555Spec()).definition) is NE555Spec,
        "generic definition helper timer outcome",
    )


def probe_alias_runtime() -> None:
    aliases = (
        Resistor,
        Capacitor,
        CeramicCapacitor,
        PolarizedCapacitor,
        NonPolarizedCapacitor,
        NPNTransistor,
        NE555,
        NonPolarizedCapacitorDef,
        PolarizedCapacitorDef,
    )
    for alias in aliases:
        check(isinstance(alias, TypeAliasType), f"{alias} is TypeAliasType")
        expect_raises(
            TypeError,
            lambda alias=alias: alias(),
            "not callable",
            f"{alias} is not a runtime constructor",
        )

    ceramic = CeramicCapacitorSpec(100 * nF).instantiate("C1")
    polarized = PolarizedElectrolyticCapacitorSpec(10 * uF).instantiate("C2")
    resistor = ResistorSpec(10 * kOhm).instantiate("R1")
    expect_raises(
        TypeError,
        lambda: isinstance(ceramic, CeramicCapacitor),
        "arg 2 must be a type",
        "concrete alias in isinstance",
    )
    expect_raises(
        TypeError,
        lambda: isinstance(resistor, Resistor),
        "arg 2 must be a type",
        "broad alias in isinstance",
    )
    check(isinstance(ceramic, Reified), "occurrence is Reified")
    check(
        isinstance(ceramic.definition, CeramicCapacitorSpec),
        "runtime spec discrimination ceramic",
    )
    check(
        not isinstance(ceramic.definition, FilmCapacitorSpec),
        "runtime spec discrimination film",
    )
    check(
        isinstance(polarized.ports, PolarizedPorts),
        "runtime interface discrimination polarized",
    )
    check(
        not isinstance(polarized.ports, NonPolarizedPorts),
        "runtime interface discrimination nonpolarized",
    )
    check(polarized.ports.positive is polarized.ports.terminals[0], "orientation order")
    check(
        isinstance(resistor, Reified)
        and isinstance(resistor.definition, ResistorSpec),
        "runtime discrimination via definition and Reified",
    )


def probe_dataclass_inheritance() -> None:
    check(issubclass(CeramicCapacitorSpec, CapacitorSpec), "ceramic subclasses base")
    check(
        CeramicCapacitorSpec.__bases__ == (CapacitorSpec,),
        "ceramic direct base",
    )
    check(
        tuple(item.name for item in fields(CapacitorSpec))
        == ("capacitance", "rated_voltage", "tolerance"),
        "base field order",
    )
    ceramic_fields = tuple(item.name for item in fields(CeramicCapacitorSpec))
    check(
        ceramic_fields
        == ("capacitance", "rated_voltage", "tolerance", "dielectric"),
        "subclass field order",
    )
    check(
        CeramicCapacitorSpec.__post_init__ is CapacitorSpec.__post_init__,
        "subclass inherits validation",
    )
    positional = CeramicCapacitorSpec(100 * nF, 50 * V, 0.1, "X7R")
    check(positional.capacitance == 100 * nF, "positional capacitance")
    check(positional.rated_voltage == 50 * V, "positional rated_voltage")
    check(positional.tolerance == 0.1, "positional tolerance")
    check(positional.dielectric == "X7R", "positional dielectric")
    keyword = CeramicCapacitorSpec(100 * nF, dielectric="X7R")
    check(keyword.rated_voltage is None, "optional base default")
    check(keyword.tolerance is None, "optional base tolerance default")
    check(keyword.dielectric == "X7R", "optional subclass field")

    # A required field added after base defaults fails at class definition.
    required_failure = False
    try:
        @dataclass(frozen=True, slots=True)
        class RequiredMaterialCapacitorSpec(CapacitorSpec):
            material: str
    except TypeError as error:
        required_failure = True
        check(
            "non-default argument 'material' follows default argument 'tolerance'"
            in str(error),
            "required subclass field ordering error",
        )
    check(required_failure, "required subclass field without kw_only fails")

    # Minimal adjustment: declare only the required subclass field keyword-only.
    @dataclass(frozen=True, slots=True)
    class RequiredMaterialCapacitorSpec(CapacitorSpec):
        material: str = field(kw_only=True)

    required = RequiredMaterialCapacitorSpec(100 * nF, material="X7R")
    check(required.material == "X7R", "kw_only required subclass field")
    check(required.capacitance == 100 * nF, "kw_only child base field")
    expect_raises(
        TypeError,
        lambda: RequiredMaterialCapacitorSpec(100 * nF, None, 0.1, "X7R"),
        "positional",
        "kw_only field rejects positional construction",
    )

    # Blanket kw_only on the base also works for required fields, but breaks
    # the spec's positional CeramicCapacitorSpec(100*nF) constructor form.
    @dataclass(frozen=True, slots=True, kw_only=True)
    class KwOnlyCapacitorSpec:
        capacitance: Capacitance
        rated_voltage: Voltage | None = None
        tolerance: float | None = None

    @dataclass(frozen=True, slots=True, kw_only=True)
    class KwOnlyCeramicCapacitorSpec(KwOnlyCapacitorSpec):
        dielectric: str | None = None

    kw_only = KwOnlyCeramicCapacitorSpec(capacitance=100 * nF, dielectric="X7R")
    check(kw_only.dielectric == "X7R", "kw_only base keyword construction")
    expect_raises(
        TypeError,
        lambda: KwOnlyCeramicCapacitorSpec(100 * nF),
        "positional",
        "blanket kw_only rejects positional capacitance",
    )

    # Inherited validation runs for each concrete subclass.
    expect_raises(
        TypeError,
        lambda: CeramicCapacitorSpec(5 * V),
        "capacitance must be Capacitance",
        "ceramic inherited type validation",
    )
    expect_raises(
        ValueError,
        lambda: CeramicCapacitorSpec(Capacitance(0)),
        "capacitance must be positive and finite",
        "ceramic inherited magnitude validation",
    )
    expect_raises(
        ValueError,
        lambda: FilmCapacitorSpec(Capacitance(-1e-9)),
        "capacitance must be positive and finite",
        "film inherited magnitude validation",
    )
    expect_raises(
        ValueError,
        lambda: PolarizedElectrolyticCapacitorSpec(Capacitance(0)),
        "capacitance must be positive and finite",
        "polarized inherited magnitude validation",
    )
    expect_raises(
        ValueError,
        lambda: BipolarElectrolyticCapacitorSpec(Capacitance(0)),
        "capacitance must be positive and finite",
        "bipolar inherited magnitude validation",
    )
    expect_raises(
        TypeError,
        lambda: CeramicCapacitorSpec(100 * nF, rated_voltage=5 * Ohm),
        "rated_voltage must be Voltage",
        "ceramic inherited rating validation",
    )


def main() -> None:
    probe_dimensional_core()
    probe_component_validation()
    probe_capacitor_matrix()
    probe_active_substitutions()
    probe_alias_runtime()
    probe_dataclass_inheritance()
    print(f"runtime: all {_checks} assertions passed across 6 probe groups")


if __name__ == "__main__":
    main()
