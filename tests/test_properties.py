"""Properties that must hold for any input, checked on many generated cases (Hypothesis)."""

import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from surveillance_lab.asterix import cat020, cat021
from surveillance_lab.integrity.drift import bearing_deg
from surveillance_lab.integrity.kinematics import distance_m, moved
from surveillance_lab.mlat.solver import ecef

latitudes = st.floats(min_value=-80.0, max_value=80.0)
longitudes = st.floats(min_value=-179.0, max_value=179.0)
addresses = st.integers(min_value=0, max_value=0xFFFFFF)
codes = st.integers(min_value=0, max_value=255)


@given(latitudes, longitudes, st.floats(min_value=1.0, max_value=200_000.0), st.floats(min_value=0.0, max_value=359.9))
def test_moved_point_is_the_given_distance_away_in_the_given_direction(lat, lon, distance, bearing):
    lat2, lon2 = moved(lat, lon, distance, bearing)
    assert distance_m(lat, lon, lat2, lon2) == pytest.approx(distance, rel=1e-6, abs=1e-3)
    turn = (bearing_deg(lat, lon, lat2, lon2) - bearing + 180) % 360 - 180
    assert abs(turn) < 1e-3 or distance < 10


@given(latitudes, longitudes, latitudes, longitudes)
def test_distance_is_symmetric_and_never_more_than_half_the_earth(lat1, lon1, lat2, lon2):
    there = distance_m(lat1, lon1, lat2, lon2)
    assert there == pytest.approx(distance_m(lat2, lon2, lat1, lon1), rel=1e-9, abs=1e-6)
    assert 0 <= there <= math.pi * 6_371_000.0 + 1e-6


@given(latitudes, longitudes, st.floats(min_value=-500.0, max_value=20_000.0))
def test_ecef_point_is_between_the_polar_and_equatorial_radius_plus_height(lat, lon, height):
    radius = math.dist((0, 0, 0), ecef(lat, lon, height))
    assert 6_356_752.3 + height - 1e-3 <= radius <= 6_378_137.0 + height + 1e-3


@settings(max_examples=300)
@given(codes, codes, st.floats(min_value=0.0, max_value=86_399.99), latitudes, longitudes, addresses)
def test_cat020_round_trip_stays_within_half_an_lsb(sac, sic, time_of_day, lat, lon, address):
    fix = {"sac": sac, "sic": sic, "time_of_day": time_of_day, "lat": lat, "lon": lon, "address": address}
    back = cat020.decode_block(cat020.encode_block([fix]))[0]
    assert (back["sac"], back["sic"], back["address"]) == (sac, sic, address)
    assert abs(back["lat"] - lat) <= cat020.LSB_DEG / 2 + 1e-12
    assert abs(back["lon"] - lon) <= cat020.LSB_DEG / 2 + 1e-12
    assert abs(back["time_of_day"] - time_of_day) <= cat020.TIME_LSB_S / 2 + 1e-9 or time_of_day > 86_400 - cat020.TIME_LSB_S


@settings(max_examples=300)
@given(codes, codes, latitudes, longitudes, addresses, st.floats(min_value=-10.0, max_value=600.0))
def test_cat021_round_trip_stays_within_half_an_lsb(sac, sic, lat, lon, address, level):
    report = {"sac": sac, "sic": sic, "lat": lat, "lon": lon, "address": address, "flight_level": level}
    back = cat021.decode_block(cat021.encode_block([report]))[0]
    assert (back["sac"], back["sic"], back["address"]) == (sac, sic, address)
    assert abs(back["lat"] - lat) <= cat021.LSB_DEG / 2 + 1e-12
    assert abs(back["lon"] - lon) <= cat021.LSB_DEG / 2 + 1e-12
    assert abs(back["flight_level"] - level) <= cat021.FL_LSB / 2 + 1e-12
