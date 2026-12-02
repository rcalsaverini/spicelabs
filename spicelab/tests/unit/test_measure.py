import pandas as pd
from spicelab.domain.measure import crossing
from spicelab.domain.results import SimulationResult


def test_crossing_interpolation():
    df = pd.DataFrame({"sweep": [0, 1, 2, 3], "out": [0.0, 1.0, 3.0, 5.0]})
    result = SimulationResult(df, "dc")
    assert crossing(result, "out", level=2.0) == 1.5
