"""Slow GNSS drift: a spoofed position that leaves the true track at a small angle.

A spoofer that wants to stay unnoticed does not jump the aircraft; it bends the reported track a few
degrees and lets the error grow. Both tracks keep the same speed, so after t seconds the reported
position is a chord of length 2 v t sin(turn / 2) away from the true one. Used to plant drift on
real tracks and measure how long the receive-time check needs to catch it.
"""

import math

from surveillance_lab.integrity.kinematics import moved


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Initial great-circle bearing from point 1 to point 2, 0-360 degrees from north."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlam = math.radians(lon2 - lon1)
    x = math.sin(dlam) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlam)
    return math.degrees(math.atan2(x, y)) % 360


def drift_offset_m(speed_m_s: float, turn_deg: float, elapsed_s: float) -> float:
    """Distance between the true and the turned track after `elapsed_s` seconds."""
    return 2 * speed_m_s * elapsed_s * math.sin(math.radians(turn_deg) / 2)


def drifted(lat: float, lon: float, heading_deg: float, speed_m_s: float, turn_deg: float,
            elapsed_s: float) -> tuple[float, float]:
    """The spoofed position for a true position (lat, lon) `elapsed_s` seconds into the drift.

    The gap between two equal-speed tracks points at heading + turn / 2 + 90 degrees.
    """
    offset = drift_offset_m(speed_m_s, turn_deg, elapsed_s)
    if offset == 0:
        return lat, lon
    return moved(lat, lon, offset, heading_deg + turn_deg / 2 + 90)
