"""NgSpice shared library with live transient streaming callbacks."""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import TYPE_CHECKING

from InSpice.Spice.NgSpice.Shared import NgSpiceShared, ffi, ffi_string_utf8

if TYPE_CHECKING:
    from spicelab.domain.live import LiveTrace, Pacer

_STREAM_LOCK = threading.Lock()
_STREAMING_NGSPICE: StreamingNgSpice | None = None


class StreamingNgSpice(NgSpiceShared):
    """Single process-wide ngspice instance with optional live ``send_data``."""

    def __init__(self, **kwargs) -> None:
        self._diagnostics: list[str] | None = None
        self._trace: LiveTrace | None = None
        self._pacer: Pacer | None = None
        self._idle = threading.Event()
        self._idle.set()
        super().__init__(**kwargs)

    def _load_library(self, verbose: bool) -> None:
        from spicelab.adapters.ngspice_env import (
            _refresh_ngspice_shared_platform,
            ensure_ngspice_library_path,
        )

        lib = ensure_ngspice_library_path()
        _refresh_ngspice_shared_platform()
        self._library_path = str(lib)
        super()._load_library(verbose)

    @contextmanager
    def capture_diagnostics(self):
        messages: list[str] = []
        self._diagnostics = messages
        try:
            yield messages
        finally:
            self._diagnostics = None

    def send_char(self, message, ngspice_id):
        stream, _, line = message.partition(" ")
        if self._diagnostics is not None and (
            stream == "stderr" or line.lstrip().lower().startswith("error")
        ):
            self._diagnostics.append(line)
        return 0

    def attach_trace(self, trace: LiveTrace, pacer: Pacer) -> None:
        self._trace = trace
        self._pacer = pacer

    def detach_trace(self) -> None:
        self._trace = None
        self._pacer = None

    @staticmethod
    def _background_thread_running(not_running: bool, ngspice_id: int, user_data) -> int:
        self = ffi.from_handle(user_data)
        if not_running:
            self._idle.set()
            trace = self._trace
            if trace is not None:
                trace.mark_finished()
        else:
            self._idle.clear()
        return 0

    @staticmethod
    def _send_data(data, number_of_vectors: int, ngspice_id: int, user_data) -> int:
        self = ffi.from_handle(user_data)
        trace = self._trace
        if trace is None:
            return 0

        values: dict[str, float] = {}
        for i in range(int(number_of_vectors)):
            vec = data.vecsa[i]
            name = ffi_string_utf8(vec.name).lower()
            values[name] = float(vec.creal)

        t = values.get("time", 0.0)
        _, _, _, skip, _ = trace.snapshot()
        pacer = self._pacer
        if pacer is not None:
            pacer.pace(t, skip=skip)
        trace.append(t, values)
        return 0

    def start_streaming(self, trace: LiveTrace, pacer: Pacer) -> None:
        self.attach_trace(trace, pacer)
        self._idle.clear()
        self.run(background=True)

    def wait_idle(self, timeout: float | None = 30.0) -> bool:
        if timeout is None:
            self._idle.wait()
            return True
        return self._idle.wait(timeout)

    def halt_if_running(self) -> None:
        if not self._idle.is_set():
            try:
                self.halt()
            except Exception:  # noqa: BLE001
                pass
            self._idle.wait(5.0)
        self.detach_trace()


def shared_ngspice() -> StreamingNgSpice:
    """Return the singleton streaming ngspice instance (``send_data=True``)."""
    from spicelab.adapters.ngspice_env import (
        _refresh_ngspice_shared_platform,
        ensure_ngspice_library_path,
        ensure_spice_sandbox_env,
    )

    global _STREAMING_NGSPICE
    ensure_spice_sandbox_env()
    ensure_ngspice_library_path()
    _refresh_ngspice_shared_platform()
    with _STREAM_LOCK:
        if _STREAMING_NGSPICE is None:
            _STREAMING_NGSPICE = StreamingNgSpice.new_instance(send_data=True)
        return _STREAMING_NGSPICE
