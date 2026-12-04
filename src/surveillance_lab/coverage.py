"""Receiver coverage: radio horizon and how many receivers hear each report."""

import math
import re

# 4/3 effective Earth radius; heights in metres, result in km. See docs/REFERENCES.md.
HORIZON_KM_PER_SQRT_M = 4.12


def serial_list(value) -> list[int]:
    """Receiver serials from a Trino array (list) or its saved text form ("[1, -2]" or "[1 -2]")."""
    if isinstance(value, str):
        return [int(number) for number in re.findall(r"-?\d+", value)]
    if value is None or isinstance(value, float):
        return []
    return [int(number) for number in value]


def radio_horizon_km(receiver_height_m: float, aircraft_height_m: float) -> float:
    """Line-of-sight limit between a receiver and an aircraft."""
    return HORIZON_KM_PER_SQRT_M * (math.sqrt(receiver_height_m) + math.sqrt(aircraft_height_m))


def redundancy_by_band(reports: list[tuple[float | None, int]], band_m: float = 1_000) -> dict[int, dict]:
    """Share of reports heard by 1+, 2+ and 4+ receivers, per altitude band.

    `reports` holds (altitude m, number of receivers). 2+ receivers allow a cross-check,
    4+ allow an unambiguous multilateration fix (3 with a known altitude can fit two positions).
    """
    bands: dict[int, list[int]] = {}
    for altitude, receivers in reports:
        if not isinstance(altitude, (int, float)) or math.isnan(altitude):
            continue
        band = int(altitude // band_m)
        bands.setdefault(band, []).append(receivers)

    result = {}
    for band, counts in sorted(bands.items()):
        total = len(counts)
        result[band] = {
            "band_m": int(band * band_m),
            "reports": total,
            "heard": sum(c >= 1 for c in counts) / total,
            "two_plus": sum(c >= 2 for c in counts) / total,
            "four_plus": sum(c >= 4 for c in counts) / total,
        }
    return result
