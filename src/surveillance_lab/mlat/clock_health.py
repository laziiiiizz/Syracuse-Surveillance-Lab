"""Sensor clock health from aircraft of opportunity.

For every reception, a sensor's implied emission time (arrival time minus range / c) is compared
with the median of the other sensors that heard the same message. A healthy clock deviates by
nanoseconds; LocaRDS has sensors whose timestamps land a whole second (or 0.4-0.6 s) off. Many
aircraft feed each window, so one aircraft with a bad position cannot fake a clock fault.
"""

from statistics import median

WINDOW_S = 10.0
MIN_SAMPLES = 3
MAX_DEVIATION_S = 1e-3


def bad_windows(
    samples: list[tuple[float, float]],
    window_s: float = WINDOW_S,
    min_samples: int = MIN_SAMPLES,
    max_deviation_s: float = MAX_DEVIATION_S,
) -> list[tuple[float, float]]:
    """(window start, median deviation s) for windows whose median deviation exceeds the limit.

    `samples` holds (time s, deviation s) for one sensor.
    """
    windows: dict[int, list[float]] = {}
    for time, deviation in samples:
        windows.setdefault(int(time // window_s), []).append(deviation)
    bad = []
    for index in sorted(windows):
        values = windows[index]
        if len(values) < min_samples:
            continue
        middle = median(values)
        if abs(middle) > max_deviation_s:
            bad.append((index * window_s, middle))
    return bad
