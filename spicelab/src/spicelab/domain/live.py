"""Live transient trace buffer and playback pacing."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class LiveOptions:
    """User settings for the live scope window."""

    duration_s: float = 5.0
    signals: tuple[str, ...] = ()


def is_live_signal(name: str) -> bool:
    """Keep node voltages for display. The time coordinate is stored separately."""
    lower = name.lower()
    return lower != "time" and "#" not in lower and not lower.startswith(("@", "i("))


@dataclass
class LiveTrace:
    """Thread-safe growing trace for a transient simulation."""

    stop_s: float
    options: LiveOptions
    lock: threading.Lock = field(default_factory=threading.Lock)
    time: list[float] = field(default_factory=list)
    signals: dict[str, list[float]] = field(default_factory=dict)
    finished: bool = False
    skip: bool = False
    error: str = ""

    def append(self, t: float, values: dict[str, float]) -> None:
        with self.lock:
            self.time.append(t)
            for key, value in values.items():
                norm = key.lower()
                if not is_live_signal(norm):
                    continue
                if self.options.signals and norm not in {s.lower() for s in self.options.signals}:
                    continue
                self.signals.setdefault(norm, []).append(float(value))

    def snapshot(self) -> tuple[list[float], dict[str, list[float]], bool, bool, str]:
        with self.lock:
            return (
                list(self.time),
                {k: list(v) for k, v in self.signals.items()},
                self.finished,
                self.skip,
                self.error,
            )

    def mark_finished(self) -> None:
        with self.lock:
            self.finished = True

    def request_skip(self) -> None:
        with self.lock:
            self.skip = True

    def set_error(self, message: str) -> None:
        with self.lock:
            self.error = message
            self.finished = True


Clock = Callable[[], float]
Sleeper = Callable[[float], None]


class Pacer:
    """Hold playback so simulated time maps to wall time over ``duration_s``."""

    def __init__(
        self,
        stop_s: float,
        duration_s: float,
        *,
        clock: Clock | None = None,
        sleep: Sleeper | None = None,
    ) -> None:
        self._stop_s = stop_s
        self._duration_s = max(0.0, duration_s)
        self._clock = clock or time.perf_counter
        self._sleep = sleep or time.sleep
        self._t0 = self._clock()

    def pace(self, sim_time: float, *, skip: bool) -> None:
        if skip or self._duration_s <= 0.0 or self._stop_s <= 0.0:
            return
        target = (sim_time / self._stop_s) * self._duration_s
        elapsed = self._clock() - self._t0
        delay = target - elapsed
        if delay > 0:
            self._sleep(delay)
