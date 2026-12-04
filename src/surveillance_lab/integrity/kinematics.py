"""Physics checks on one aircraft's reported ADS-B positions."""

import math

from surveillance_lab.integrity.look_back import look_back_flags, window_pairs

# Fastest reported airliner ground speed: ~369 m/s (BA, Feb 2020). See docs/REFERENCES.md.
MAX_GROUND_SPEED_MPS = 400.0

# 14 CFR 91.227: ADS-B position accuracy better than 0.05 NM (92.6 m), 95%.
POSITION_ERROR_M = 92.6

EARTH_RADIUS_M = 6_371_000.0

# The per-report allowance of two position errors (185 m) is worth 185 m / dt: at two reports a
# second the jump check alone lets 770 m/s through. Over 10 s the same allowance adds 18.5 m/s.
SUSTAINED_WINDOW_S = 10.0


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres (haversine)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def moved(lat: float, lon: float, distance: float, bearing_deg: float) -> tuple[float, float]:
    """Point `distance` metres from (lat, lon) along a great circle at `bearing_deg` from north."""
    phi, lam = math.radians(lat), math.radians(lon)
    theta, delta = math.radians(bearing_deg), distance / EARTH_RADIUS_M
    phi2 = math.asin(math.sin(phi) * math.cos(delta) + math.cos(phi) * math.sin(delta) * math.cos(theta))
    lam2 = lam + math.atan2(math.sin(theta) * math.sin(delta) * math.cos(phi), math.cos(delta) - math.sin(phi) * math.sin(phi2))
    return math.degrees(phi2), math.degrees(lam2)


def implausible_jumps(
    track: list[tuple[float, float, float]],
    max_speed_mps: float = MAX_GROUND_SPEED_MPS,
    position_error_m: float = POSITION_ERROR_M,
) -> list[dict]:
    """Reports in `track` (time, lat, lon) that moved further than any aircraft could.

    Allowed step = max_speed_mps x gap + 2 x position_error_m, measured from the last trusted
    report, so one bad report is flagged once. Look-back: if a report fails against the last
    trusted report but passes against the one before, the next report decides which one is bad
    (a longer gap alone allows more distance, so passing against an older report is not proof).
    """

    def plausible(a, b) -> bool:
        (a_time, a_lat, a_lon), (b_time, b_lat, b_lon) = a, b
        return distance_m(a_lat, a_lon, b_lat, b_lon) <= max_speed_mps * (b_time - a_time) + 2 * position_error_m

    def off_line(a, middle, b) -> float:
        (a_time, a_lat, a_lon), (mid_time, mid_lat, mid_lon), (b_time, b_lat, b_lon) = a, middle, b
        share = (mid_time - a_time) / (b_time - a_time)
        expected_lat = a_lat + (b_lat - a_lat) * share
        expected_lon = a_lon + (b_lon - a_lon) * share
        return distance_m(mid_lat, mid_lon, expected_lat, expected_lon)

    def jump(a, b) -> dict:
        (a_time, a_lat, a_lon), (b_time, b_lat, b_lon) = a, b
        speed = distance_m(a_lat, a_lon, b_lat, b_lon) / (b_time - a_time)
        return {"time": b_time, "lat": b_lat, "lon": b_lon, "speed_mps": speed}

    return look_back_flags(track, plausible, off_line, jump)


def sustained_jumps(
    track: list[tuple[float, float, float]],
    max_speed_mps: float = MAX_GROUND_SPEED_MPS,
    position_error_m: float = POSITION_ERROR_M,
    window_s: float = SUSTAINED_WINDOW_S,
) -> list[dict]:
    """Reports that end a stretch flown faster than any aircraft, measured over `window_s`.

    Each report (time s, lat, lon) is compared with the last report at least `window_s` earlier.
    Reports already flagged by implausible_jumps are left out first, so one bad position cannot be
    the far end of a comparison and put the blame on the good reports after it.
    """
    bad = {jump["time"] for jump in implausible_jumps(track, max_speed_mps, position_error_m)}
    reports = sorted({report[0]: report for report in track if report[0] not in bad}.values())
    flags = []
    for (_, earlier_lat, earlier_lon), (time, lat, lon), dt in window_pairs(reports, window_s):
        distance = distance_m(earlier_lat, earlier_lon, lat, lon)
        if distance > max_speed_mps * dt + 2 * position_error_m:
            flags.append({"time": time, "lat": lat, "lon": lon, "speed_mps": distance / dt})
    return flags


def stale_position(previous, flagged, following, max_speed_mps: float = MAX_GROUND_SPEED_MPS, position_error_m: float = POSITION_ERROR_M) -> bool:
    """True if `flagged` looks like an old position under a new time, not a wrong position.

    Reports are (time s, lat, lon). The track that skips the flagged report is plausible, the step
    out of it is not, and the flagged position lies on the track between its neighbours but was
    reached too slowly: the aircraft was there earlier (wide box 2026-11-19 20Z: 7 of 18 jump flags).
    """
    def step(a, b):
        return distance_m(a[1], a[2], b[1], b[2]), b[0] - a[0]

    skip_m, skip_s = step(previous, following)
    into_m, into_s = step(previous, flagged)
    out_m, out_s = step(flagged, following)
    if skip_s <= 0 or into_s <= 0 or out_s <= 0:
        return False
    slack = 2 * position_error_m
    skip_ok = skip_m <= max_speed_mps * skip_s + slack
    out_bad = out_m > max_speed_mps * out_s + slack
    on_track = into_m + out_m <= skip_m + slack
    too_slow = into_m / into_s < skip_m / skip_s
    return skip_ok and out_bad and on_track and too_slow
