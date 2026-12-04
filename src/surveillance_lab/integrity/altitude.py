"""Altitude cross-check: GPS (geometric) minus barometric altitude, compared with neighbours.

Weather shifts geo - baro for every aircraft in the same area and altitude band, so an aircraft
is judged against its neighbours, not a fixed limit (approach: USPTO 11867796, docs/REFERENCES.md).
"""

from statistics import median

from surveillance_lab.integrity.look_back import look_back_flags, window_pairs

BAND_M = 1_500.0
MIN_NEIGHBOURS = 5
SPREAD_FACTOR = 5.0
MIN_DEVIATION_M = 150.0
MAD_TO_SIGMA = 1.4826


# Emergency descents are reported above 8,000 ft/min; 12,000 ft/min (61 m/s) is above all
# reported civil figures (docs/REFERENCES.md). Barometric altitude moves in 25 ft (7.62 m) steps.
MAX_VERTICAL_MPS = 61.0
ALTITUDE_STEP_M = 7.62
# The per-report allowance of two altitude codes is worth 15.24 m / dt: at two reports a second the
# climb check alone lets 91 m/s through. Over 10 s the same allowance adds only 1.5 m/s.
SUSTAINED_WINDOW_S = 10.0

# Highest certified business-jet ceiling is 51,000 ft (docs/REFERENCES.md); 60,000 ft leaves margin.
MAX_ALTITUDE_M = 18_288.0


def above_ceiling(altitude_m: float, ceiling_m: float = MAX_ALTITUDE_M) -> bool:
    """True if a reported altitude is higher than any certified aircraft can fly."""
    return altitude_m > ceiling_m


def implausible_climbs(track: list[tuple[float, float]], max_rate_mps: float = MAX_VERTICAL_MPS) -> list[dict]:
    """Reports in `track` (time, baro m) that changed altitude faster than any aircraft can.

    Same look-back as the jump check: if a report fails against the last trusted report but
    passes against the one before, the next report decides which of the two is bad: the one
    further from the straight line between the reports on either side. Near the limit the next
    report can fit both, so plausibility alone cannot decide.
    """

    def plausible(a, b) -> bool:
        (a_time, a_altitude), (b_time, b_altitude) = a, b
        return abs(b_altitude - a_altitude) <= max_rate_mps * (b_time - a_time) + 2 * ALTITUDE_STEP_M

    def off_line(a, middle, b) -> float:
        (a_time, a_altitude), (mid_time, mid_altitude), (b_time, b_altitude) = a, middle, b
        expected = a_altitude + (b_altitude - a_altitude) * (mid_time - a_time) / (b_time - a_time)
        return abs(mid_altitude - expected)

    def flag(a, b) -> dict:
        (a_time, a_altitude), (b_time, b_altitude) = a, b
        return {"time": b_time, "altitude_m": b_altitude, "rate_mps": abs(b_altitude - a_altitude) / (b_time - a_time)}

    return look_back_flags(track, plausible, off_line, flag)


def fresh_readings(readings: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
    """Readings (time, baro, geo) where both altitudes changed since the last kept reading.

    State vectors repeat the last known values when updates stop, and baro and geo can go
    stale at different moments, which makes a false offset.
    """
    kept: list[tuple[float, float, float]] = []
    for time, baro, geo in sorted(readings):
        if not kept or (baro != kept[-1][1] and geo != kept[-1][2]):
            kept.append((time, baro, geo))
    return kept


def sustained_climbs(
    track: list[tuple[float, float]],
    max_rate_mps: float = MAX_VERTICAL_MPS,
    window_s: float = SUSTAINED_WINDOW_S,
) -> list[dict]:
    """Reports that end a climb or descent too fast for any aircraft, measured over `window_s`.

    Each report is compared with the last report at least `window_s` earlier. Reports already
    flagged by implausible_climbs are left out first, so one spike cannot be the far end of a
    comparison and put the blame on the good reports after it.
    """
    spikes = {flag["time"] for flag in implausible_climbs(track, max_rate_mps)}
    reports = sorted({report[0]: report for report in track if report[0] not in spikes}.values())
    flags = []
    for (_, earlier_altitude), (time, altitude), dt in window_pairs(reports, window_s):
        change = abs(altitude - earlier_altitude)
        if change > max_rate_mps * dt + 2 * ALTITUDE_STEP_M:
            flags.append({"time": time, "altitude_m": altitude, "rate_mps": change / dt})
    return flags


def offset_outliers(aircraft: dict[str, tuple[float, float]]) -> list[dict]:
    """Aircraft whose geo - baro offset is far from neighbours within BAND_M of altitude.

    `aircraft` maps icao24 to (median barometric altitude m, median geo - baro offset m).
    """
    outliers = []
    for icao24, (baro, offset) in aircraft.items():
        neighbours = [
            other_offset
            for other, (other_baro, other_offset) in aircraft.items()
            if other != icao24 and abs(other_baro - baro) <= BAND_M
        ]
        if len(neighbours) < MIN_NEIGHBOURS:
            continue

        centre = median(neighbours)
        spread = MAD_TO_SIGMA * median(abs(value - centre) for value in neighbours)
        limit = max(MIN_DEVIATION_M, SPREAD_FACTOR * spread)
        deviation = offset - centre
        if abs(deviation) > limit:
            outliers.append(
                {"icao24": icao24, "baro_m": baro, "offset_m": offset, "neighbour_offset_m": centre,
                 "deviation_m": deviation, "limit_m": limit, "neighbours": len(neighbours)}
            )
    return outliers
