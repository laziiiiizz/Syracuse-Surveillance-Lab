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


def test_short_gap_with_normal_position_error_is_not_a_jump():
    # Real case a6eec9, KSYR 2026-11-14 15Z: 151 m in 0.349 s looked like 434 m/s.
    # Both positions may each be off by up to 92.6 m (NACp 8), so this is within tolerance.
    start = (0.0, 43.0, -76.1)
    after_short_gap = (0.349, 43.0 + 151.4 / 111_195, -76.1)
    assert implausible_jumps([start, after_short_gap]) == []


def test_large_jump_is_still_flagged_after_the_position_tolerance():
    start = (0.0, 43.0, -76.1)
    five_km_in_one_second = (1.0, 43.0 + 5_000 / 111_195, -76.1)
    assert len(implausible_jumps([start, five_km_in_one_second])) == 1


def test_repeated_identical_reports_are_not_jumps():
    track = [(0, 43.0, -76.1), (1, 43.0, -76.1), (2, 43.0, -76.1)]
    assert implausible_jumps(track) == []


def test_reports_with_the_same_timestamp_are_skipped_not_divided_by_zero():
    track = [(5, 43.0, -76.1), (5, 43.1, -76.1)]
    assert implausible_jumps(track) == []


def test_reports_out_of_order_are_sorted_by_time_first():
    track = [(2, 43.00414, -76.1), (0, 43.0, -76.1), (1, 43.00207, -76.1)]
    assert implausible_jumps(track) == []
