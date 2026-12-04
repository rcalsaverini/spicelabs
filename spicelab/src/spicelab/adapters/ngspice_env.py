"""Locate libngspice and configure InSpice."""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
from dataclasses import dataclass
from pathlib import Path

_SKIDL_TOOLS = (
    "kicad5",
    "kicad6",
    "kicad7",
    "kicad8",
    "kicad9",
    "kicad10",
    "spice",
    "skidl",
)

_KICAD_SYMBOL_ENV_KEYS = (
    "KICAD_SYMBOL_DIR",
    "KICAD6_SYMBOL_DIR",
    "KICAD7_SYMBOL_DIR",
    "KICAD8_SYMBOL_DIR",
    "KICAD9_SYMBOL_DIR",
    "KICAD10_SYMBOL_DIR",
)

_spice_sandbox_configured = False


@dataclass
class NgspiceStatus:
    python: str
    ngspice_cli: str | None
    libngspice: Path | None
    inspice: str | None
    ngspice_version: str | None
    op_check: str


def find_workspace_root() -> Path:
    """Workspace root (parent of spicelab/ and electronics/)."""
    here = Path(__file__).resolve().parents[3]
    if (here / "electronics").is_dir():
        return here
    cwd = Path.cwd()
    if (cwd / "electronics").is_dir():
        return cwd
    return here


def default_spice_lib_dir() -> Path | None:
    """Directory ngspice expects in ``SPICE_LIB_DIR`` (contains ``scripts/spinit``)."""
    prefix = brew_prefix("ngspice")
    if prefix is None:
        return None
    candidate = prefix / "share" / "ngspice"
    if (candidate / "scripts" / "spinit").is_file():
        return candidate
    return None


def _ensure_skidl_stub(workspace: Path) -> Path:
    stub_dir = workspace / ".spicelab" / "skidl-stub"
    stub_dir.mkdir(parents=True, exist_ok=True)
    fp_table = stub_dir / "fp-lib-table"
    if not fp_table.is_file():
        fp_table.write_text("(fp_lib_table\n)\n", encoding="utf-8")
    return stub_dir


def _ensure_skidl_project_config(workspace: Path, stub_dir: Path) -> None:
    """Project ``.skidlcfg`` so SKiDL skips KiCad fp-lib-table probes (SPICE-only workflow)."""
    stub = str(stub_dir.resolve())
    defaults = {
        "tool": "spice",
        "lib_search_paths": {tool: ["."] for tool in _SKIDL_TOOLS},
        "footprint_search_paths": {tool: [stub] for tool in _SKIDL_TOOLS},
    }
    cfg_path = workspace / ".skidlcfg"
    merged = defaults
    if cfg_path.is_file():
        try:
            with cfg_path.open(encoding="utf-8") as cfg_fp:
                existing = json.load(cfg_fp)
        except (OSError, json.JSONDecodeError):
            existing = {}
        merged = dict(existing)
        merged.setdefault("tool", defaults["tool"])
        for key in ("lib_search_paths", "footprint_search_paths"):
            paths = dict(merged.get(key, {}))
            for tool in _SKIDL_TOOLS:
                paths.setdefault(tool, defaults[key][tool])
            merged[key] = paths
    cfg_path.write_text(json.dumps(merged, indent=4) + "\n", encoding="utf-8")


def ensure_spice_sandbox_env(workspace: Path | None = None) -> None:
    """Configure env before any ``skidl`` / InSpice import (idempotent)."""
    global _spice_sandbox_configured
    if _spice_sandbox_configured:
        return

    workspace = workspace or find_workspace_root()
    mpl_dir = workspace / ".spicelab" / "matplotlib"
    mpl_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(mpl_dir.resolve()))
    stub_dir = _ensure_skidl_stub(workspace)
    stub = str(stub_dir.resolve())
    for key in _KICAD_SYMBOL_ENV_KEYS:
        os.environ.setdefault(key, stub)
    spice_lib = default_spice_lib_dir()
    if spice_lib is not None:
        os.environ.setdefault("SPICE_LIB_DIR", str(spice_lib))
    _ensure_skidl_project_config(workspace, stub_dir)
    try:
        ensure_ngspice_library_path()
        _refresh_ngspice_shared_platform()
    except RuntimeError:
        pass
    _spice_sandbox_configured = True


def _refresh_ngspice_shared_platform() -> None:
    """Re-read ``NGSPICE_LIBRARY_PATH`` into InSpice (``setup_platform`` runs at first import)."""
    try:
        from InSpice.Spice.NgSpice.Shared import NgSpiceShared
    except ImportError:
        return
    NgSpiceShared.setup_platform()


def reset_skidl() -> None:
    """Reset SKiDL's default circuit without leaving output files in the cwd.

    SKiDL writes ``<script>.net``, ``<script>_sklib.py``, ``<script>.log`` and
    ``<script>.erc`` next to wherever the process was started. ``reset()`` turns
    file output back on, so the flag has to be set again after every reset.
    """
    import builtins

    from skidl.pyspice import reset

    reset()
    builtins.default_circuit.no_files = True


def brew_prefix(pkg: str) -> Path | None:
    try:
        out = subprocess.check_output(
            ["brew", "--prefix", pkg], text=True, stderr=subprocess.DEVNULL
        ).strip()
        return Path(out) if out else None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def default_libngspice_path() -> Path | None:
    candidates: list[Path] = []
    system = platform.system()
    if system == "Darwin":
        for formula in ("libngspice", "ngspice"):
            prefix = brew_prefix(formula)
            if prefix:
                candidates.extend(
                    prefix / "lib" / name for name in ("libngspice.dylib", "libngspice.0.dylib")
                )
    elif system == "Linux":
        roots = [Path("/usr/local/lib"), Path("/usr/lib"), Path("/lib")]
        multiarch = sysconfig.get_config_var("MULTIARCH")
        directories = [root / multiarch for root in roots] if multiarch else []
        directories.extend([Path("/usr/lib64"), Path("/lib64"), *roots])
        candidates.extend(
            directory / name
            for directory in directories
            for name in ("libngspice.so.0", "libngspice.so")
        )
    return next((path for path in candidates if path.is_file()), None)


def ensure_ngspice_library_path(explicit: Path | None = None) -> Path:
    """Resolve and export the configured or discovered shared library."""
    env = os.environ.get("NGSPICE_LIBRARY_PATH")
    found = explicit
    if found is None and env:
        found = Path(env).expanduser()
    if found is not None:
        if not found.is_file():
            raise RuntimeError(f"NGSPICE_LIBRARY_PATH does not point to a file: {found}")
    else:
        found = default_libngspice_path()
    if not found:
        raise RuntimeError(
            "libngspice not found. Install ngspice and libngspice0 on Debian/Ubuntu "
            "or use Homebrew on macOS. For a custom installation, set NGSPICE_LIBRARY_PATH."
        )
    found = found.absolute()
    os.environ["NGSPICE_LIBRARY_PATH"] = str(found)
    return found


def ngspice_cli_version() -> str | None:
    exe = shutil.which("ngspice")
    if not exe:
        return None
    try:
        out = subprocess.check_output([exe, "--version"], text=True, stderr=subprocess.STDOUT)
    except subprocess.CalledProcessError:
        return None
    return parse_ngspice_version(out)


def parse_ngspice_version(banner: str) -> str | None:
    """Extract the version from the ``ngspice --version`` banner.

    The banner is framed by ``******`` lines, so the version sits on the
    ``** ngspice-47 : Circuit level simulation program`` line, not the first one.
    """
    match = re.search(r"ngspice-(\S+)", banner)
    if match:
        return match.group(1)
    for line in banner.splitlines():
        text = line.strip(" *\t")
        if text:
            return text
    return None


def doctor_check() -> NgspiceStatus:
    """Report environment and run a one-resistor operating point."""
    ensure_spice_sandbox_env()
    lib = None
    op_msg = "not run"
    try:
        lib = ensure_ngspice_library_path()
    except RuntimeError as exc:
        op_msg = str(exc)
    inspice_ver = None
    try:
        import InSpice

        inspice_ver = getattr(InSpice, "__version__", "unknown")
    except ImportError:
        inspice_ver = None
    if lib is not None:
        try:
            import builtins

            from skidl import SPICE
            from skidl.pyspice import R as SkR
            from skidl.pyspice import V, gnd

            reset_skidl()
            n1 = __import__("skidl.pyspice", fromlist=["Net"]).Net("N1")
            v = V()
            v.ref = "V1"
            v.value = 1
            v["p"] += n1
            v["n"] += gnd
            r = SkR(value="1")
            r.ref = "R1"
            r[1] += n1
            r[2] += gnd
            py_circ = builtins.default_circuit.generate_netlist(tool=SPICE)
            from InSpice import Simulator

            from spicelab.adapters.ngspice_live import shared_ngspice

            simulation = Simulator.factory(ngspice_shared=shared_ngspice()).simulation(py_circ)
            op = simulation.operating_point()
            v_n1 = float(op.nodes["n1"].data[0])
            op_msg = f"ok (V(N1)={v_n1:.4f} V)"
            reset_skidl()
        except Exception as exc:  # noqa: BLE001
            op_msg = f"failed: {exc}"
    return NgspiceStatus(
        python=sys.version.split()[0],
        ngspice_cli=shutil.which("ngspice"),
        libngspice=lib,
        inspice=inspice_ver,
        ngspice_version=ngspice_cli_version(),
        op_check=op_msg,
    )
