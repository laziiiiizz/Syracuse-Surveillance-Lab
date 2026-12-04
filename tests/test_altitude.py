import pytest

from surveillance_lab.integrity.altitude import (
    MAX_VERTICAL_MPS,
    above_ceiling,
    fresh_readings,
    implausible_climbs,
    offset_outliers,
    sustained_climbs,
)


def test_normal_climb_is_not_flagged():
    track = [(float(t), 1_000.0 + 15.0 * t) for t in range(30)]
    assert implausible_climbs(track) == []


def test_altitude_jump_faster_than_any_aircraft_climbs_is_flagged():
    track = [(0.0, 3_000.0), (1.0, 3_010.0), (2.0, 3_400.0), (3.0, 3_020.0)]
    flags = implausible_climbs(track)
    assert [row["time"] for row in flags] == [2.0]
    assert flags[0]["rate_mps"] > MAX_VERTICAL_MPS
    assert flags[0]["rate_mps"] == pytest.approx(390.0)
    assert flags[0]["altitude_m"] == 3_400.0


def test_altitude_step_of_one_code_in_a_short_gap_is_not_flagged():
    assert implausible_climbs([(0.0, 3_000.0), (0.2, 3_007.62)]) == []


def test_frozen_repeated_values_count_once():
    # Real case ab282b, KSYR 2026-11-19 20Z: values froze after coverage was lost.
    readings = [(0, 1623.0, 1729.7), (15, 1463.0, 1714.5), (30, 1463.0, 1714.5), (45, 1173.5, 1554.5)]
    readings += [(60 + 15 * i, 1173.5, 1554.5) for i in range(20)]
    assert fresh_readings(readings) == [(0, 1623.0, 1729.7), (15, 1463.0, 1714.5), (45, 1173.5, 1554.5)]


def test_reading_with_only_one_altitude_updated_is_dropped():
    readings = [(0, 3000.0, 3130.0), (1, 2950.0, 3130.0), (2, 2900.0, 3030.0)]
    assert fresh_readings(readings) == [(0, 3000.0, 3130.0), (2, 2900.0, 3030.0)]


def fleet(offsets: dict[str, float], baro_m: float = 10_000.0) -> dict[str, tuple[float, float]]:
    return {icao24: (baro_m, offset) for icao24, offset in offsets.items()}


def test_aircraft_with_offset_far_from_its_neighbours_is_flagged():
    aircraft = fleet({f"a{i}": 200.0 + (i % 5) * 10 for i in range(10)})
    aircraft["bad"] = (10_000.0, 900.0)
    assert [row["icao24"] for row in offset_outliers(aircraft)] == ["bad"]


def test_consistent_fleet_has_no_outliers():
    aircraft = fleet({f"a{i}": 200.0 + (i % 5) * 10 for i in range(10)})
    assert offset_outliers(aircraft) == []


def test_too_few_neighbours_gives_no_verdict():
    aircraft = fleet({"a1": 200.0, "a2": 210.0, "bad": 900.0})
    assert offset_outliers(aircraft) == []


def test_aircraft_are_compared_only_within_their_altitude_band():
    high = fleet({f"h{i}": 400.0 + (i % 5) * 10 for i in range(8)}, baro_m=11_000.0)
    low = fleet({f"l{i}": 50.0 + (i % 5) * 10 for i in range(8)}, baro_m=2_000.0)
    assert offset_outliers({**high, **low}) == []


def test_small_spread_still_needs_a_minimum_deviation():
    aircraft = fleet({f"a{i}": 200.0 for i in range(10)})
    aircraft["near"] = (10_000.0, 260.0)
    assert offset_outliers(aircraft) == []


def test_highest_certified_business_jet_ceiling_is_not_flagged():
    assert above_ceiling(15_545.0) is False


def test_altitude_no_civil_aircraft_reaches_is_flagged():
    # Real case: airborne report at the KROC position, 2026-11, 36,027 m.
    assert above_ceiling(36_027.0) is True


def test_missed_spike_does_not_shift_the_blame_to_the_next_good_report():
    # Real case: planted 100 m spikes, 2026-11-19 20Z, 21 extra flags on the report after the spike.
    track = [(float(t), 5_000.0) for t in range(10)] + [(10.5, 5_100.0)] + [(11.5 + t, 5_000.0) for t in range(10)]
    assert [flag["time"] for flag in implausible_climbs(track)] == [10.5]


def test_spike_near_the_floor_is_blamed_not_the_report_before_it():
    # Real case (planted 100 m spike, 2026-11-19 20Z): the report after the spike fits both the spike
    # and the report before it, and the old rule blamed the good report before the spike.
    track = [(0.0, 3_800.0), (0.81, 3_810.0), (2.30, 3_817.6), (2.72, 3_925.2), (4.28, 3_832.9), (4.69, 3_840.5), (6.84, 3_855.7)]
    assert [flag["time"] for flag in implausible_climbs(track)] == [2.72]


def test_climb_rate_uses_the_real_time_between_reports():
    # 400 m up in half a second is 800 m/s.
    flags = implausible_climbs([(0.0, 3_000.0), (0.5, 3_400.0), (1.0, 3_000.0)])
    assert flags[0]["rate_mps"] == pytest.approx(800.0)


def test_climb_limit_scales_with_the_time_between_reports():
    # 50 m in 0.5 s is over 61 m/s * 0.5 s + two 7.62 m altitude codes = 45.7 m.
    assert [f["time"] for f in implausible_climbs([(0.0, 3_000.0), (0.5, 3_050.0), (1.0, 3_000.0)])] == [0.5]
    # 20 m per half second is a normal 40 m/s climb.
    assert implausible_climbs([(0.0, 3_000.0), (0.5, 3_020.0), (1.0, 3_040.0)]) == []


def test_steady_climb_above_the_limit_is_caught_over_ten_seconds():
    # 40 m every half second is 80 m/s: each step fits the per-report allowance (45.7 m),
    # but over 10 s the aircraft gains 800 m, far over 61 m/s * 10 s + 15.24 m = 625 m.
    track = [(t * 0.5, 3_000.0 + t * 40.0) for t in range(41)]
    assert implausible_climbs(track) == []
    flags = sustained_climbs(track)
    assert flags and flags[0]["time"] == 10.0
    assert flags[0]["rate_mps"] == pytest.approx(80.0)


def test_fast_but_possible_climb_is_not_a_sustained_climb():
    track = [(t * 0.5, 3_000.0 + t * 25.0) for t in range(41)]
    assert sustained_climbs(track) == []


def test_sustained_check_needs_ten_seconds_of_reports():
    track = [(t * 0.5, 3_000.0 + t * 40.0) for t in range(19)]
    assert sustained_climbs(track) == []


def test_one_spike_does_not_make_later_good_reports_a_sustained_climb():
    track = [(float(t), 3_000.0 + t * 5.0) for t in range(30)]
    track[8] = (8.0, 3_600.0)
    assert [f["time"] for f in implausible_climbs(track)] == [8.0]
    assert sustained_climbs(track) == []


def test_sustained_climb_is_found_on_a_clock_that_does_not_start_at_zero():
    track = [(1_000.0 + t * 0.5, 3_000.0 + t * 40.0) for t in range(41)]
    flags = sustained_climbs(track)
    assert flags and flags[0]["time"] == 1_010.0
    assert flags[0]["rate_mps"] == pytest.approx(80.0)


def test_sustained_climb_allows_two_altitude_codes_over_the_window():
    # 61 m/s * 10 s + 2 * 7.62 m = 625.24 m: a steady 62 m/s (620 m in 10 s) passes, 64 m/s
    # (640 m) does not. Reports every 0.5 s so that no single step fails the spike check.
    def steady(rate):
        return [(1_000.0 + t * 0.5, 3_000.0 + t * 0.5 * rate) for t in range(21)]

    assert implausible_climbs(steady(64.0)) == []
    assert sustained_climbs(steady(62.0)) == []
    assert [f["time"] for f in sustained_climbs(steady(64.0))] == [1_010.0]


def test_offset_typical_of_another_band_is_still_an_outlier_in_its_own():
    # At 11 km the fleet's geo - baro offset is about 420 m; at 2 km it is about 70 m. An aircraft at
    # 11 km showing 60 m is wrong for its band, even though the low fleet would make it look normal.
    high = fleet({f"h{i}": 400.0 + (i % 5) * 10 for i in range(8)}, baro_m=11_000.0)
    low = fleet({f"l{i}": 50.0 + (i % 5) * 10 for i in range(8)}, baro_m=2_000.0)
    odd = fleet({"odd": 60.0}, baro_m=11_000.0)
    assert [row["icao24"] for row in offset_outliers({**high, **low, **odd})] == ["odd"]


def test_sustained_climb_late_in_a_long_track_is_judged_over_the_last_window():
    # 60 s level, then 15 s climbing at 70 m/s, two reports a second: each step is legal on its own.
    t0 = 1795200000.0
    level = [(t0 + i * 0.5, 3_000.0) for i in range(120)]
    climb = [(t0 + 59.5 + j * 0.5, 3_000.0 + j * 35.0) for j in range(1, 31)]
    track = level + climb
    assert implausible_climbs(track) == []
    flags = sustained_climbs(track)
    assert flags and all(flag["time"] > t0 + 59.5 for flag in flags)
