"""Load and validate the TOML component catalog."""

import tomllib
from copy import deepcopy
from pathlib import Path
from typing import Any

from spicelab.domain.parts import CatalogError, identifier, validate_part


class PartsCatalog:
    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        path = models_dir / "parts.toml"
        self._parts: dict[str, dict[str, Any]] = {}
        self._ids: dict[tuple[str, str, str], str] = {}
        if path.exists():
            try:
                with path.open("rb") as stream:
                    raw = tomllib.load(stream)
                self._load(raw.get("part", raw) if set(raw) == {"part"} else raw)
            except (tomllib.TOMLDecodeError, CatalogError) as exc:
                raise CatalogError(f"{path}: {exc}") from exc

    def _load(self, records: dict[str, Any]) -> None:
        if not isinstance(records, dict):
            raise CatalogError("expected a table of part records")
        for key, entry in records.items():
            if not identifier(key) or key.casefold() in self._parts:
                raise CatalogError(f"invalid or ambiguous catalog key {key!r}")
            validate_part(key, entry)
            physical = entry.get("physical", {})
            fields = ("manufacturer", "mpn", "variant")
            if all(field in physical for field in fields):
                identity = tuple(physical[field].casefold() for field in fields)
                if identity in self._ids:
                    raise CatalogError(
                        f"{key}: physical identity also declared by {self._ids[identity]}"
                    )
                self._ids[identity] = key
            self._parts[key.casefold()] = entry

    def lookup(self, key: str) -> dict[str, Any] | None:
        """Return a detached validated record selected by case-insensitive key."""
        if not key:
            return None
        return deepcopy(self._parts.get(key.casefold()))
