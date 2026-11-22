import pytest

from surveillance_lab.integrity.kinematics import MAX_GROUND_SPEED_MPS, distance_m, implausible_jumps, moved, stale_position


def test_distance_one_degree_of_latitude_is_about_111_km():
    assert distance_m(43.0, -76.0, 44.0, -76.0) == pytest.approx(111_195, rel=0.01)


def test_normal_airliner_track_has_no_jumps():
    # About 230 m/s heading north, one report per second.
    track = [(t, 43.0 + t * 0.00207, -76.1) for t in range(10)]
    assert implausible_jumps(track) == []


def test_position_jump_faster_than_any_aircraft_is_flagged():
    track = [(0, 43.0, -76.1), (1, 43.00207, -76.1), (2, 43.5, -76.1), (3, 43.50207, -76.1)]
    jumps = implausible_jumps(track)
    assert [jump["time"] for jump in jumps] == [2, 3]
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


def straight_track(seconds: int) -> list[tuple[float, float, float]]:
    # About 230 m/s heading north, one report per second.
    return [(float(t), 43.0 + t * 0.00207, -76.1) for t in range(seconds)]


def test_single_bad_report_is_flagged_once_not_twice():
    track = straight_track(20)
    time, lat, lon = track[10]
    track[10] = (time, lat + 5_000 / 111_195, lon)
    jumps = implausible_jumps(track)
    assert [jump["time"] for jump in jumps] == [10.0]


def test_small_error_that_slipped_through_is_blamed_not_the_next_good_report():
    # Real case, planted test on KSYR tracks: 500 m errors were missed and the next good report
    # was flagged instead (21 wrong flags).
    # The error points back along the track, so the step into it looks short (270 m) and only the
    # step out of it (730 m) exceeds the 585 m allowance.
    track = straight_track(20)
    time, lat, lon = track[10]
    track[10] = (time, lat - 500 / 111_195, lon)
    assert [jump["time"] for jump in implausible_jumps(track)] == [10.0]


def test_track_that_really_moved_is_accepted_after_three_reports():
    track = straight_track(10)
    offset = 5_000 / 111_195
    moved = [(float(t), 43.0 + t * 0.00207 + offset, -76.1) for t in range(10, 20)]
    jumps = implausible_jumps(track + moved)
    assert [jump["time"] for jump in jumps] == [10.0, 11.0, 12.0]


def test_repeated_identical_reports_are_not_jumps():
    track = [(0, 43.0, -76.1), (1, 43.0, -76.1), (2, 43.0, -76.1)]
    assert implausible_jumps(track) == []


def test_reports_with_the_same_timestamp_are_skipped_not_divided_by_zero():
    track = [(5, 43.0, -76.1), (5, 43.1, -76.1)]
    assert implausible_jumps(track) == []


def test_reports_out_of_order_are_sorted_by_time_first():
    track = [(2, 43.00414, -76.1), (0, 43.0, -76.1), (1, 43.00207, -76.1)]
    assert implausible_jumps(track) == []


def test_moved_point_is_the_given_distance_away():
    for bearing in (0, 45, 90, 200, 315):
        lat, lon = moved(43.1, -76.1, 50_000, bearing)
        assert distance_m(43.1, -76.1, lat, lon) == pytest.approx(50_000, rel=1e-6)


def test_moved_north_increases_latitude_only():
    lat, lon = moved(43.0, -76.0, 111_195, 0)
    assert lat == pytest.approx(44.0, abs=0.001)
    assert lon == pytest.approx(-76.0, abs=1e-9)


def track_point(t, metres):
    lat, lon = moved(43.0, -76.0, metres, 90)
    return (t, lat, lon)


def test_old_position_under_a_new_time_is_stale():
    # Real case: 896475 wide box 2026-11-19 20Z, 607 m in 4.43 s, then 573 m in 0.76 s, at ~220 m/s.
    previous = track_point(0.0, 0.0)
    flagged = track_point(4.43, 607.0)
    following = track_point(5.19, 1_180.0)
    assert stale_position(previous, flagged, following) is True


def test_planted_far_position_is_not_called_stale():
    previous = track_point(0.0, 0.0)
    _, lat, lon = track_point(4.43, 980.0)
    flagged = (4.43, *moved(lat, lon, 5_000, 0))
    following = track_point(5.19, 1_150.0)
    assert stale_position(previous, flagged, following) is False


def test_normal_steps_are_not_stale():
    assert stale_position(track_point(0, 0), track_point(1, 220), track_point(2, 440)) is False
