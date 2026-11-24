"""Physics checks on one aircraft's reported ADS-B positions."""

import math

# Fastest reported airliner ground speed: ~369 m/s (BA, Feb 2020). See docs/REFERENCES.md.
MAX_GROUND_SPEED_MPS = 400.0

# 14 CFR 91.227: ADS-B position accuracy better than 0.05 NM (92.6 m), 95%.
POSITION_ERROR_M = 92.6

# Flags in a row before the track is taken to have really moved.
ACCEPT_AFTER_FLAGS = 3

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
        gap = b[0] - a[0]
        return distance_m(a[1], a[2], b[1], b[2]) <= max_speed_mps * gap + 2 * position_error_m

    def off_line(a, middle, b) -> float:
        # How far `middle` sits from where a straight, steady track from a to b would put it.
        share = (middle[0] - a[0]) / (b[0] - a[0])
        expected_lat = a[1] + (b[1] - a[1]) * share
        expected_lon = a[2] + (b[2] - a[2]) * share
        return distance_m(middle[1], middle[2], expected_lat, expected_lon)

    def jump(a, b) -> dict:
        return {"time": b[0], "lat": b[1], "lon": b[2], "speed_mps": distance_m(a[1], a[2], b[1], b[2]) / (b[0] - a[0])}

    jumps = []
    trusted = before = pending = None
    flags_in_a_row = 0
    for report in sorted(track):
        if trusted is None:
            trusted = report
            continue
        if pending is not None:
            earlier, suspect, candidate = pending
            pending = None
            if report[0] > candidate[0] and plausible(candidate, report) and off_line(earlier, suspect, report) > off_line(earlier, candidate, report):
                jumps.append(jump(earlier, suspect))
                before, trusted = earlier, candidate
            else:
                jumps.append(jump(suspect, candidate))
                flags_in_a_row = 1
        if report[0] <= trusted[0]:
            continue

        if plausible(trusted, report):
            before, trusted, flags_in_a_row = trusted, report, 0
        elif flags_in_a_row == 0 and before is not None and plausible(before, report):
            pending = (before, trusted, report)
        else:
            jumps.append(jump(trusted, report))
            flags_in_a_row += 1
            if flags_in_a_row >= ACCEPT_AFTER_FLAGS:
                before, trusted, flags_in_a_row = trusted, report, 0
    if pending is not None:
        jumps.append(jump(pending[1], pending[2]))
    return sorted(jumps, key=lambda row: row["time"])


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
    start = 0
    for report in reports:
        while start + 1 < len(reports) and report[0] - reports[start + 1][0] >= window_s:
            start += 1
        earlier = reports[start]
        dt = report[0] - earlier[0]
        if dt < window_s:
            continue
        distance = distance_m(earlier[1], earlier[2], report[1], report[2])
        if distance > max_speed_mps * dt + 2 * position_error_m:
            flags.append({"time": report[0], "lat": report[1], "lon": report[2], "speed_mps": distance / dt})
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
