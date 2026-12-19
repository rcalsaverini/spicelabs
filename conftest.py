"""Pytest hooks for the spice-sandbox workspace."""

import os

os.environ.setdefault("MPLBACKEND", "Agg")


def pytest_configure(config) -> None:
    pass
