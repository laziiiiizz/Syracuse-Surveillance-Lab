from surveillance_lab.integrity.health import (
    DEGRADED,
    OFFLINE,
    OK,
    health_state,
    outage_seconds,
)


def feed(aircraft, seconds, frozen=(), frozen_from=None, silent_aircraft=None):
    """State-vector rows (time, icao24, last contact): heard every second unless frozen."""
    rows = []
    for t in range(seconds):
        for n in range(aircraft):
            icao24 = f"a{n}"
            stuck = t in frozen and (silent_aircraft is None or icao24 in silent_aircraft)
            rows.append((t, icao24, frozen_from if stuck else t))
    return rows


def test_whole_feed_freezing_counts_as_outage():
    # Every aircraft last heard at 19 s while rows keep coming until 29 s: silent from 22 s on.
    rows = feed(10, 60, frozen=range(20, 30), frozen_from=19)
    assert outage_seconds(rows) == list(range(22, 30))


def test_seconds_with_no_rows_at_all_are_outage_too():
    # A total blackout leaves no rows to be silent in; it is the worst outage, not none.
    rows = [row for row in feed(10, 60) if not 20 <= row[0] <= 22]
    assert outage_seconds(rows) == [20, 21, 22]


def test_one_silent_aircraft_is_not_a_feed_outage():
    rows = feed(10, 60, frozen=range(20, 30), frozen_from=19, silent_aircraft={"a3"})
    assert outage_seconds(rows) == []


def test_too_little_traffic_says_nothing():
    rows = feed(3, 60, frozen=range(20, 30), frozen_from=19)
    assert outage_seconds(rows) == []


def test_state_against_the_99_9_percent_budget():
    # 99.9% of an hour leaves 3.6 s.
    assert health_state(outage_s=3, period_s=3_600) == OK
    assert health_state(outage_s=10, period_s=3_600) == DEGRADED
    assert health_state(outage_s=2_000, period_s=3_600) == OFFLINE


def test_outage_running_to_the_last_row_counts_its_last_second():
    rows = feed(10, 30, frozen=range(20, 30), frozen_from=19)
    assert outage_seconds(rows) == list(range(22, 30))
