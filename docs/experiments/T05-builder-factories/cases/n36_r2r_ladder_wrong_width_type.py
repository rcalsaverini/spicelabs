from dimensional import kOhm

from t05_dsl import r2r_ladder


def rejected() -> None:
    r2r_ladder(8.0, 10 * kOhm)  # expect-error
