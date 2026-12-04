from surveillance_lab.live import Tracker, parse_states

SAMPLE = {
    "time": 1795200000,
    "states": [
        ["a1b2c3", "AAL123  ", "United States", 1795199998, 1795199999, -76.10, 43.11, 3000.0, False, 200.0, 90.0, 0.0, None, 3100.0, "1200", False, 0],
        ["d4e5f6", None, "Canada", None, 1795199990, None, None, None, True, 0.0, None, None, None, None, None, False, 0],
    ],
}


def test_states_are_read_by_position_in_the_documented_order():
    reports = parse_states(SAMPLE)
    assert reports == [
        {"icao24": "a1b2c3", "callsign": "AAL123", "time": 1795199998, "lat": 43.11, "lon": -76.10, "baro_m": 3000.0, "on_ground": False}
    ]


def test_fresh_only_drops_reports_not_heard_recently():
    # Real case, live KSYR 2026-11-21: oldest position per response was a median 327 s old.
    stale = ["0a0b0c", "OLD1", "US", 1795199500, 1795199600, -76.0, 43.0, 2000.0, False, 0, 0, 0, None, 2100.0, None, False, 0]
    payload = {"time": 1795200000, "states": SAMPLE["states"] + [stale]}
    assert [r["icao24"] for r in parse_states(payload)] == ["a1b2c3", "0a0b0c"]
    assert [r["icao24"] for r in parse_states(payload, fresh_only=True)] == ["a1b2c3"]


def test_empty_response_gives_no_reports():
    assert parse_states({"time": 1, "states": None}) == []


def test_tracker_reports_a_jump_once_and_ignores_repeated_reports():
    tracker = Tracker()
    first = {"icao24": "a1", "callsign": "X", "time": 0, "lat": 43.0, "lon": -76.1, "baro_m": 3000.0, "on_ground": False}
    assert tracker.update([first]) == []
    assert tracker.update([first]) == []
    jumped = dict(first, time=10, lat=43.5)
    new = tracker.update([jumped])
    assert [(row["icao24"], row["time"]) for row in new] == [("a1", 10)]
    assert tracker.update([jumped]) == []


def test_report_missing_only_longitude_or_latitude_is_skipped():
    no_lon = ["0a0b0d", "X1", "US", 1795199998, 1795199999, None, 43.0, 2000.0, False, 0, 0, 0, None, 2100.0, None, False, 0]
    no_lat = ["0a0b0e", "X2", "US", 1795199998, 1795199999, -76.0, None, 2000.0, False, 0, 0, 0, None, 2100.0, None, False, 0]
    assert parse_states({"time": 1795200000, "states": [no_lon, no_lat]}) == []
