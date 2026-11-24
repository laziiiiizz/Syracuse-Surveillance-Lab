"""Plant steady faults on real tracks and compare the per-report checks with the sustained checks.

    uv run python scripts/planted_steady.py 2026-11-14T15

Steady faults stay inside the per-report allowance at every step and only show over a longer time.
Each of the first 20 tracks with 120+ fresh airborne reports gets, from its 31st report for 30 s:

- an extra climb at a fixed rate (altitude), then holds the gained height;
- an extra speed along its own direction of travel (position), then holds the gained distance.

A check counts as catching the fault if it flags any report within the 30 s or the 10 s after.
"""

import sys
from pathlib import Path

import pandas as pd

from surveillance_lab.integrity.altitude import implausible_climbs, sustained_climbs
from surveillance_lab.integrity.drift import bearing_deg
from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.integrity.kinematics import (
    implausible_jumps,
    moved,
    sustained_jumps,
)

DATA = Path(__file__).resolve().parent.parent / "data"
TRACKS = 20
FAULT_S = 30.0
CLIMB_RATES_MPS = (70.0, 80.0, 100.0)
EXTRA_SPEEDS_MPS = (200.0, 300.0, 450.0)


def tracks(hour: str) -> list[list[tuple[float, float, float, float]]]:
    """(time, baro altitude, lat, lon) per report, for the first TRACKS long tracks."""
    frame = pd.read_csv(DATA / f"coverage_ksyr_{hour.replace('-', '')}.csv")
    frame = frame[(frame["onground"] == False) & frame["baroaltitude"].notna() & frame["lat"].notna()]
    fresh = [is_fresh(t, c, p) for t, c, p in zip(frame["time"], frame["lastcontact"], frame["lastposupdate"])]
    frame = frame[fresh].drop_duplicates(subset=["icao24", "lastposupdate"])
    found = []
    for _, group in frame.groupby("icao24"):
        track = sorted(zip(group["lastposupdate"], group["baroaltitude"], group["lat"], group["lon"]))
        if len(track) >= 120:
            found.append(track)
        if len(found) == TRACKS:
            break
    return found


def flagged_after(flags: list[dict], start: float) -> bool:
    """True if any flag falls within the fault or the 10 s after it."""
    return any(start < flag["time"] <= start + FAULT_S + 10 for flag in flags)


def into_fault(time: float, start: float) -> float:
    """Seconds of fault applied at `time`: 0 before the start, at most FAULT_S."""
    return min(max(time - start, 0.0), FAULT_S)


def compare(name: str, rates, plant, per_report, sustained, real) -> None:
    for rate in rates:
        caught = {"per-report": 0, "sustained": 0, "either": 0}
        for track in real:
            start = track[30][0]
            planted = plant(track, start, rate)
            by_step = flagged_after(per_report(planted), start)
            by_window = flagged_after(sustained(planted), start)
            caught["per-report"] += by_step
            caught["sustained"] += by_window
            caught["either"] += by_step or by_window
        print(f"{name} {rate:4.0f} m/s for {FAULT_S:.0f} s: per-report check {caught['per-report']}/{len(real)}, "
              f"sustained check {caught['sustained']}/{len(real)}, either {caught['either']}/{len(real)}")


def climb(track, start, rate):
    return [(t, h + rate * into_fault(t, start)) for t, h, _, _ in track]


def drift(track, start, rate):
    # Direction of travel just before the fault, so the extra speed adds to the real speed.
    heading = bearing_deg(*track[29][2:], *track[30][2:])
    return [(t, *moved(lat, lon, rate * into_fault(t, start), heading)) for t, _, lat, lon in track]


def main(hour: str) -> None:
    real = tracks(hour)
    print(f"{hour}: {len(real)} tracks")
    compare("extra climb", CLIMB_RATES_MPS, climb, implausible_climbs, sustained_climbs, real)
    compare("extra speed", EXTRA_SPEEDS_MPS, drift, implausible_jumps, sustained_jumps, real)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-14T15")
