from typing import Literal


class InvalidDACPorts[N: int = Literal["8"]]:  # expect-error
    pass
