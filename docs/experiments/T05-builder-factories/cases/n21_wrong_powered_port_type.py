from dataclasses import dataclass

from t05_dsl import Port, requires_powered


@dataclass(frozen=True)
class WrongPoweredPorts:
    vin: Port
    out: Port
    gnd: str


class WrongSource:
    @property
    def ports(self) -> WrongPoweredPorts:
        raise NotImplementedError


def rejected(value: WrongSource) -> None:
    requires_powered(value)  # expect-error
