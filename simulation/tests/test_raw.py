from dataclasses import replace

import pytest
from spicelab_simulation import AcSweep, Transient, _axis
from spicelab_simulation.adapters.raw import read_plot

from dimensional import Hz, ms

_AC = """Title: example
Plotname: AC Analysis
Flags: complex
No. Variables: 2
No. Points: 2
Variables:
    0 frequency frequency
    1 v(n1) voltage
Values:
0 100,0
  0.5,-0.5
1 200,0
  0.2,-0.4
"""


def test_raw_complex_and_actual_axis():
    plot = read_plot(_AC)
    assert plot.vectors["v(n1)"] == (0.5 - 0.5j, 0.2 - 0.4j)
    assert _axis(plot, AcSweep(100 * Hz, 200 * Hz, 2)) == (100, 200)
    with pytest.raises(ValueError, match="frequency grid"):
        _axis(plot, AcSweep(100 * Hz, 300 * Hz, 3))
    with pytest.raises(ValueError, match="time axis"):
        _axis(
            replace(
                plot,
                name="Transient Analysis",
                is_complex=False,
                units={"time": "time"},
                vectors={"time": (0j, 0.0005 + 0j)},
            ),
            Transient(ms, ms, ms),
        )


@pytest.mark.parametrize(
    "contents",
    [
        _AC.removesuffix("  0.2,-0.4\n"),
        _AC.replace("0.5,-0.5", "nan,-0.5"),
        _AC.replace("v(n1) voltage", "frequency voltage"),
        _AC.replace("1 200,0", "3 200,0"),
        _AC.replace("complex", "real"),
        _AC + _AC,
    ],
)
def test_rejects_invalid_rawfile(contents):
    with pytest.raises(ValueError):
        read_plot(contents)
