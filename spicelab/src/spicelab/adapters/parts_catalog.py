"""Read ``electronics/models/parts.toml``."""

from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from typing import Any


class PartsCatalog:
    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        path = models_dir / "parts.toml"
        self._parts: dict[str, dict[str, Any]] = {}
        if path.is_file():
            with path.open("rb") as fh:
                raw = tomllib.load(fh)
            self._parts = raw.get("part", raw)

    def lookup(self, key: str) -> dict[str, Any] | None:
        if not key:
            return None
        return self._parts.get(key) or self._parts.get(key.upper())
