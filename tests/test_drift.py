import pytest

from surveillance_lab.integrity.drift import bearing_deg, drift_offset_m, drifted
from surveillance_lab.integrity.kinematics import distance_m, moved

SYRACUSE = (43.111, -76.106)


def test_bearing_of_a_point_due_east_is_90():
    east = moved(*SYRACUSE, 10_000, 90)
    assert bearing_deg(*SYRACUSE, *east) == pytest.approx(90, abs=0.1)


def test_no_turn_means_no_offset():
    assert drift_offset_m(speed_m_s=230, turn_deg=0, elapsed_s=60) == 0


def test_offset_grows_with_time_and_turn():
    # Two tracks at 230 m/s, 10 deg apart, after 60 s: chord 2 * 13,800 m * sin(5 deg) = 2,405.6 m.
    assert drift_offset_m(230, 10, 60) == pytest.approx(2_405.6, abs=1)
    assert drift_offset_m(230, 10, 120) == pytest.approx(2 * drift_offset_m(230, 10, 60))
    assert drift_offset_m(230, 20, 60) > drift_offset_m(230, 10, 60)


def test_drifted_point_sits_on_the_turned_track():
    # Start, fly 60 s north (true track) or 60 s at 10 deg (spoofed track).
    start = SYRACUSE
    true_now = moved(*start, 230 * 60, 0)
    spoofed_now = moved(*start, 230 * 60, 10)
    claimed = drifted(*true_now, heading_deg=0, speed_m_s=230, turn_deg=10, elapsed_s=60)
    assert distance_m(*claimed, *spoofed_now) < 5
    assert distance_m(*claimed, *true_now) == pytest.approx(drift_offset_m(230, 10, 60), rel=0.01)


def test_before_the_drift_starts_the_claim_is_the_true_position():
    assert drifted(*SYRACUSE, heading_deg=45, speed_m_s=230, turn_deg=15, elapsed_s=0) == SYRACUSE
