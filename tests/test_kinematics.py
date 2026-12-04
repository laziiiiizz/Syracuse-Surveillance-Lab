import pytest

from surveillance_lab.integrity.kinematics import (
    MAX_GROUND_SPEED_MPS,
    distance_m,
    implausible_jumps,
    moved,
    stale_position,
    sustained_jumps,
)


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
    # 0.49793 degrees of latitude in one second, at 111,195 m per degree on a 6,371 km sphere.
    assert jumps[0]["speed_mps"] == pytest.approx(0.49793 * 111_195, rel=1e-4)
    assert (jumps[0]["lat"], jumps[0]["lon"]) == (43.5, -76.1)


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


def test_near_limit_bad_report_is_blamed_not_the_good_report_before_it():
    # 450 m off: too far from the report 1 s before (allowance 585 m from where it should be),
    # close enough to the one 2 s before, and the next report fits it too. Only the distance from
    # the straight track tells which report is wrong.
    track = straight_track(20)
    time, lat, lon = track[10]
    track[10] = (time, lat + 450 / 111_195, lon)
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


def test_stale_position_a_little_off_the_line_is_still_on_the_track():
    # 74 m longer than the straight path: inside the 185 m two-report position error.
    previous = (0.0, 43.0, -76.0)
    lat, lon = moved(43.0, -76.0, 3_000, 0)
    flagged = (58.0, *moved(lat, lon, 600, 90))
    following = (60.0, *moved(43.0, -76.0, 15_000, 0))
    assert stale_position(previous, flagged, following) is True


def test_report_far_off_the_line_is_not_on_the_track():
    previous = (0.0, 43.0, -76.0)
    lat, lon = moved(43.0, -76.0, 3_000, 0)
    flagged = (58.0, *moved(lat, lon, 1_500, 90))
    following = (60.0, *moved(43.0, -76.0, 15_000, 0))
    assert stale_position(previous, flagged, following) is False


def test_near_limit_bad_report_on_an_east_bound_track_is_blamed_correctly():
    # Same case as above flying east, so the straight-track check has to follow longitude too.
    # 230 m/s east at 43 N is 0.002828 degrees of longitude per second; the bad report is 450 m
    # ahead along the track (0.005534 degrees), as in the north-bound case. 450 m to the side
    # would be only 505 m from the report before and pass as real.
    track = [(float(t), 43.0, -76.1 + t * 0.002828) for t in range(20)]
    time, lat, lon = track[10]
    track[10] = (time, lat, lon + 0.005534)
    assert [jump["time"] for jump in implausible_jumps(track)] == [10.0]


def test_jump_speed_uses_the_real_time_between_reports():
    # 5 km in half a second is 10,000 m/s; a two-second gap would be 2,500 m/s.
    start = (0.0, 43.0, -76.1)
    jump = (0.5, *moved(43.0, -76.1, 5_000, 0))
    assert implausible_jumps([start, jump])[0]["speed_mps"] == pytest.approx(10_000, rel=1e-3)


def test_steady_overspeed_at_two_reports_a_second_is_caught_over_ten_seconds():
    # 300 m every half second is 600 m/s: each step fits 400 m/s * 0.5 s + 185 m = 385 m,
    # but over 10 s the track covers 6,000 m, over 400 m/s * 10 s + 185 m = 4,185 m.
    track = [(t * 0.5, *moved(43.0, -76.0, 300.0 * t, 90)) for t in range(41)]
    assert implausible_jumps(track) == []
    flags = sustained_jumps(track)
    assert flags and flags[0]["time"] == 10.0
    assert flags[0]["speed_mps"] == pytest.approx(600.0, rel=1e-3)


def test_fast_airliner_is_not_a_sustained_jump():
    # 300 m/s, a fast airliner with a strong tailwind.
    track = [(t * 0.5, *moved(43.0, -76.0, 150.0 * t, 90)) for t in range(41)]
    assert sustained_jumps(track) == []


def test_one_bad_position_does_not_make_later_reports_a_sustained_jump():
    track = straight_track(30)
    time, lat, lon = track[8]
    track[8] = (time, lat + 0.05, lon)
    assert [jump["time"] for jump in implausible_jumps(track)] == [8.0]
    assert sustained_jumps(track) == []


def test_sustained_jump_is_found_on_a_clock_that_does_not_start_at_zero():
    track = [(1_000.0 + t * 0.5, *moved(43.0, -76.0, 300.0 * t, 90)) for t in range(41)]
    flags = sustained_jumps(track)
    assert flags and flags[0]["time"] == 1_010.0
    assert flags[0]["speed_mps"] == pytest.approx(600.0, rel=1e-3)


def test_sustained_jump_allows_two_position_errors_over_the_window():
    # 400 m/s * 10 s + 2 * 92.6 m = 4,185.2 m: a steady 415 m/s (4,150 m in 10 s) passes,
    # 422 m/s (4,220 m) does not. Reports every 0.5 s so that no single step fails the jump check.
    def steady(speed):
        return [(1_000.0 + t * 0.5, *moved(43.0, -76.0, t * 0.5 * speed, 90)) for t in range(21)]

    assert implausible_jumps(steady(422.0)) == []
    assert sustained_jumps(steady(415.0)) == []
    assert [f["time"] for f in sustained_jumps(steady(422.0))] == [1_010.0]


T0 = 1795200000.0


def test_stale_position_allows_position_error_on_the_skip():
    # Skipping the flagged report covers 4,100 m in 10 s: over top speed alone, inside it plus error.
    previous, flagged, following = track_point(T0, 0), track_point(T0 + 9, 100), track_point(T0 + 10, 4_100)
    assert stale_position(previous, flagged, following) is True


def test_report_whose_step_out_is_within_error_is_not_stale():
    # 500 m in 1 s is legal once two position errors are allowed, so nothing points to an old position.
    previous, flagged, following = track_point(T0, 0), track_point(T0 + 9, 1_000), track_point(T0 + 10, 1_500)
    assert stale_position(previous, flagged, following) is False


def test_stale_position_with_a_repeated_time_is_not_judged():
    previous, flagged, following = track_point(T0, 0), track_point(T0, 100), track_point(T0 + 1, 5_000)
    assert stale_position(previous, flagged, following) is False


def test_sustained_jump_late_in_a_long_track_is_judged_over_the_last_window():
    # 60 s at 200 m/s, then 15 s at 600 m/s, two reports a second: each step is legal on its own.
    slow = [track_point(T0 + i * 0.5, i * 100) for i in range(120)]
    fast = [track_point(T0 + 59.5 + j * 0.5, 11_900 + j * 300) for j in range(1, 31)]
    track = slow + fast
    assert implausible_jumps(track) == []
    flags = sustained_jumps(track)
    assert flags and all(flag["time"] > T0 + 59.5 for flag in flags)


def test_stale_position_at_two_reports_a_second():
    # Skip of 0.5 s: 380 m is legal with error; reaching the flagged spot at 250 m/s is slower than
    # the 760 m/s the skip implies, so the report is an old position, as at 1 Hz.
    previous, flagged, following = track_point(T0, 0), track_point(T0 + 0.4, 100), track_point(T0 + 0.5, 380)
    assert stale_position(previous, flagged, following) is True
