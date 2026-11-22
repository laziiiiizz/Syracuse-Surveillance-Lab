"""Common-mode events: many aircraft failing at the same moment point at the data path.

One aircraft sending bad positions fails alone. When the feed drops for a few seconds, every
aircraft's first report after the gap can look like a jump at once (wide box 2026-11-19 20Z:
14 aircraft within one second). The limits are project choices.
"""

MIN_AIRCRAFT = 5
WINDOW_S = 1.0


def split_common_mode(
    flags: list[tuple[str, float]],
    min_aircraft: int = MIN_AIRCRAFT,
    window_s: float = WINDOW_S,
) -> tuple[list[tuple[str, float]], list[tuple[str, float]]]:
    """(flags kept against the aircraft, flags blamed on the data path) from (icao24, time) flags."""
    aircraft, common = [], []
    for icao, time in flags:
        nearby = {other for other, t in flags if abs(t - time) <= window_s}
        (common if len(nearby) >= min_aircraft else aircraft).append((icao, time))
    return aircraft, common
