"""Trust score for every aircraft in one cached hour, plus one planted faulty copy.

    uv run python scripts/run_trust.py 2026-11-19T20 2026-11-12T03 2026-11-14T15
    (first hour is scored; the others train the footprints; needs coverage_ksyr_* and altitude_ksyr_* caches)
"""

import sys
from pathlib import Path
from statistics import median

import pandas as pd

from surveillance_lab.coverage import serial_list
from surveillance_lab.integrity.altitude import fresh_readings, offset_outliers
from surveillance_lab.integrity.footprint import learn_footprints, outside_footprint
from surveillance_lab.integrity.kinematics import implausible_jumps
from surveillance_lab.integrity.trust import trust_score

DATA = Path(__file__).resolve().parent.parent / "data"
PLANTED_JUMPS = 5
PLANT_OFFSET_DEG = 0.05


def coverage(hour: str) -> pd.DataFrame:
    frame = pd.read_csv(DATA / f"coverage_ksyr_{hour.replace('-', '')}.csv")
    frame = frame.dropna(subset=["lat", "lon", "baroaltitude", "lastposupdate"])
    frame = frame.drop_duplicates(subset=["icao24", "lastposupdate"])
    return frame[frame["onground"] == False].assign(serials=lambda f: f["serials"].map(serial_list))  # noqa: E712


def altitude_outliers(hour: str) -> set[str]:
    frame = pd.read_csv(DATA / f"altitude_ksyr_{hour.replace('-', '')}.csv")
    air = frame[(frame["onground"] == False) & frame["baroaltitude"].notna() & frame["geoaltitude"].notna()]  # noqa: E712
    aircraft = {}
    for icao24, group in air.groupby("icao24"):
        readings = fresh_readings(list(zip(group["time"], group["baroaltitude"], group["geoaltitude"])))
        if len(readings) >= 20:
            aircraft[icao24] = (median(b for _, b, _ in readings), median(g - b for _, b, g in readings))
    return {row["icao24"] for row in offset_outliers(aircraft)}


def score(group: pd.DataFrame, footprints, altitude_flagged: bool) -> dict:
    track = list(zip(group["lastposupdate"], group["lat"], group["lon"]))
    verdicts = [outside_footprint(r, footprints) for r in zip(group["lat"], group["lon"], group["baroaltitude"], group["serials"])]
    judged = [v for v in verdicts if v is not None]
    jumps = len(implausible_jumps(track))
    value = trust_score(len(track), jumps, sum(judged), len(judged), altitude_flagged)
    return {"reports": len(track), "jumps": jumps, "outside": sum(judged), "judged": len(judged), "score": value}


test_hour, *train_hours = sys.argv[1:]
footprints = learn_footprints(
    row for hour in train_hours for row in zip(*(coverage(hour)[c] for c in ["lat", "lon", "baroaltitude", "serials"]))
)
test = coverage(test_hour)
flagged_altitude = altitude_outliers(test_hour)

results = {icao24: score(group, footprints, icao24 in flagged_altitude) for icao24, group in test.groupby("icao24")}

longest = max(results, key=lambda k: results[k]["reports"])
planted = test[test["icao24"] == longest].sort_values("lastposupdate").copy()
positions = planted.index[10 : 10 + PLANTED_JUMPS * 20 : 20]
planted.loc[positions, "lat"] += PLANT_OFFSET_DEG
results[f"{longest}-PLANTED"] = score(planted, footprints, False)

table = pd.DataFrame(results).T.sort_values("score")
scores = table["score"].dropna().astype(float)
print(f"hour {test_hour}, aircraft {len(results) - 1} (+1 planted copy of {longest})")
print(f"scores: 100 for {(scores == 100).sum()}, below 90 for {(scores < 90).sum()}, lowest {scores.min():.1f}")
print(table.head(6).to_string())
