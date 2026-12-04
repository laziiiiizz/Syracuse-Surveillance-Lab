"""Multilateration: aircraft position from time differences of arrival (TDOA).

Barometric altitude is taken as known, so latitude and longitude are solved by Gauss-Newton
least squares on the range differences; three receivers are the minimum.
"""

import math

import numpy as np

from surveillance_lab.coverage import radio_horizon_km
from surveillance_lab.integrity.kinematics import distance_m

SPEED_OF_LIGHT = 299_792_458.0

# Two range differences plus the known altitude: the fewest receivers that give a fix (it can still
# be ambiguous, see ambiguity.py; 4+ give a unique one).
MIN_FIX_RECEIVERS = 3
# Leaving one receiver out must leave more than a bare fix, so the rest can still disagree with it.
MIN_LEAVE_ONE_OUT_RECEIVERS = 5

# WGS84 ellipsoid.
WGS84_A = 6_378_137.0
WGS84_E2 = 6.69437999014e-3


def ecef(lat: float, lon: float, altitude_m: float) -> tuple[float, float, float]:
    """WGS84 latitude/longitude/height to Earth-centred, Earth-fixed metres."""
    phi, lam = math.radians(lat), math.radians(lon)
    n = WGS84_A / math.sqrt(1 - WGS84_E2 * math.sin(phi) ** 2)
    return (
        (n + altitude_m) * math.cos(phi) * math.cos(lam),
        (n + altitude_m) * math.cos(phi) * math.sin(lam),
        (n * (1 - WGS84_E2) + altitude_m) * math.sin(phi),
    )


def _range_differences(lat, lon, altitude_m, points, times):
    position = np.array(ecef(lat, lon, altitude_m))
    ranges = [np.linalg.norm(position - point) for point in points]
    return np.array([(ranges[i] - ranges[0]) - SPEED_OF_LIGHT * (times[i] - times[0]) for i in range(1, len(points))])


def residual_rms_m(fix, receivers, times, altitude_m: float) -> float:
    """How far the arrival times still disagree with the fix (metres). Zero for exactly 3 receivers."""
    points = [np.array(ecef(*receiver)) for receiver in receivers]
    residual = _range_differences(fix[0], fix[1], altitude_m, points, times)
    return float(np.sqrt(np.mean(residual**2)))


def within_horizon(fix, receivers, altitude_m: float) -> bool:
    """True if every receiver is inside its radio horizon to an aircraft at the fix."""
    return all(
        distance_m(fix[0], fix[1], lat, lon) / 1_000 <= radio_horizon_km(max(height, 0.0), max(altitude_m, 0.0))
        for lat, lon, height in receivers
    )


def locate(
    receivers: list[tuple[float, float, float]],
    times: list[float],
    altitude_m: float,
    start: tuple[float, float],
    iterations: int = 30,
) -> tuple[float, float] | None:
    """(lat, lon) from receiver positions and arrival times (s), or None with < 3 receivers.

    Times should count from a nearby reference (LocaRDS times stay under a few hundred seconds).
    Seconds since 1970 are too large for float64 to hold to the nanosecond: near 1.8e9 s the
    smallest step is 238 ns, about 71 m of range.
    """
    if len(receivers) < MIN_FIX_RECEIVERS or len(receivers) != len(times):
        return None
    points = [np.array(ecef(*receiver)) for receiver in receivers]
    estimate = np.array(start, dtype=float)
    step_deg = 1e-6  # finite-difference step for the Jacobian, about 0.1 m
    converged_deg = 1e-9  # stop once an update moves the fix by about 0.1 mm
    for _ in range(iterations):
        residual = _range_differences(*estimate, altitude_m, points, times)
        jacobian = np.column_stack([
            (_range_differences(estimate[0] + step_deg, estimate[1], altitude_m, points, times) - residual) / step_deg,
            (_range_differences(estimate[0], estimate[1] + step_deg, altitude_m, points, times) - residual) / step_deg,
        ])
        update, *_ = np.linalg.lstsq(jacobian, -residual, rcond=None)
        estimate += update
        if np.max(np.abs(update)) < converged_deg:
            break
    lat, lon = float(estimate[0]), float(estimate[1])
    if not (np.isfinite(lat) and np.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon
