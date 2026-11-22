"""Do claimed ADS-B positions fit the receive times? Real LocaRDS rows, then the same rows with
the claimed position moved a fixed distance in a random direction.

    uv run python scripts/verify_claims_locards.py 200000

Calibration half: sensor clock offsets and sensor screening (as in run_locards_mlat.py).
Evaluation half: the check.
"""

import itertools
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.integrity.kinematics import moved
from surveillance_lab.mlat.calibration import sensor_offsets
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef, residual_rms_m
from surveillance_lab.mlat.verification import claim_fits_times, repair_whole_seconds

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
MAX_SENSOR_ERROR_M = 300.0
OFFSETS_KM = (1, 5, 25, 100, 200)
LIMITS_M = (300, 500, 700, 1_000, 1_500)
rows = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200_000
REPAIR = "--repair" in sys.argv

sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
good = sensors[sensors["good"] == True]  # noqa: E712
positions = {serial: (r.latitude, r.longitude, r.height) for serial, r in good.iterrows()}
points = {serial: np.array(ecef(*p)) for serial, p in positions.items()}

data = pd.read_csv(SET / "set_5.csv", nrows=rows).dropna(subset=["latitude", "longitude", "geoAltitude"])
calibration, evaluation = data.iloc[: len(data) // 2], data.iloc[len(data) // 2 :]

pairs = []
for row in calibration.itertuples():
    aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
    synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in points]
    for (s1, t1), (s2, t2) in itertools.combinations(synced, 2):
        geometric = np.linalg.norm(aircraft - points[s1]) - np.linalg.norm(aircraft - points[s2])
        pairs.append((s1, s2, SPEED_OF_LIGHT * (t1 - t2) * 1e-9 - geometric))

counts = defaultdict(int)
for s1, s2, _ in pairs:
    counts[s1] += 1
    counts[s2] += 1
offsets = sensor_offsets(pairs, anchor=max(counts, key=counts.get))
residuals = defaultdict(list)
for s1, s2, error in pairs:
    if s1 in offsets and s2 in offsets:
        residual = abs(error - (offsets[s1] - offsets[s2]))
        residuals[s1].append(residual)
        residuals[s2].append(residual)
usable = {s for s, v in residuals.items() if np.median(v) <= MAX_SENSOR_ERROR_M}

rng = random.Random(11)
results = defaultdict(lambda: [0, 0])
residuals_by_claim = defaultdict(list)
for row in evaluation.itertuples():
    synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in usable]
    if len(synced) < 3:
        continue
    receivers = [positions[s] for s, _ in synced]
    times = [t * 1e-9 - offsets[s] / SPEED_OF_LIGHT for s, t in synced]
    group = "3" if len(synced) == 3 else "4" if len(synced) == 4 else "5+"
    claims = {"real": (row.latitude, row.longitude)}
    for offset in OFFSETS_KM:
        claims[f"{offset} km"] = moved(row.latitude, row.longitude, offset * 1000, rng.uniform(0, 360))
    for name, claim in claims.items():
        tally = results[(name, group)]
        claim_times = repair_whole_seconds(claim, receivers, times, row.geoAltitude) if REPAIR else times
        tally[0] += claim_fits_times(claim, receivers, claim_times, row.geoAltitude) is False
        tally[1] += 1
        residuals_by_claim[name].append(residual_rms_m(claim, receivers, claim_times, row.geoAltitude))

print(f"usable sensors {len(usable)}, evaluation rows {len(evaluation)}")
for name in ["real"] + [f"{o} km" for o in OFFSETS_KM]:
    line = f"{name:7s}"
    for group in ("3", "4", "5+"):
        flagged, total = results[(name, group)]
        line += f" | {group:2s} rx flagged {flagged:5d}/{total:5d} ({flagged / max(total, 1):6.1%})"
    print(line)

print("\nlimit sweep, all receiver counts (share flagged):")
print("limit m  real    1 km    5 km   25 km")
for limit in LIMITS_M:
    shares = [np.mean(np.array(residuals_by_claim[name]) > limit) for name in ("real", "1 km", "5 km", "25 km")]
    print(f"{limit:7d}  " + "  ".join(f"{share:6.2%}" for share in shares))
