"""Receiver footprints: where each receiver has heard aircraft before.

A report heard only by receivers that never covered its cell is suspicious: either the claimed
position is wrong or a receiver is misbehaving (idea: Darabseh et al., docs/REFERENCES.md).
"""

import math

CELL_DEG = 0.1
BAND_M = 2_000.0
MIN_HISTORY = 50
MIN_CELL_REPORTS = 5


def cell_of(lat: float, lon: float, altitude_m: float) -> tuple[int, int, int]:
    """Grid cell (latitude index, longitude index, altitude band index) that holds a position."""
    return (
        math.floor(lat / CELL_DEG),
        math.floor(lon / CELL_DEG),
        math.floor(altitude_m / BAND_M),
    )


def learn_footprints(reports) -> dict[int, dict]:
    """Footprint per receiver from (lat, lon, altitude, serials) reports."""
    footprints: dict[int, dict] = {}
    for lat, lon, altitude, serials in reports:
        cell = cell_of(lat, lon, altitude)
        for serial in serials:
            entry = footprints.setdefault(serial, {"cells": {}, "reports": 0})
            entry["cells"][cell] = entry["cells"].get(cell, 0) + 1
            entry["reports"] += 1
    return footprints


def _knows_nearby(entry: dict, cell: tuple[int, int, int], margin_cells: int) -> bool:
    """True if the receiver has heard any cell within `margin_cells` of `cell` in the same band."""
    lat_cell, lon_cell, band = cell
    steps = range(-margin_cells, margin_cells + 1)
    return any((lat_cell + d_lat, lon_cell + d_lon, band) in entry["cells"] for d_lat in steps for d_lon in steps)


def outside_footprint(report, footprints: dict[int, dict], min_receivers: int = 1, margin_cells: int = 0) -> bool | None:
    """True if no experienced receiver of `report` ever heard its cell.

    With margin_cells, a receiver also counts if it heard a cell that many cells away in the same
    altitude band: range edges move from hour to hour.
    None when there is no evidence: no experienced receiver, or fewer than MIN_CELL_REPORTS
    training reports in the cell from all receivers together (thin or no traffic there).
    """
    lat, lon, altitude, serials = report
    cell = cell_of(lat, lon, altitude)
    experienced = [footprints[s] for s in serials if s in footprints and footprints[s]["reports"] >= MIN_HISTORY]
    if len(experienced) < max(1, min_receivers):
        return None
    if sum(entry["cells"].get(cell, 0) for entry in footprints.values()) < MIN_CELL_REPORTS:
        return None
    return not any(_knows_nearby(entry, cell, margin_cells) for entry in experienced)
