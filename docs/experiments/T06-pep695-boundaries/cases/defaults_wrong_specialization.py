from typing import Literal


class DACPorts[N: int = Literal[8]]:
    pass


def reject_non_integer_type() -> None:
    DACPorts[str]()  # expect-error


def reject_non_integer_literal() -> None:
    DACPorts[Literal["8"]]()  # expect-error
