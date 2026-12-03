"""Pytest hooks for the spice-sandbox workspace."""

from __future__ import annotations

import os

os.environ.setdefault("MPLBACKEND", "Agg")


def pytest_configure(config) -> None:
    from spicelab.adapters.ngspice_env import ensure_spice_sandbox_env

    ensure_spice_sandbox_env()
