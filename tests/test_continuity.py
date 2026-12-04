from surveillance_lab.integrity.continuity import unexplained_track_ends
from surveillance_lab.opensky import Box

BOX = Box(41.0, 45.0, -78.0, -74.0)
WINDOW = (0.0, 3600.0)


def straight(t0, lat0, lon, alt, seconds, lat_step=0.01, receivers=10):
    return [(t0 + i, lat0 + i * lat_step, lon, alt, receivers) for i in range(seconds)]


def test_track_crossing_the_box_edge_to_edge_is_fine():
    track = straight(100, 41.05, -76.0, 10_000, 390)
    assert unexplained_track_ends(track, BOX, WINDOW) == []


def test_high_track_that_starts_inside_the_box_mid_hour_appears_from_nowhere():
    track = straight(600, 43.0, -76.0, 6_000, 60)
    assert [kind for _, kind in unexplained_track_ends(track, BOX, WINDOW)] == ["appears", "vanishes"]


def test_low_track_start_and_end_are_departures_and_arrivals():
    track = straight(600, 43.0, -76.0, 500, 60)
    assert unexplained_track_ends(track, BOX, WINDOW) == []


def test_track_cut_by_the_hour_boundary_is_fine():
    track = straight(10, 43.0, -76.0, 10_000, 60) + straight(3550, 43.5, -76.0, 10_000, 50)
    ends = unexplained_track_ends(track, BOX, WINDOW)
    assert [(round(t), kind) for t, kind in ends] == [(69, "vanishes"), (3550, "appears")]


def test_long_silence_inside_the_box_splits_the_track():
    # Real case: a3e587 2026-11-19 20Z, 2 reports at 44.56 N, then 2,419 s of silence.
    track = straight(341, 43.0, -76.0, 6_000, 12, lat_step=0.001) + straight(2760, 41.05, -76.4, 6_400, 840, lat_step=0.001)
    ends = unexplained_track_ends(track, BOX, WINDOW)
    assert [(round(t), kind) for t, kind in ends] == [(341, "appears"), (352, "vanishes")]


def test_end_heard_by_few_receivers_is_a_coverage_gap():
    # Real case: 35 of 50 first ends in 7 wide hours were 3-4.5 km tracks heard by 0-1 receivers.
    track = straight(600, 43.0, -76.0, 4_000, 60, receivers=1)
    assert unexplained_track_ends(track, BOX, WINDOW) == []


def test_track_spanning_the_whole_hour_has_no_unexplained_end():
    # Judged on the last report (at the hour's end), not on any other report of the segment.
    start = 1795197600.0
    track = straight(start + 5, 43.0, -76.0, 10_000, 3_595, lat_step=0.0001)
    assert unexplained_track_ends(track, BOX, (start, start + 3600)) == []
