"""Runtime checks for the T02 typing prototype.

Scope is deliberately narrow: frozen interface values, nominal identity of
structurally identical interfaces, and the limits of runtime-checkable protocol
``isinstance`` checks. Runtime protocol inspection cannot prove member types,
variance, signal meaning, polarity or electrical safety; static assignability
remains the main experiment.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, fields, is_dataclass
import platform

from prototype import (
    AutoReifiedReadOnly,
    Connectable,
    DiodePorts,
    DividerPorts,
    Dog,
    Cat,
    MutableThirdPartyPorts,
    MutablePoweredSignalSource,
    NonPolarizedPorts,
    PolarizedPorts,
    Port,
    PoweredSignalSource,
    PropertyOnlyPorts,
    Reified,
    Resistor,
    ResistorSpec,
    SignalSourcePorts,
    SpecializedThirdPartyPorts,
    ThirdPartyPorts,
    ThirdPartySpec,
    TwoOfThreePorts,
    TwoTerminalPorts,
    VoltageRegulatorPorts,
    WrongPoweredPorts,
    WrongTerminalsPorts,
    same_type,
)

CHECKS = 0


def check(condition: bool, label: str) -> None:
    global CHECKS
    assert condition, f"FAIL: {label}"
    CHECKS += 1
    print(f"PASS {label}")


def check_frozen(value: object, attribute: str, label: str) -> None:
    try:
        setattr(value, attribute, object())
    except FrozenInstanceError:
        check(True, label)
    else:
        raise AssertionError(f"FAIL: {label}")


def check_immutable_property(value: object, attribute: str, label: str) -> None:
    try:
        setattr(value, attribute, object())
    except (AttributeError, FrozenInstanceError):
        check(True, label)
    else:
        raise AssertionError(f"FAIL: {label}")


def main() -> int:
    print(f"Python {platform.python_version()}")

    p_a = Port("a")
    p_b = Port("b")
    nonpolarized = NonPolarizedPorts(p_a, p_b)
    polarized = PolarizedPorts(Port("positive"), Port("negative"))
    diode = DiodePorts(Port("anode"), Port("cathode"))
    regulator = VoltageRegulatorPorts(Port("vin"), Port("out"), Port("gnd"))
    divider = DividerPorts(Port("vin"), Port("out"), Port("gnd"))
    signal = SignalSourcePorts(Port("vin"), Port("out"), Port("gnd"))
    third_party = ThirdPartyPorts(Port("vin"), Port("out"), Port("gnd"))
    specialized = SpecializedThirdPartyPorts(
        Port("vin"), Port("out"), Port("gnd")
    )

    # 1. Frozen interface values.
    for value, attribute, label in (
        (p_a, "name", "Port is frozen"),
        (nonpolarized, "a", "NonPolarizedPorts is frozen"),
        (polarized, "positive", "PolarizedPorts is frozen"),
        (diode, "anode", "DiodePorts is frozen"),
        (regulator, "vin", "VoltageRegulatorPorts is frozen"),
        (divider, "out", "DividerPorts is frozen"),
        (signal, "gnd", "SignalSourcePorts is frozen"),
        (third_party, "vin", "ThirdPartyPorts is frozen"),
        (specialized, "gnd", "SpecializedThirdPartyPorts is frozen"),
    ):
        check_frozen(value, attribute, label)

    # 2. Read-only terminals property composition, independent expected tuples.
    check(nonpolarized.terminals == (p_a, p_b), "NonPolarizedPorts.terminals")
    expected_polarized = (
        polarized.positive,
        polarized.negative,
    )
    check(
        polarized.terminals == expected_polarized,
        "PolarizedPorts.terminals",
    )
    check(
        diode.terminals == (diode.anode, diode.cathode),
        "DiodePorts.terminals",
    )
    try:
        setattr(nonpolarized, "terminals", (p_b, p_a))
    except (FrozenInstanceError, AttributeError):
        check(True, "terminals property cannot be replaced")
    else:
        raise AssertionError("FAIL: terminals property cannot be replaced")

    # 3. Nominal identity: structurally identical interfaces stay distinct.
    check(
        len(
            {
                VoltageRegulatorPorts,
                DividerPorts,
                SignalSourcePorts,
                ThirdPartyPorts,
            }
        )
        == 4,
        "four structurally identical interfaces are distinct classes",
    )
    expected_fields = ("vin", "out", "gnd")
    for cls in (
        VoltageRegulatorPorts,
        DividerPorts,
        SignalSourcePorts,
        ThirdPartyPorts,
        SpecializedThirdPartyPorts,
    ):
        check(
            tuple(field.name for field in fields(cls)) == expected_fields,
            f"{cls.__name__} has structurally identical fields",
        )
        check(is_dataclass(cls), f"{cls.__name__} is a dataclass")
    check(
        not isinstance(regulator, DividerPorts)
        and not isinstance(divider, VoltageRegulatorPorts)
        and not isinstance(regulator, SignalSourcePorts),
        "isinstance does not equate structurally identical nominal interfaces",
    )
    check(
        regulator != DividerPorts(Port("vin"), Port("out"), Port("gnd")),
        "dataclass equality is nominal across distinct interface classes",
    )
    check(
        not isinstance(nonpolarized, PolarizedPorts)
        and not isinstance(polarized, NonPolarizedPorts)
        and not isinstance(diode, PolarizedPorts),
        "two-terminal nominal interfaces are mutually distinct",
    )
    check(
        NonPolarizedPorts(Port("a"), Port("b"))
        != PolarizedPorts(Port("a"), Port("b")),
        "equal-shaped two-terminal values compare unequal across classes",
    )
    check(
        isinstance(specialized, ThirdPartyPorts),
        "explicit dataclass inheritance does establish subclass identity",
    )
    check(
        not isinstance(third_party, SpecializedThirdPartyPorts),
        "subclass relation is directional",
    )

    # 4. Occurrence aliases are not runtime classes; Reified is frozen.
    resistor = Reified(
        "R1", ResistorSpec(10_000.0), NonPolarizedPorts(p_a, p_b)
    )
    check(type(resistor) is Reified, "occurrence runtime class is Reified")
    check(
        not isinstance(Resistor, type),
        "PEP 695 Resistor alias is not a runtime class",
    )
    try:
        isinstance(resistor, Resistor)
    except TypeError:
        check(True, "isinstance(value, Resistor alias) raises TypeError")
    else:
        raise AssertionError("FAIL: isinstance(value, Resistor alias)")
    check_frozen(resistor, "ports", "Reified.ports is frozen")
    check_frozen(resistor, "definition", "Reified.definition is frozen")
    check_frozen(ResistorSpec(1.0), "resistance", "ResistorSpec is frozen")

    # 5. Runtime-checkable protocol isinstance checks are member-presence only.
    check(
        isinstance(nonpolarized, TwoTerminalPorts)
        and isinstance(polarized, TwoTerminalPorts)
        and isinstance(diode, TwoTerminalPorts),
        "TwoTerminalPorts isinstance accepts all three nominal two-terminal types",
    )
    check(
        not isinstance(regulator, TwoTerminalPorts),
        "TwoTerminalPorts isinstance rejects a three-terminal interface",
    )
    check(
        isinstance(WrongTerminalsPorts(), TwoTerminalPorts),
        "TwoTerminalPorts isinstance ignores the tuple length",
    )

    check(
        isinstance(third_party, PoweredSignalSource)
        and isinstance(signal, PoweredSignalSource)
        and isinstance(divider, PoweredSignalSource)
        and isinstance(regulator, PoweredSignalSource),
        "PoweredSignalSource isinstance accepts structurally matching interfaces",
    )
    check(
        not isinstance(nonpolarized, PoweredSignalSource)
        and not isinstance(TwoOfThreePorts(Port("vin"), Port("out")), PoweredSignalSource),
        "PoweredSignalSource isinstance rejects missing members",
    )
    wrong = WrongPoweredPorts(Port("vin"), Port("out"), "not-a-port")
    check(
        isinstance(wrong, PoweredSignalSource),
        "PoweredSignalSource isinstance ignores wrong member types (gnd: str)",
    )

    check(
        isinstance(PropertyOnlyPorts((p_a, p_b, p_a)), PoweredSignalSource),
        "read-only property implementation passes PoweredSignalSource isinstance",
    )
    check(
        isinstance(MutableThirdPartyPorts(p_a, p_b, p_a), PoweredSignalSource),
        "mutable attribute implementation also passes isinstance",
    )
    check(
        isinstance(signal, PoweredSignalSource),
        "frozen interface also passes PoweredSignalSource isinstance",
    )
    try:
        isinstance(PropertyOnlyPorts((p_a, p_b, p_a)), MutablePoweredSignalSource)
    except TypeError:
        check(True, "non-runtime-checkable mutable protocol rejects isinstance")
    else:
        raise AssertionError("FAIL: mutable protocol isinstance should raise")

    # 6. Runtime protocol checks say nothing about ReadOnly vs mutable storage.
    mutable_ports = MutableThirdPartyPorts(p_a, p_b, p_a)
    before = mutable_ports.vin
    mutable_ports.vin = Port("changed")
    check(
        mutable_ports.vin != before and mutable_ports.vin.name == "changed",
        "mutable interface permits attribute writes at runtime",
    )
    property_only = PropertyOnlyPorts((p_a, p_b, p_a))
    check_immutable_property(
        property_only, "vin", "property-only interface rejects vin writes"
    )
    auto_readonly = AutoReifiedReadOnly("X", ResistorSpec(1.0), nonpolarized)
    check_immutable_property(
        auto_readonly, "ports", "AutoReifiedReadOnly property rejects direct writes"
    )
    setattr(auto_readonly, "_ports", NonPolarizedPorts(p_b, p_a))
    check(
        auto_readonly.ports == NonPolarizedPorts(p_b, p_a),
        "AutoReifiedReadOnly private storage is mutable at runtime",
    )

    # 7. Connectable structure and erased definitions.
    check(isinstance(resistor, Connectable), "Reified satisfies Connectable runtime check")
    check(
        not isinstance(ResistorSpec(1.0), Connectable),
        "ResistorSpec is not Connectable",
    )
    check(
        not isinstance(property_only, Connectable),
        "PropertyOnlyPorts without ports is not Connectable",
    )
    third_party_occurrence = Reified(
        "X1", ThirdPartySpec(), ThirdPartyPorts(p_a, p_b, p_a)
    )
    check(
        isinstance(third_party_occurrence, Connectable),
        "third-party occurrence satisfies Connectable at runtime",
    )
    check(
        isinstance(third_party_occurrence.ports, PoweredSignalSource),
        "third-party occurrence.ports satisfies PoweredSignalSource at runtime",
    )
    check(
        not isinstance(third_party_occurrence, PoweredSignalSource),
        "occurrence wrapper itself does not expose vin/out/gnd directly",
    )

    # 8. same_type returns its first argument and performs no runtime validation.
    check(same_type(1, 2) == 1, "same_type(1, 2) returns first argument")
    check(same_type(1, 2) != 2, "same_type does not return second argument")
    check(same_type("one", 1) == "one", "same_type accepts unrelated runtime types")
    dog = Dog()
    cat = Cat()
    check(same_type(dog, cat) is dog, "same_type(Dog(), Cat()) returns first object")
    check(dog != cat, "same_type made no attempt to equate the two objects")

    print(f"{CHECKS} runtime checks passed on Python {platform.python_version()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
