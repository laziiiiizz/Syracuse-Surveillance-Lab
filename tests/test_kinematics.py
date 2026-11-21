import pytest

from surveillance_lab.integrity.kinematics import MAX_GROUND_SPEED_MPS, distance_m, implausible_jumps


def test_distance_one_degree_of_latitude_is_about_111_km():
    assert distance_m(43.0, -76.0, 44.0, -76.0) == pytest.approx(111_195, rel=0.01)


def test_normal_airliner_track_has_no_jumps():
    # About 230 m/s heading north, one report per second.
    track = [(t, 43.0 + t * 0.00207, -76.1) for t in range(10)]
    assert implausible_jumps(track) == []


def test_position_jump_faster_than_any_aircraft_is_flagged():
    track = [(0, 43.0, -76.1), (1, 43.00207, -76.1), (2, 43.5, -76.1), (3, 43.50207, -76.1)]
    jumps = implausible_jumps(track)
    assert len(jumps) == 1
    assert jumps[0]["time"] == 2
    assert jumps[0]["speed_mps"] > MAX_GROUND_SPEED_MPS


def test_repeated_identical_reports_are_not_jumps():
    track = [(0, 43.0, -76.1), (1, 43.0, -76.1), (2, 43.0, -76.1)]
    assert implausible_jumps(track) == []


def test_reports_with_the_same_timestamp_are_skipped_not_divided_by_zero():
    track = [(5, 43.0, -76.1), (5, 43.1, -76.1)]
    assert implausible_jumps(track) == []


def test_reports_out_of_order_are_sorted_by_time_first():
    track = [(2, 43.00414, -76.1), (0, 43.0, -76.1), (1, 43.00207, -76.1)]
    assert implausible_jumps(track) == []
