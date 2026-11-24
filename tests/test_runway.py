import pytest

from surveillance_lab.integrity.kinematics import moved
from surveillance_lab.surface.runway import (
    KAUS_18L,
    conflict,
    on_runway,
    on_short_final,
    runway_position,
)

THRESHOLD = KAUS_18L.threshold


def test_threshold_is_zero_along_and_zero_across():
    along, across = runway_position(KAUS_18L, *THRESHOLD)
    assert along == pytest.approx(0, abs=1)
    assert across == pytest.approx(0, abs=1)


def test_point_1000_m_down_the_centreline():
    along, across = runway_position(KAUS_18L, *moved(*THRESHOLD, 1_000, KAUS_18L.heading_deg))
    assert along == pytest.approx(1_000, abs=5)
    assert across == pytest.approx(0, abs=5)


def test_aircraft_rolling_on_the_runway_occupies_it():
    lat, lon = moved(*THRESHOLD, 311, KAUS_18L.heading_deg)  # 1,020 ft down the runway
    assert on_runway(KAUS_18L, lat, lon, height_m=0)


def test_aircraft_beside_the_runway_or_high_above_it_does_not():
    beside = moved(*THRESHOLD, 200, KAUS_18L.heading_deg + 90)
    assert not on_runway(KAUS_18L, *beside, height_m=0)
    above = moved(*THRESHOLD, 1_000, KAUS_18L.heading_deg)
    assert not on_runway(KAUS_18L, *above, height_m=300)


def test_short_final_is_before_the_threshold_low_and_lined_up():
    final = moved(*THRESHOLD, 3_000, KAUS_18L.heading_deg + 180)
    assert on_short_final(KAUS_18L, *final, height_m=160)
    off_line = moved(*final, 1_000, KAUS_18L.heading_deg + 90)
    assert not on_short_final(KAUS_18L, *off_line, height_m=160)
    assert not on_short_final(KAUS_18L, *final, height_m=1_500)


def test_conflict_needs_one_on_the_runway_and_another_on_final():
    rolling = (*moved(*THRESHOLD, 311, KAUS_18L.heading_deg), 0)
    arriving = (*moved(*THRESHOLD, 3_000, KAUS_18L.heading_deg + 180), 160)
    assert conflict(KAUS_18L, {"SWA708": rolling, "FDX1432": arriving}) == ("SWA708", "FDX1432")
    assert conflict(KAUS_18L, {"FDX1432": arriving}) is None


def point(along_m, right_m):
    """A point `along_m` down the centreline from the threshold and `right_m` to its right."""
    lat, lon = moved(*THRESHOLD, along_m, KAUS_18L.heading_deg)
    return moved(lat, lon, right_m, KAUS_18L.heading_deg + 90)


def test_off_centre_point_is_split_into_along_and_across():
    # 500 m along and 300 m to the right: far enough off the line that mixing up
    # the along and across parts would be off by more than 100 m.
    along, across = runway_position(KAUS_18L, *point(500, 300))
    assert along == pytest.approx(500, abs=2)
    assert across == pytest.approx(300, abs=2)


def test_runway_edge_counts_the_paved_width_plus_the_margin():
    # Half of 45.7 m plus the 20 m margin: 42.85 m either side of the centreline.
    assert on_runway(KAUS_18L, *point(1_000, 35), height_m=0)
    assert on_runway(KAUS_18L, *point(1_000, -35), height_m=0)
    assert not on_runway(KAUS_18L, *point(1_000, 60), height_m=0)


def test_aircraft_exactly_on_the_threshold_is_on_the_runway_not_on_final():
    assert on_runway(KAUS_18L, *THRESHOLD, height_m=0)
    assert not on_short_final(KAUS_18L, *THRESHOLD, height_m=0)
