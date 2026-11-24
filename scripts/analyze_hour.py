"""Every integrity check on one cached hour: a verdict per report and a grade per track.

    uv run python scripts/analyze_hour.py 2026-11-14T15 [more hours ...]

Needs the coverage_ksyr_* and altitude2_ksyr_* caches (run_coverage.py, run_altitude.py).
Writes verdicts_ksyr_<hour>.csv (one row per position report) into the data folder and prints a summary.
"""

import os
import sys
from collections import Counter
from pathlib import Path
from statistics import median

import pandas as pd

from surveillance_lab.coverage import serial_list
from surveillance_lab.integrity.altitude import (
    BAND_M,
    MIN_NEIGHBOURS,
    above_ceiling,
    fresh_readings,
    implausible_climbs,
    offset_outliers,
    sustained_climbs,
)
from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.integrity.kinematics import implausible_jumps, sustained_jumps
from surveillance_lab.integrity.verdict import (
    INVALID,
    UNKNOWN,
    VALID,
    report_verdict,
    track_grade,
)

# SURVEILLANCE_LAB_DATA points the script at another folder (the tests use a planted hour).
DATA = Path(os.environ.get("SURVEILLANCE_LAB_DATA", Path(__file__).resolve().parent.parent / "data"))


def position_reports(hour: str) -> pd.DataFrame:
    """Airborne rows, one per new position (repeated rows of the same position dropped)."""
    frame = pd.read_csv(DATA / f"coverage_ksyr_{hour.replace('-', '')}.csv")
    frame = frame.dropna(subset=["lat", "lon", "baroaltitude", "lastposupdate"])
    frame = frame[frame["onground"] == False].sort_values("time")
    frame = frame.drop_duplicates(subset=["icao24", "lastposupdate"], keep="first")
    return frame.assign(serials=lambda f: f["serials"].map(serial_list))


def altitude_agreement(hour: str) -> dict[str, bool]:
    """True / False per aircraft that had enough neighbours to judge; others are left out."""
    frame = pd.read_csv(DATA / f"altitude2_ksyr_{hour.replace('-', '')}.csv")
    air = frame[(frame["onground"] == False) & frame["baroaltitude"].notna() & frame["geoaltitude"].notna()]
    aircraft = {}
    for icao24, group in air.groupby("icao24"):
        readings = fresh_readings(list(zip(group["time"], group["baroaltitude"], group["geoaltitude"])))
        if len(readings) >= 20:
            aircraft[icao24] = (median(b for _, b, _ in readings), median(g - b for _, b, g in readings))
    outliers = {row["icao24"] for row in offset_outliers(aircraft)}
    judged = {
        icao24 for icao24, (baro, _) in aircraft.items()
        if sum(1 for other, (b, _) in aircraft.items() if other != icao24 and abs(b - baro) <= BAND_M) >= MIN_NEIGHBOURS
    }
    return {icao24: icao24 not in outliers for icao24 in judged}


def analyze(hour: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    reports = position_reports(hour)
    altitude = altitude_agreement(hour)
    report_rows, track_rows = [], []
    for icao24, track in reports.groupby("icao24"):
        fresh = [is_fresh(t, c, p) for t, c, p in zip(track["time"], track["lastcontact"], track["lastposupdate"])]
        checked = track[fresh]
        positions = list(zip(checked["lastposupdate"], checked["lat"], checked["lon"]))
        jumps = {j["time"] for j in implausible_jumps(positions) + sustained_jumps(positions)}
        altitudes = list(zip(checked["lastposupdate"], checked["baroaltitude"]))
        climbs = {c["time"] for c in implausible_climbs(altitudes) + sustained_climbs(altitudes)}
        for row, is_new in zip(track.itertuples(), fresh):
            failed = [name for name, hit in (
                ("jump", row.lastposupdate in jumps),
                ("climb", row.lastposupdate in climbs),
                ("ceiling", above_ceiling(row.baroaltitude)),
            ) if hit]
            report_rows.append({
                "icao24": icao24, "time": row.lastposupdate, "receivers": len(row.serials), "fresh": is_new,
                "failed": "+".join(failed), "verdict": report_verdict(is_new, len(row.serials), failed),
            })
        receivers = float(track["serials"].map(len).median())
        agrees = altitude.get(icao24)
        track_rows.append({
            "icao24": icao24, "reports": len(track), "median_receivers": receivers, "altitude_agrees": agrees,
            "motion_consistent": not jumps and not climbs,
            "grade": track_grade(receivers, agrees, not jumps and not climbs),
        })
    return pd.DataFrame(report_rows), pd.DataFrame(track_rows)


for hour in sys.argv[1:] or ["2026-11-14T15"]:
    verdicts, tracks = analyze(hour)
    verdicts.to_csv(DATA / f"verdicts_ksyr_{hour.replace('-', '')}.csv", index=False)
    counts = Counter(verdicts["verdict"])
    total = len(verdicts)
    print(f"\n{hour}: {total} position reports from {len(tracks)} aircraft")
    for name in (VALID, INVALID, UNKNOWN):
        print(f"  {name:8s} {counts[name]:6d} ({counts[name] / max(total, 1):6.2%})")
    unknown = verdicts[verdicts["verdict"] == UNKNOWN]
    print(f"  Unknown because stale: {int((~unknown['fresh']).sum())}, heard by one receiver: {int(unknown['fresh'].sum())}")
    for row in verdicts[verdicts["verdict"] == INVALID].itertuples():
        print(f"  Invalid: {row.icao24} at {row.time:.1f} failed {row.failed} ({row.receivers} receivers)")
    grades = Counter(tracks["grade"])
    print("  track grade (independent confirmations): " + ", ".join(f"{g}: {grades[g]}" for g in range(4)))
