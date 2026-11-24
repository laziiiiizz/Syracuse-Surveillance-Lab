import random

import pytest

from surveillance_lab.integrity.kinematics import distance_m, moved
from surveillance_lab.mlat.solver import (
    SPEED_OF_LIGHT,
    ecef,
    locate,
    residual_rms_m,
    within_horizon,
)

AIRCRAFT = (43.20, -76.00, 9_000.0)
RECEIVERS = [(43.05, -76.20, 150.0), (43.40, -76.10, 200.0), (43.10, -75.70, 120.0), (43.35, -75.80, 300.0), (42.95, -75.95, 180.0)]


def arrival_times(aircraft, receivers, noise_s=0.0, seed=1, emitted_s=0.0):
    rng = random.Random(seed)
    source = ecef(*aircraft)
    times = []
    for receiver in receivers:
        point = ecef(*receiver)
        meters = sum((a - b) ** 2 for a, b in zip(source, point)) ** 0.5
        times.append(emitted_s + meters / SPEED_OF_LIGHT + rng.gauss(0, noise_s))
    return times


def test_ecef_of_equator_prime_meridian_is_earth_radius_on_x():
    x, y, z = ecef(0.0, 0.0, 0.0)
    assert x == pytest.approx(6_378_137.0)
    assert y == pytest.approx(0.0, abs=1e-6)
    assert z == pytest.approx(0.0, abs=1e-6)


def test_exact_times_give_the_true_position():
    fix = locate(RECEIVERS, arrival_times(AIRCRAFT, RECEIVERS), altitude_m=AIRCRAFT[2], start=(43.1, -76.0))
    assert distance_m(fix[0], fix[1], AIRCRAFT[0], AIRCRAFT[1]) < 1.0


def test_three_receivers_with_known_altitude_are_enough():
    receivers = RECEIVERS[:3]
    fix = locate(receivers, arrival_times(AIRCRAFT, receivers), altitude_m=AIRCRAFT[2], start=(43.1, -76.0))
    assert distance_m(fix[0], fix[1], AIRCRAFT[0], AIRCRAFT[1]) < 1.0


def test_timing_noise_of_50_ns_gives_tens_of_metres_not_kilometres():
    fix = locate(RECEIVERS, arrival_times(AIRCRAFT, RECEIVERS, noise_s=50e-9), altitude_m=AIRCRAFT[2], start=(43.1, -76.0))
    assert distance_m(fix[0], fix[1], AIRCRAFT[0], AIRCRAFT[1]) < 200.0


def test_residual_is_small_for_consistent_times_and_large_for_a_bad_clock():
    times = arrival_times(AIRCRAFT, RECEIVERS)
    fix = locate(RECEIVERS, times, altitude_m=AIRCRAFT[2], start=(43.1, -76.0))
    assert residual_rms_m(fix, RECEIVERS, times, AIRCRAFT[2]) < 1.0
    bad = list(times)
    bad[3] += 20e-6
    bad_fix = locate(RECEIVERS, bad, altitude_m=AIRCRAFT[2], start=(43.1, -76.0))
    assert residual_rms_m(bad_fix, RECEIVERS, bad, AIRCRAFT[2]) > 300.0


def test_fix_beyond_the_radio_horizon_of_a_receiver_is_implausible():
    assert within_horizon((43.20, -76.00), RECEIVERS, altitude_m=9_000.0) is True
    assert within_horizon((60.0, -40.0), RECEIVERS, altitude_m=9_000.0) is False


def test_fewer_than_three_receivers_gives_no_fix():
    assert locate(RECEIVERS[:2], arrival_times(AIRCRAFT, RECEIVERS[:2]), altitude_m=9_000.0, start=(43.1, -76.0)) is None


def test_solver_never_returns_an_impossible_position():
    # Real case: LocaRDS 3-receiver start 120 km out diverged past 90 deg latitude and broke distance_m.
    truth = (42.60, -76.60, 9_000.0)
    receivers = RECEIVERS[:3]
    times = arrival_times(truth, receivers)
    for distance in (120_000, 500_000, 2_000_000):
        for bearing in range(0, 360, 30):
            fix = locate(receivers, times, truth[2], moved(43.2, -76.0, distance, bearing))
            assert fix is None or (-90 <= fix[0] <= 90 and -180 <= fix[1] <= 180)


# Fixed by the WGS-84 definition, not computed by this project: a = 6,378,137 m and
# b = a * sqrt(1 - e2) = 6,356,752.3142 m.
def test_ecef_of_the_north_pole_is_the_polar_radius_plus_height():
    x, y, z = ecef(90.0, 0.0, 1_000.0)
    assert z == pytest.approx(6_356_752.3142 + 1_000.0, abs=1e-3)
    assert x == pytest.approx(0.0, abs=1e-6)
    assert y == pytest.approx(0.0, abs=1e-6)


def test_ecef_on_the_equator_at_90_east_is_on_the_y_axis():
    x, y, z = ecef(0.0, 90.0, 1_000.0)
    assert y == pytest.approx(6_378_137.0 + 1_000.0, abs=1e-3)
    assert x == pytest.approx(0.0, abs=1e-6)
    assert z == pytest.approx(0.0, abs=1e-6)


def test_ecef_at_45_north_matches_the_closed_form():
    # At 45 deg, N = a / sqrt(1 - e2 / 2); at 45 E and height h, x = y = (N + h) cos45 cos45
    # and z = (N (1 - e2) + h) sin45.
    a, e2 = 6_378_137.0, 6.69437999014e-3
    n = a / (1 - e2 / 2) ** 0.5
    h = 1_000.0
    x, y, z = ecef(45.0, 45.0, h)
    assert x == pytest.approx((n + h) / 2, abs=1e-3)
    assert y == pytest.approx((n + h) / 2, abs=1e-3)
    assert z == pytest.approx((n * (1 - e2) + h) / 2**0.5, abs=1e-3)
