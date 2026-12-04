"""Clock calibration for LocaRDS receptions, as used in AR-002.

A pair of sensors that heard the same message should measure a time difference equal to the
difference of their distances to the aircraft. What is left over, in metres, is the difference of
their clock offsets plus noise. The offsets are solved relative to the sensor in most pairs
(calibration.sensor_offsets), and a sensor whose median left-over error stays above
MAX_SENSOR_ERROR_M is not used.
"""

import itertools
import json
from collections import defaultdict
from statistics import median

import numpy as np

from surveillance_lab.mlat.calibration import sensor_offsets
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef

MAX_SENSOR_ERROR_M = 300.0
# LocaRDS receive times are in nanoseconds.
SECONDS_PER_NS = 1e-9


def pair_errors(frame, points: dict) -> list[tuple]:
    """(sensor 1, sensor 2, measured minus geometric range difference in metres) for each pair that
    heard the same message; `frame` has latitude, longitude, geoAltitude, measurements (ns)."""
    pairs = []
    for row in frame.itertuples():
        aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
        heard = [(s, t) for s, t, _ in json.loads(row.measurements) if s in points]
        for (s1, t1), (s2, t2) in itertools.combinations(heard, 2):
            geometric = np.linalg.norm(aircraft - points[s1]) - np.linalg.norm(aircraft - points[s2])
            pairs.append((s1, s2, SPEED_OF_LIGHT * (t1 - t2) * SECONDS_PER_NS - geometric))
    return pairs


def calibrate(frame, points: dict, max_sensor_error_m: float = MAX_SENSOR_ERROR_M) -> tuple[dict, set]:
    """(clock offset in metres per sensor, sensors whose median left-over error is small enough)."""
    pairs = pair_errors(frame, points)
    counts = defaultdict(int)
    for s1, s2, _ in pairs:
        counts[s1] += 1
        counts[s2] += 1
    offsets = sensor_offsets(pairs, anchor=max(counts, key=counts.get))
    residuals = defaultdict(list)
    for s1, s2, error in pairs:
        if s1 in offsets and s2 in offsets:
            residual = abs(error - (offsets[s1] - offsets[s2]))
            residuals[s1].append(residual)
            residuals[s2].append(residual)
    usable = {s for s, values in residuals.items() if median(values) <= max_sensor_error_m}
    return offsets, usable


def synced_times(measurements: list, offsets: dict, usable: set) -> list[tuple]:
    """(sensor, arrival time in seconds with its clock offset removed) for the usable sensors."""
    return [
        (sensor, time_ns * SECONDS_PER_NS - offsets[sensor] / SPEED_OF_LIGHT)
        for sensor, time_ns, _ in measurements
        if sensor in usable
    ]
