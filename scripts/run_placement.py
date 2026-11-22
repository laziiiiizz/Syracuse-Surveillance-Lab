"""Sensor placement around KSYR: HDOP over the airfield surface and two approach paths.

Prints, per sensor count, the mean and worst HDOP, the predicted horizontal error with the range
noise measured on LocaRDS, and the timing accuracy a layout needs to reach 7.5 m (ED-117).

    uv run python scripts/run_placement.py
"""

import math

from surveillance_lab.mlat.geometry import greedy_placement, hdop
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT

ARP = (43.111, -76.106)
FIELD_M = 128.0
RUNWAY_10_END = (43.1081949, -76.1261862)
RUNWAY_15_END = (43.1212274, -76.1128335)
MEASURED_RANGE_NOISE_M = 50.0
ED117_SURFACE_M = 7.5
EARTH_M = 6_371_000.0


def destination(lat, lon, bearing_deg, meters):
    phi, lam, theta, delta = math.radians(lat), math.radians(lon), math.radians(bearing_deg), meters / EARTH_M
    phi2 = math.asin(math.sin(phi) * math.cos(delta) + math.cos(phi) * math.sin(delta) * math.cos(theta))
    lam2 = lam + math.atan2(math.sin(theta) * math.sin(delta) * math.cos(phi), math.cos(delta) - math.sin(phi) * math.sin(phi2))
    return math.degrees(phi2), math.degrees(lam2)


surface = [
    (*destination(*ARP, bearing, distance), FIELD_M + 5)
    for distance in (0, 600, 1_200, 1_800)
    for bearing in range(0, 360, 45 if distance else 360)
]
approach = [
    (*destination(*end, bearing, d), FIELD_M + d * math.tan(math.radians(3)))
    for end, bearing in ((RUNWAY_10_END, 280), (RUNWAY_15_END, 330))
    for d in (2_000, 4_000, 6_000, 8_000)
]
targets = surface + approach
candidates = [(*destination(*ARP, bearing, radius), FIELD_M + 10) for radius in (2_000, 4_000, 6_000) for bearing in range(0, 360, 45)]

print(f"targets: {len(surface)} surface + {len(approach)} approach; candidate sites: {len(candidates)}")
print("sensors  mean HDOP  worst HDOP  error @50 m noise (mean/worst)  timing for 7.5 m (worst)")
for count in range(4, 9):
    sites = greedy_placement(candidates, targets, count)
    values = [hdop(t, sites) for t in targets]
    mean, worst = sum(values) / len(values), max(values)
    needed_ns = ED117_SURFACE_M / worst / SPEED_OF_LIGHT * 1e9
    print(f"{count:7d}  {mean:9.2f}  {worst:10.2f}  {mean * MEASURED_RANGE_NOISE_M:12.0f} m / {worst * MEASURED_RANGE_NOISE_M:6.0f} m  {needed_ns:14.1f} ns")
