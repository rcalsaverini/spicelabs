from unittest.mock import patch

import matplotlib.pyplot as plt

from spicelab.adapters.scope_view import MatplotlibScope
from spicelab.domain.live import LiveOptions, LiveTrace


def test_scope_updates_lines_and_info():
    trace = LiveTrace(stop_s=0.02, options=LiveOptions(duration_s=5.0, signals=("vout",)))
    trace.append(0.0, {"vout": 0.0})
    trace.append(1e-3, {"vout": 2.0})
    trace.mark_finished()
    calls = 0

    def fake_pause(_interval: float) -> None:
        nonlocal calls
        calls += 1

    def figure_still_open(_number: int) -> bool:
        return calls < 3

    scope = MatplotlibScope(LiveOptions(duration_s=5.0))
    with (
        patch("matplotlib.pyplot.pause", side_effect=fake_pause),
        patch("matplotlib.pyplot.fignum_exists", side_effect=figure_still_open),
    ):
        scope.watch(trace)

    plt.close("all")
    assert calls >= 2
