from typing import Literal

from dimensional import kOhm

from t05_dsl import BlockBuilder, r2r_ladder, requires_8bits


def rejected(b: BlockBuilder) -> None:
    width4: Literal[4] = 4
    dac4 = b.instantiate("DAC4", r2r_ladder(width4, 10 * kOhm))
    requires_8bits(dac4)  # expect-error
