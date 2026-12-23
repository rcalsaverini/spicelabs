from t05_dsl import (
    ControlledSinkSpec,
    IdealComparatorSpec,
    IdealOpAmpSpec,
    OutputBufferSpec,
    TimerLatchSpec,
    ne555_functional_from,
)


def rejected() -> None:
    ne555_functional_from(IdealOpAmpSpec(), IdealComparatorSpec(), TimerLatchSpec(), OutputBufferSpec(), ControlledSinkSpec())  # expect-error
