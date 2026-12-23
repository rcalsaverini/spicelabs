from dimensional import kOhm

from t05_dsl import (
    Connectable,
    Definition,
    NE555Spec,
    ResistorSpec,
    Timer555Ports,
    voltage_divider,
)


def pick_ports[P](
    first: Definition[Connectable[P]],
    second: Definition[Connectable[P]],
) -> P:
    return first.instantiate("A").ports


def reject_timer_ports(value: Timer555Ports) -> None:
    pass


def rejected() -> None:
    mixed = pick_ports(
        NE555Spec(),
        voltage_divider(ResistorSpec(10 * kOhm), ResistorSpec(10 * kOhm)),
    )
    reject_timer_ports(mixed)  # expect-error
