"""Per synchronized sensor: median time-difference error against the other synchronized sensors."""

import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
rows = int(sys.argv[1]) if len(sys.argv) > 1 else 200_000

sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
good = sensors[sensors["good"] == True]  # noqa: E712
points = {serial: np.array(ecef(r.latitude, r.longitude, r.height)) for serial, r in good.iterrows()}

errors = defaultdict(list)
for row in pd.read_csv(SET / "set_5.csv", nrows=rows).dropna(subset=["latitude", "longitude", "geoAltitude"]).itertuples():
    aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
    synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in points]
    for (s1, t1), (s2, t2) in itertools.combinations(synced, 2):
        geometric = np.linalg.norm(aircraft - points[s1]) - np.linalg.norm(aircraft - points[s2])
        error = abs(SPEED_OF_LIGHT * (t1 - t2) * 1e-9 - geometric)
        errors[s1].append(error)
        errors[s2].append(error)

table = pd.DataFrame(
    [(s, len(v), np.median(v), np.mean(np.array(v) < 300)) for s, v in errors.items()],
    columns=["serial", "pairs", "median_error_m", "share_under_300m"],
).sort_values("median_error_m")
table["type"] = table["serial"].map(sensors["type"])
print(table.round(2).to_string(index=False))
