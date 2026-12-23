from dataclasses import dataclass


@dataclass
class AutoMutable[T]:
    value: T


class Base:
    pass


class Derived(Base):
    pass


def take_base(value: AutoMutable[Base]) -> None:
    pass


def reject_auto_mutable_covariance() -> None:
    mutable = AutoMutable(Derived())
    take_base(mutable)  # expect-error
