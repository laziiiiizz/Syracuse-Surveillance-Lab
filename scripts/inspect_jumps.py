"""Time gap and distance behind each flagged jump in a cached hour (no new download)."""

import sys
from itertools import pairwise

import pandas as pd

from surveillance_lab.integrity.kinematics import distance_m

cache = sys.argv[1] if len(sys.argv) > 1 else "data/state_vectors_ksyr_20261114T15.csv"
aircraft = ["a6eec9", "a88ae4", "c0131d", "c060c6"]

frame = pd.read_csv(cache)
reports = frame.dropna(subset=["lat", "lon", "lastposupdate"]).drop_duplicates(subset=["icao24", "lastposupdate"])

for icao24 in aircraft:
    track = reports[reports["icao24"] == icao24].sort_values("lastposupdate")
    rows = list(zip(track["lastposupdate"], track["lat"], track["lon"]))
    for (t0, la0, lo0), (t1, la1, lo1) in pairwise(rows):
        gap = t1 - t0
        meters = distance_m(la0, lo0, la1, lo1)
        if gap > 0 and meters / gap > 400:
            print(f"{icao24}  gap {gap:7.3f} s  distance {meters:7.1f} m  speed {meters / gap:6.0f} m/s")
    gaps = track["lastposupdate"].diff().dropna()
    print(f"{icao24}  report gaps: median {gaps.median():.3f} s, smallest {gaps.min():.3f} s\n")
