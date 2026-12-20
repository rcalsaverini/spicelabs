"""Run the static quantity contracts with the locked development checkers."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[5]
SOURCES = [
    "spicelab/src/spicelab/domain",
    "tools/generate_unit_overloads.py",
    "spicelab/tests/typing/quantity_types.py",
]


@pytest.mark.parametrize(
    "command",
    [
        ["mypy", "--strict"],
        ["pyright", "--pythonpath", sys.executable],
    ],
    ids=["mypy", "pyright"],
)
def test_static_quantity_contracts(command: list[str]) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", *command, *SOURCES],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
