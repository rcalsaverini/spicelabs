"""Typer CLI entry point."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import typer

from spicelab.adapters.ngspice_env import doctor_check, ensure_spice_sandbox_env

ensure_spice_sandbox_env()

from spicelab.bootstrap import find_electronics_dir  # noqa: E402

app = typer.Typer(no_args_is_help=True, help="SPICE sandbox tooling.")


@app.command()
def doctor() -> None:
    """Report Python, ngspice, libngice, InSpice and a one-resistor OP."""
    status = doctor_check()
    typer.echo(f"Python: {status.python}")
    typer.echo(f"ngspice CLI: {status.ngspice_cli or 'not found'}")
    typer.echo(f"ngspice version: {status.ngspice_version or 'n/a'}")
    typer.echo(f"libngspice: {status.libngspice or 'not found'}")
    typer.echo(f"InSpice: {status.inspice or 'not installed'}")
    typer.echo(f"OP check: {status.op_check}")
    if not status.op_check.startswith("ok"):
        raise typer.Exit(code=1)


@app.command("list")
def list_assets() -> None:
    """List circuits and experiments under electronics/."""
    root = find_electronics_dir()
    typer.echo("Circuits:")
    for path in sorted((root / "circuits").glob("*.py")):
        if path.name != "__init__.py":
            typer.echo(f"  {path.stem}")
    typer.echo("Experiments:")
    for path in sorted((root / "experiments").glob("*.py")):
        typer.echo(f"  {path.stem}")


@app.command()
def run(
    experiment: str,
    live: bool = typer.Option(False, "--live", help="Open a live scope during transient runs."),
    live_seconds: float = typer.Option(
        5.0, "--live-seconds", help="Playback duration (0 = full speed)."
    ),
    signals: str | None = typer.Option(
        None, "--signals", help="Comma-separated node voltages (default: all nodes)."
    ),
) -> None:
    """Run an experiment script (name without .py)."""
    root = find_electronics_dir()
    path = root / "experiments" / f"{experiment}.py"
    if not path.is_file():
        typer.echo(f"Experiment not found: {path}", err=True)
        raise typer.Exit(1)
    code = path.read_text(encoding="utf-8")
    globals_dict = {"__name__": "__main__", "__file__": str(path)}
    try:
        if live:
            from spicelab.bootstrap import enable_live
            from spicelab.domain.live import LiveOptions

            sigs = (
                tuple(part.strip() for part in signals.split(",") if part.strip())
                if signals
                else ()
            )
            enable_live(LiveOptions(duration_s=live_seconds, signals=sigs))
        exec(compile(code, str(path), "exec"), globals_dict)
    finally:
        if live:
            from spicelab.bootstrap import disable_live

            disable_live()


@app.command()
def test(
    slow: bool = typer.Option(False, "--slow", help="Include slow tests."),
    update_baselines: bool = typer.Option(False, "--update-baselines"),
) -> None:
    """Run electronics circuit tests (and spicelab tests via check)."""
    root = Path(__file__).resolve().parents[3]
    args = ["pytest", "electronics/tests", "-q"]
    if not slow:
        args.extend(["-m", "not slow"])
    if update_baselines:
        import os

        os.environ["SPICELAB_UPDATE_BASELINES"] = "1"
    raise typer.Exit(subprocess.call(args, cwd=root))


@app.command()
def check() -> None:
    """Ruff + spicelab unit/integration tests."""
    root = Path(__file__).resolve().parents[3]
    steps = [
        [sys.executable, "-m", "ruff", "check", "."],
        [sys.executable, "-m", "ruff", "format", "--check", "."],
        [sys.executable, "-m", "pytest", "spicelab/tests", "-q"],
    ]
    for cmd in steps:
        if subprocess.call(cmd, cwd=root) != 0:
            raise typer.Exit(1)
