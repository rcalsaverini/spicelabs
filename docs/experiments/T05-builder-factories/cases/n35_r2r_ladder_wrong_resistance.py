from dimensional import nF

from t05_dsl import r2r_ladder


def rejected() -> None:
    r2r_ladder(4, 10 * nF)  # expect-error
