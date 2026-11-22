import random

import pytest

from surveillance_lab.mlat.calibration import sensor_offsets

TRUE_OFFSETS_M = {1: 0.0, 2: 36_150.0, 3: -500.0, 4: 120.0}


def pair_errors(noise_m=0.0, outliers=0, seed=3):
    rng = random.Random(seed)
    sensors = list(TRUE_OFFSETS_M)
    errors = []
    for _ in range(300):
        s1, s2 = rng.sample(sensors, 2)
        errors.append((s1, s2, TRUE_OFFSETS_M[s1] - TRUE_OFFSETS_M[s2] + rng.gauss(0, noise_m)))
    for _ in range(outliers):
        s1, s2 = rng.sample(sensors, 2)
        errors.append((s1, s2, rng.uniform(-1e6, 1e6)))
    return errors


def test_offsets_are_recovered_relative_to_the_anchor():
    offsets = sensor_offsets(pair_errors(), anchor=1)
    for sensor, expected in TRUE_OFFSETS_M.items():
        assert offsets[sensor] == pytest.approx(expected, abs=1e-6)


def test_noise_and_outliers_do_not_move_the_offsets_far():
    offsets = sensor_offsets(pair_errors(noise_m=50.0, outliers=40), anchor=1)
    for sensor, expected in TRUE_OFFSETS_M.items():
        assert offsets[sensor] == pytest.approx(expected, abs=30.0)


def test_sensor_never_paired_with_the_network_has_no_offset():
    errors = pair_errors() + [(8, 9, 10.0)]
    offsets = sensor_offsets(errors, anchor=1)
    assert 8 not in offsets and 9 not in offsets
