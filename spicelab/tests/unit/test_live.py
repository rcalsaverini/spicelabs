from spicelab.domain.live import LiveOptions, LiveTrace, Pacer, is_live_signal


def test_is_live_signal_filters_branch_currents_and_time():
    assert is_live_signal("vout")
    assert not is_live_signal("time")
    assert not is_live_signal("v1#branch")


def test_live_trace_append_and_snapshot():
    trace = LiveTrace(stop_s=0.02, options=LiveOptions())
    trace.append(0.0, {"vout": 0.0, "v1#branch": 1.0})
    trace.append(1e-3, {"vout": 2.5})
    time_s, signals, finished, skip, error = trace.snapshot()
    assert time_s == [0.0, 1e-3]
    assert signals == {"vout": [0.0, 2.5]}
    assert not finished and not skip and error == ""


def test_live_trace_honors_signal_filter():
    trace = LiveTrace(stop_s=1.0, options=LiveOptions(signals=("vout",)))
    trace.append(0.0, {"vout": 1.0, "vin": 2.0})
    _, signals, _, _, _ = trace.snapshot()
    assert signals == {"vout": [1.0]}


def test_pacer_waits_until_schedule():
    clock = [0.0]

    def fake_clock() -> float:
        return clock[0]

    sleeps: list[float] = []

    def fake_sleep(delay: float) -> None:
        sleeps.append(delay)
        clock[0] += delay

    pacer = Pacer(stop_s=10.0, duration_s=1.0, clock=fake_clock, sleep=fake_sleep)
    pacer.pace(5.0, skip=False)
    assert sleeps == [0.5]


def test_pacer_skips_when_requested_or_zero_duration():
    sleeps: list[float] = []

    def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    pacer = Pacer(stop_s=1.0, duration_s=5.0, clock=lambda: 0.0, sleep=fake_sleep)
    pacer.pace(0.5, skip=True)
    pacer = Pacer(stop_s=1.0, duration_s=0.0, clock=lambda: 0.0, sleep=fake_sleep)
    pacer.pace(0.5, skip=False)
    assert sleeps == []


def test_trace_filters_nonvoltage_solver_vectors():
    trace = LiveTrace(stop_s=1, options=LiveOptions())
    trace.append(0.1, {"time": 0.1, "vn": 1.0, "vsrc#branch": 0.1, "i(v1)": 0.1, "@r1[p]": 0.01})
    times, signals, *_ = trace.snapshot()
    assert times == [0.1]
    assert signals == {"vn": [1.0]}
