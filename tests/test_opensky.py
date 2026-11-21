from datetime import datetime, timezone

import pytest

from surveillance_lab.opensky import MAX_HOURS, KSYR_BOX, build_query, hour_of


def test_hour_of_rounds_down_to_the_start_of_the_hour():
    moment = datetime(2026, 11, 14, 15, 42, 7, tzinfo=timezone.utc)
    assert hour_of(moment) == int(datetime(2026, 11, 14, 15, tzinfo=timezone.utc).timestamp())


def test_query_always_filters_on_the_hour_partition():
    start = datetime(2026, 11, 14, 15, tzinfo=timezone.utc)
    sql = build_query("state_vectors_data4", ["icao24", "lat"], start, hours=1, box=KSYR_BOX)
    assert "hour >= 1794668400" in sql
    assert "hour < 1794672000" in sql
    assert "lat BETWEEN 42.6 AND 43.6" in sql


def test_query_longer_than_the_limit_is_refused():
    start = datetime(2026, 11, 14, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="hours"):
        build_query("state_vectors_data4", ["icao24"], start, hours=MAX_HOURS + 1)


def test_zero_hours_is_refused():
    start = datetime(2026, 11, 14, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="hours"):
        build_query("state_vectors_data4", ["icao24"], start, hours=0)


def test_table_partitioned_by_day_is_refused():
    start = datetime(2026, 11, 14, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="table"):
        build_query("flights_data4", ["icao24"], start, hours=1)


def test_column_names_must_be_plain_identifiers():
    start = datetime(2026, 11, 14, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="column"):
        build_query("state_vectors_data4", ["icao24; DROP TABLE x"], start, hours=1)


def test_start_time_without_timezone_is_refused():
    with pytest.raises(ValueError, match="timezone"):
        build_query("state_vectors_data4", ["icao24"], datetime(2026, 11, 14), hours=1)
