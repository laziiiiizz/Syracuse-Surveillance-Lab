"""Which LocaRDS sensors share a clock? Compare measured time differences with geometry.

For a reception heard by sensors i and j with a known aircraft position:
    error = c * (t_i - t_j) - (range_i - range_j)
Sensors on a common, synchronized clock give errors of tens of metres; others give huge errors.

    uv run python scripts/inspect_locards.py 200000
"""

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
rows = int(sys.argv[1]) if len(sys.argv) > 1 else 200_000

sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
points = {serial: np.array(ecef(r.latitude, r.longitude, r.height)) for serial, r in sensors.iterrows()}
good = set(sensors.index[sensors["good"] == True])  # noqa: E712
print(f"sensors {len(sensors)}, good=TRUE {len(good)}, types:\n{sensors['type'].value_counts().head(6).to_string()}\n")

data = pd.read_csv(SET / "set_5.csv", nrows=rows).dropna(subset=["latitude", "longitude", "geoAltitude"])
print(f"rows read {rows}, with true position {len(data)}")

errors = {"both good": [], "one good": [], "neither": []}
for row in data.itertuples():
    aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
    for (s1, t1, _), (s2, t2, _) in itertools.combinations(json.loads(row.measurements), 2):
        if s1 not in points or s2 not in points:
            continue
        geometric = np.linalg.norm(aircraft - points[s1]) - np.linalg.norm(aircraft - points[s2])
        error = SPEED_OF_LIGHT * (t1 - t2) * 1e-9 - geometric
        key = "both good" if s1 in good and s2 in good else "one good" if s1 in good or s2 in good else "neither"
        errors[key].append(abs(error))

for key, values in errors.items():
    if values:
        v = np.array(values)
        print(f"{key:10} pairs {len(v):7d}  median |error| {np.median(v):14.0f} m  under 300 m {np.mean(v < 300):6.1%}")
