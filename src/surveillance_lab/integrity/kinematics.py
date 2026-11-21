"""Physics checks on one aircraft's reported positions.

An ADS-B position is what the aircraft says about itself. A report that would need the
aircraft to move faster than any aircraft can is a sign of a fault or a false report.
"""

import math

# Fastest reported airliner ground speed is about 825 mph (369 m/s), British Airways,
# February 2020, with a jet-stream tailwind (docs/REFERENCES.md). 400 m/s leaves a margin.
# Military aircraft can be faster, so a flag means "check this", not "this is false".
MAX_GROUND_SPEED_MPS = 400.0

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
) -> list[dict]:
    """Reports in `track` (time, lat, lon) that imply a speed above `max_speed_mps`.

    Each report is compared with the previous report that had a different time. Reports with
    the same timestamp cannot give a speed and are skipped.
    """
    ordered = sorted(track)
    jumps = []
    previous = None
    for time, lat, lon in ordered:
        if previous is not None and time > previous[0]:
            meters = distance_m(previous[1], previous[2], lat, lon)
            speed = meters / (time - previous[0])
            if speed > max_speed_mps:
                jumps.append({"time": time, "lat": lat, "lon": lon, "speed_mps": speed})
        if previous is None or time > previous[0]:
            previous = (time, lat, lon)
    return jumps
