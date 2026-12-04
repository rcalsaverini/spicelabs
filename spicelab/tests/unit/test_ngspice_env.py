from pathlib import Path

import pytest
from spicelab.adapters import ngspice_env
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


def test_linux_discovers_versioned_library_in_multiarch_directory(monkeypatch):
    library = Path("/usr/lib/aarch64-linux-gnu/libngspice.so.0")
    monkeypatch.setattr(ngspice_env.platform, "system", lambda: "Linux")
    monkeypatch.setattr(ngspice_env.sysconfig, "get_config_var", lambda name: "aarch64-linux-gnu")
    monkeypatch.setattr(Path, "is_file", lambda path: path == library)

    assert ngspice_env.default_libngspice_path() == library


@pytest.mark.parametrize(
    ("formula", "filename"),
    [("libngspice", "libngspice.0.dylib"), ("ngspice", "libngspice.dylib")],
)
def test_macos_discovers_homebrew_library(monkeypatch, tmp_path, formula, filename):
    library = tmp_path / formula / "lib" / filename
    library.parent.mkdir(parents=True)
    library.touch()
    monkeypatch.setattr(ngspice_env.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(ngspice_env, "brew_prefix", lambda name: tmp_path / name)

    assert ngspice_env.default_libngspice_path() == library


def test_library_override_takes_priority(monkeypatch, tmp_path):
    library = tmp_path / "libngspice.so"
    library.touch()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NGSPICE_LIBRARY_PATH", library.name)
    monkeypatch.setattr(ngspice_env, "default_libngspice_path", lambda: tmp_path / "fallback")

    assert ngspice_env.ensure_ngspice_library_path() == library


def test_invalid_library_override_reports_configured_path(monkeypatch, tmp_path):
    library = tmp_path / "missing.so"
    monkeypatch.setenv("NGSPICE_LIBRARY_PATH", str(library))
    monkeypatch.setattr(ngspice_env, "default_libngspice_path", lambda: tmp_path / "fallback")

    with pytest.raises(RuntimeError, match="NGSPICE_LIBRARY_PATH.*missing.so"):
        ngspice_env.ensure_ngspice_library_path()
