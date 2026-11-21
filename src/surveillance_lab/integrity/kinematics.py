"""Physics checks on one aircraft's reported positions.

An ADS-B position is what the aircraft says about itself. A report that would need the
aircraft to move faster than any aircraft can is a sign of a fault or a false report.
"""

import math

# Fastest reported airliner ground speed is about 825 mph (369 m/s), British Airways,
# February 2020, with a jet-stream tailwind (docs/REFERENCES.md). 400 m/s leaves a margin.
# Military aircraft can be faster, so a flag means "check this", not "this is false".
MAX_GROUND_SPEED_MPS = 400.0

# 14 CFR 91.227 requires ADS-B position accuracy better than 0.05 NM (92.6 m) with 95%
# certainty (NACp 8). Two reports can each be off by that much, so a step between them may be
# up to 2 x 92.6 m longer than the speed limit alone allows. Without this, reports that arrive
# a fraction of a second apart turn normal position error into impossible-looking speeds
# (seen on real KSYR data, 2026-11-14 15Z: 4 false flags, all with gaps under 0.7 s).
POSITION_ERROR_M = 92.6

EARTH_RADIUS_M = 6_371_000.0


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres (haversine formula)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def implausible_jumps(
    track: list[tuple[float, float, float]],
    max_speed_mps: float = MAX_GROUND_SPEED_MPS,
    position_error_m: float = POSITION_ERROR_M,
) -> list[dict]:
    """Reports in `track` (time, lat, lon) that moved further than any aircraft could.

    The allowed step is max_speed_mps x time gap, plus the position error of both reports.
    Each report is compared with the previous report that had a different time. Reports with
    the same timestamp cannot give a speed and are skipped.
    """
    ordered = sorted(track)
    jumps = []
    previous = None
    for time, lat, lon in ordered:
        if previous is not None and time > previous[0]:
            gap = time - previous[0]
            meters = distance_m(previous[1], previous[2], lat, lon)
            allowed = max_speed_mps * gap + 2 * position_error_m
            if meters > allowed:
                jumps.append({"time": time, "lat": lat, "lon": lon, "speed_mps": meters / gap})
        if previous is None or time > previous[0]:
            previous = (time, lat, lon)
    return jumps
