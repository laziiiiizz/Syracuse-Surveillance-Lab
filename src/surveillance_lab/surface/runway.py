"""Runway occupancy: is an aircraft on the runway while another is on short final to it?

This is the core of surface safety logic (ASDE-X / ASSC style): a controller who cannot see the
runway in fog still gets told that it is not clear. Positions are turned into distance along the
centreline from the landing threshold and distance across it.

Runway ends for KAUS 18L/36R are FAA data as shown on AirNav (effective 29 October 2026). The
box sizes (2 NM final, 200 m either side, 300 m height, 30 m above the runway) are project choices,
not FAA safety-logic parameters.
"""

import math
from dataclasses import dataclass

from surveillance_lab.integrity.drift import bearing_deg
from surveillance_lab.integrity.kinematics import distance_m

ON_RUNWAY_MAX_HEIGHT_M = 30.0
EDGE_MARGIN_M = 20.0
FINAL_LENGTH_M = 3_704.0  # 2 NM
FINAL_HALF_WIDTH_M = 200.0
FINAL_MAX_HEIGHT_M = 300.0


@dataclass(frozen=True)
class Runway:
    name: str
    threshold: tuple[float, float]
    far_end: tuple[float, float]
    width_m: float
    elevation_m: float

    @property
    def heading_deg(self) -> float:
        return bearing_deg(*self.threshold, *self.far_end)

    @property
    def length_m(self) -> float:
        return distance_m(*self.threshold, *self.far_end)


# 18L end 30-12.229803N 097-39.473463W, 36R end 30-10.745462N 097-39.434600W, 9,000 x 150 ft,
# 18L end elevation 491.6 ft.
KAUS_18L = Runway("KAUS 18L", (30.2038301, -97.6578911), (30.1790910, -97.6572433), 45.7, 149.8)


def runway_position(runway: Runway, lat: float, lon: float) -> tuple[float, float]:
    """(metres along the centreline past the threshold, metres to the right of it)."""
    distance = distance_m(*runway.threshold, lat, lon)
    if distance == 0:
        return 0.0, 0.0
    angle = math.radians(bearing_deg(*runway.threshold, lat, lon) - runway.heading_deg)
    return distance * math.cos(angle), distance * math.sin(angle)


def on_runway(runway: Runway, lat: float, lon: float, height_m: float) -> bool:
    """On the paved runway, or within 30 m above it (rolling, lifting off, touching down)."""
    along, across = runway_position(runway, lat, lon)
    return (0 <= along <= runway.length_m and abs(across) <= runway.width_m / 2 + EDGE_MARGIN_M
            and height_m <= ON_RUNWAY_MAX_HEIGHT_M)


def on_short_final(runway: Runway, lat: float, lon: float, height_m: float) -> bool:
    """Lined up with the runway, within 2 NM before the threshold and below 300 m."""
    along, across = runway_position(runway, lat, lon)
    return -FINAL_LENGTH_M <= along < 0 and abs(across) <= FINAL_HALF_WIDTH_M and height_m <= FINAL_MAX_HEIGHT_M


def conflict(runway: Runway, aircraft: dict) -> tuple | None:
    """(aircraft on the runway, aircraft on short final), or None.

    `aircraft` maps a name to (lat, lon, height above the runway in metres).
    """
    occupying = [name for name, (lat, lon, height_m) in aircraft.items() if on_runway(runway, lat, lon, height_m)]
    arriving = [name for name, (lat, lon, height_m) in aircraft.items() if on_short_final(runway, lat, lon, height_m)]
    for blocker in occupying:
        for arrival in arriving:
            if arrival != blocker:
                return blocker, arrival
    return None
