import random

from spicelab.domain.tolerance import tol, trial_context


def test_tol_nominal_outside_trial():
    assert tol(1000.0, 0.05) == 1000.0


def test_tol_varies_in_trial():
    rng = random.Random(0)
    with trial_context(rng, transistor_bf=300):
        samples = {tol(1e3, 0.1) for _ in range(20)}
    assert len(samples) > 1
