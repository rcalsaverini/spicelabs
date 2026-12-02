"""Monte Carlo tolerance sampling."""

from __future__ import annotations

import random
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Iterator

_trial_active: ContextVar[bool] = ContextVar("spicelab_trial_active", default=False)
_trial_rng: ContextVar[random.Random | None] = ContextVar("spicelab_trial_rng", default=None)
_transistor_bf: ContextVar[float | None] = ContextVar("spicelab_transistor_bf", default=None)


@dataclass
class ToleranceContext:
    """Mutable per-trial overrides consumed by adapters."""

    transistor_bf: float | None = None


@contextmanager
def trial_context(rng: random.Random, *, transistor_bf: float | None = None) -> Iterator[None]:
    """Mark the current thread as inside a Monte Carlo trial."""
    token_active = _trial_active.set(True)
    token_rng = _trial_rng.set(rng)
    token_bf = _transistor_bf.set(transistor_bf)
    try:
        yield
    finally:
        _trial_active.reset(token_active)
        _trial_rng.reset(token_rng)
        _transistor_bf.reset(token_bf)


def in_trial() -> bool:
    return _trial_active.get()


def trial_rng() -> random.Random | None:
    return _trial_rng.get()


def trial_transistor_bf() -> float | None:
    return _transistor_bf.get()


def tol(nominal: float, relative: float) -> float:
    """Return *nominal* outside trials, or a uniform draw in ``nominal ± relative``."""
    if not in_trial():
        return nominal
    rng = trial_rng()
    if rng is None:
        return nominal
    span = abs(nominal) * relative
    if span == 0:
        return nominal
    return nominal + rng.uniform(-span, span)
