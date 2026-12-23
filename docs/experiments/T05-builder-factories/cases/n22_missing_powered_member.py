from dataclasses import dataclass

from t05_dsl import Port, requires_powered


@dataclass(frozen=True)
class MissingPoweredPorts:
    vin: Port
    out: Port


class MissingSource:
    @property
    def ports(self) -> MissingPoweredPorts:
        raise NotImplementedError


def rejected(value: MissingSource) -> None:
    requires_powered(value)  # expect-error
