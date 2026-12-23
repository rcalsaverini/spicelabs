from dimensional import kOhm, nF

from t05_dsl import (
    Block,
    CeramicCapacitorSpec,
    FilterPorts,
    NE555Spec,
    ResistorSpec,
    Timer555Def,
    rc_lowpass,
)


def choose(use_ic: bool) -> NE555Spec | Block[FilterPorts]:
    if use_ic:
        return NE555Spec()
    return rc_lowpass(ResistorSpec(10 * kOhm), CeramicCapacitorSpec(10 * nF))


def requires_timer(timer: Timer555Def) -> None:
    pass


def rejected(use_ic: bool) -> None:
    requires_timer(choose(use_ic))  # expect-error
