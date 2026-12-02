from spicelab.adapters.ngspice_env import parse_ngspice_version

_BANNER = """******
** ngspice-47 : Circuit level simulation program
** Compiled with KLU Direct Linear Solver
** The U. C. Berkeley CAD Group
******
"""


def test_parse_version_skips_asterisk_frame():
    assert parse_ngspice_version(_BANNER) == "47"


def test_parse_version_falls_back_to_first_text_line():
    assert parse_ngspice_version("******\n** some other build\n******\n") == "some other build"


def test_parse_version_empty_banner():
    assert parse_ngspice_version("******\n") is None
