"""Write run artifacts under ``electronics/out/<name>/``."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


class FsReporter:
    def __init__(self, electronics_dir: Path) -> None:
        self.root = electronics_dir / "out"

    def ensure_run_dir(self, name: str) -> Path:
        path = self.root / name
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_csv(self, name: str, frame: pd.DataFrame, filename: str) -> Path:
        dest = self.ensure_run_dir(name) / filename
        frame.to_csv(dest, index=False)
        return dest

    def save_text(self, name: str, text: str, filename: str) -> Path:
        dest = self.ensure_run_dir(name) / filename
        dest.write_text(text, encoding="utf-8")
        return dest

    def save_figure(self, name: str, fig, filename: str) -> Path:
        dest = self.ensure_run_dir(name) / filename
        fig.savefig(dest, bbox_inches="tight")
        return dest
