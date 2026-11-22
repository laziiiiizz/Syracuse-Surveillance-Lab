"""Sensor clock jumps on LocaRDS: which sensors, how often, how long, whole seconds or not.

    uv run python scripts/clock_health_locards.py 200000

Constant offsets are calibrated on the first half (as in run_locards_mlat.py) and removed first.
"""

import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.mlat.calibration import sensor_offsets
from surveillance_lab.mlat.clock_health import WINDOW_S, bad_windows
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
rows = int(sys.argv[1]) if len(sys.argv) > 1 else 200_000

sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
good = sensors[sensors["good"] == True]  # noqa: E712
points = {serial: np.array(ecef(r.latitude, r.longitude, r.height)) for serial, r in good.iterrows()}
data = pd.read_csv(SET / "set_5.csv", nrows=rows).dropna(subset=["latitude", "longitude", "geoAltitude"])

pairs = []
for row in data.iloc[: len(data) // 2].itertuples():
    aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
    synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in points]
    for (s1, t1), (s2, t2) in itertools.combinations(synced, 2):
        geometric = np.linalg.norm(aircraft - points[s1]) - np.linalg.norm(aircraft - points[s2])
        pairs.append((s1, s2, SPEED_OF_LIGHT * (t1 - t2) * 1e-9 - geometric))
counts = defaultdict(int)
for s1, s2, _ in pairs:
    counts[s1] += 1
    counts[s2] += 1
offsets = sensor_offsets(pairs, anchor=max(counts, key=lambda s: counts[s]))

samples = defaultdict(list)
for row in data.itertuples():
    aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
    synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in offsets]
    if len(synced) < 3:
        continue
    emission = {s: t * 1e-9 - offsets[s] / SPEED_OF_LIGHT - np.linalg.norm(aircraft - points[s]) / SPEED_OF_LIGHT for s, t in synced}
    for s, value in emission.items():
        others = [v for other, v in emission.items() if other != s]
        samples[s].append((row.timeAtServer, value - float(np.median(others))))

span = data["timeAtServer"].max() - data["timeAtServer"].min()
print(f"rows {len(data)}, {span:.0f} s of data, sensors with samples {len(samples)}, window {WINDOW_S:.0f} s")
total_windows = whole = 0
for sensor, values in sorted(samples.items(), key=lambda kv: -len(bad_windows(kv[1]))):
    bad = bad_windows(values)
    if not bad:
        continue
    total_windows += len(bad)
    seconds = [d for _, d in bad if abs(d) >= 0.5 and abs(d - round(d)) < 1e-3]
    whole += len(seconds)
    longest = run = 1
    for (a, _), (b, _) in zip(bad, bad[1:]):
        run = run + 1 if b - a == WINDOW_S else 1
        longest = max(longest, run)
    shown = sorted({round(d, 3) for _, d in bad})[:5]
    print(f"  sensor {sensor}: {len(bad)} bad windows of {len({int(t // WINDOW_S) for t, _ in values})}, "
          f"whole-second {len(seconds)}, longest run {longest * WINDOW_S:.0f} s, deviations (s) {shown}")
print(f"bad windows {total_windows}, of them whole-second {whole}")
