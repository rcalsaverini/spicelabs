"""Execute one ngspice batch process and collect its artifacts."""

import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from ..compiler import CompiledNetlist
from ..model import RunEvidence, SimulationError, SimulatorUnavailable
from .raw import RawPlot, read_plot

_FATAL = re.compile(
    r"(?im)^\s*(?:error\b|fatal\b)|timestep too small|simulation interrupted|"
    r"simulation\s+aborted|doanalyses:.*(?:failed|aborted)|no convergence"
)


def run(
    deck: CompiledNetlist, executable: str | Path, timeout: float, artifacts_dir: Path | None
) -> tuple[RawPlot, RunEvidence]:
    if artifacts_dir is None:
        with TemporaryDirectory(prefix="spicelab-simulation-") as temporary:
            return _run(deck, executable, timeout, Path(temporary), None)
    directory = artifacts_dir.resolve()
    try:
        directory.mkdir()
    except OSError as error:
        evidence = RunEvidence(deck.text, None, "", "", None)
        raise SimulationError(
            f"Cannot create artifact directory {directory}: {error}", evidence
        ) from error
    return _run(deck, executable, timeout, directory, directory)


def _run(
    deck: CompiledNetlist,
    executable: str | Path,
    timeout: float,
    directory: Path,
    artifacts_dir: Path | None,
) -> tuple[RawPlot, RunEvidence]:
    resolved = shutil.which(os.fspath(executable))
    stdout = stderr = ""
    version = None
    status = None
    failure: subprocess.TimeoutExpired | OSError | None = None
    env = dict(os.environ, LC_ALL="C")
    try:
        (directory / "circuit.cir").write_text(deck.text, encoding="ascii")
        if resolved is not None:
            command = str(Path(resolved).resolve())
            try:
                version_run = subprocess.run(
                    [command, "--version"],
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=min(timeout, 5),
                    env=env,
                    cwd=directory,
                    stdin=subprocess.DEVNULL,
                )
                match = re.search(
                    r"ngspice[- ]+\d+(?:\.\d+)*", version_run.stdout + version_run.stderr, re.I
                )
                version = match[0] if match else None
                process = subprocess.run(
                    [command, "-b", "-n", "circuit.cir"],
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout,
                    env=env,
                    cwd=directory,
                    stdin=subprocess.DEVNULL,
                )
                stdout, stderr, status = process.stdout, process.stderr, process.returncode
            except subprocess.TimeoutExpired as error:
                failure = error
                stdout = (error.stdout or b"").decode("utf-8", "replace")
                stderr = (error.stderr or b"").decode("utf-8", "replace")
            except OSError as error:
                failure = error
        (directory / "stdout.log").write_text(stdout, encoding="utf-8")
        (directory / "stderr.log").write_text(stderr, encoding="utf-8")
    except OSError as error:
        evidence = RunEvidence(deck.text, version, stdout, stderr, artifacts_dir)
        raise SimulationError(f"Simulation artifact I/O failed: {error}", evidence) from error

    evidence = RunEvidence(deck.text, version, stdout, stderr, artifacts_dir)
    if resolved is None or isinstance(failure, OSError):
        raise SimulatorUnavailable(
            f"Cannot start ngspice executable {executable!s}", evidence
        ) from failure
    if isinstance(failure, subprocess.TimeoutExpired):
        raise SimulationError(f"ngspice timed out after {timeout:g} seconds", evidence) from failure
    diagnostic = _FATAL.search(f"{stdout}\n{stderr}")
    if status != 0 or diagnostic:
        detail = diagnostic[0].strip() if diagnostic else f"exit status {status}"
        raise SimulationError(f"ngspice failed: {detail}", evidence)
    try:
        return read_plot((directory / "result.raw").read_text(encoding="utf-8")), evidence
    except (OSError, ValueError) as error:
        raise SimulationError(f"Invalid ngspice result: {error}", evidence) from error
