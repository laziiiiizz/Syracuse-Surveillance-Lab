"""Plant faults in real KSYR tracks and check the jump check finds exactly them.

    uv run python scripts/planted_fault.py data/state_vectors_ksyr_20261114T15.csv
"""

import random
import sys

import pandas as pd

from surveillance_lab.integrity.kinematics import implausible_jumps

METERS_PER_DEGREE_LAT = 111_195
PLANT_DISTANCES_M = [500, 1_000, 2_000, 5_000]

cache = sys.argv[1] if len(sys.argv) > 1 else "data/state_vectors_ksyr_20261114T15.csv"
frame = pd.read_csv(cache)
reports = frame.dropna(subset=["lat", "lon", "lastposupdate"]).drop_duplicates(subset=["icao24", "lastposupdate"])
tracks = {
    icao24: sorted(zip(group["lastposupdate"], group["lat"], group["lon"]))
    for icao24, group in reports.groupby("icao24")
    if len(group) >= 30
}

rng = random.Random(7)
print(f"{len(tracks)} real tracks with 30+ reports\n")
print("distance   planted  found  missed  extra")
for distance in PLANT_DISTANCES_M:
    found = missed = extra = 0
    for track in tracks.values():
        index = rng.randrange(5, len(track) - 5)
        time, lat, lon = track[index]
        faulty = list(track)
        faulty[index] = (time, lat + distance / METERS_PER_DEGREE_LAT, lon)

        flagged = {jump["time"] for jump in implausible_jumps(faulty)}
        baseline = {jump["time"] for jump in implausible_jumps(track)}
        new_flags = flagged - baseline
        if time in new_flags:
            found += 1
        else:
            missed += 1
        extra += len(new_flags - {time})
    print(f"{distance:6d} m   {len(tracks):7d}  {found:5d}  {missed:6d}  {extra:5d}")
