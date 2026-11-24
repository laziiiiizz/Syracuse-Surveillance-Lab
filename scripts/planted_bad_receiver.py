"""Can leave-one-out name a bad receiver on real LocaRDS fixes?

    uv run python scripts/planted_bad_receiver.py 400000 5000

Arguments: rows to read, fixes to test (each needs 5+ screened receivers).
Calibration half: sensor clock offsets and sensor screening (as in verify_claims_locards.py).
Evaluation half: first the real timestamps (which sensors get named, and how often), then the same
fixes with one random receiver made late by 1, 3 or 10 microseconds. The solver starts at the mean
receiver position, never at the true one.
"""

import itertools
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.mlat.bad_receiver import MIN_RECEIVERS, find_bad_receiver
from surveillance_lab.mlat.calibration import sensor_offsets
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
MAX_SENSOR_ERROR_M = 300.0
DELAYS_S = (1e-6, 3e-6, 10e-6)
rows = int(sys.argv[1]) if len(sys.argv) > 1 else 400_000
max_fixes = int(sys.argv[2]) if len(sys.argv) > 2 else 5_000

sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
good = sensors[sensors["good"] == True]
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

rng = random.Random(7)
named_real = Counter()
real_fixes = 0
planted = defaultdict(Counter)  # delay -> right / wrong / none
for row in evaluation.itertuples():
    if real_fixes >= max_fixes:
        break
    synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in usable]
    if len(synced) < MIN_RECEIVERS:
        continue
    serials = [s for s, _ in synced]
    receivers = [positions[s] for s in serials]
    times = [t * 1e-9 - offsets[s] / SPEED_OF_LIGHT for s, t in synced]
    start = (float(np.mean([r[0] for r in receivers])), float(np.mean([r[1] for r in receivers])))
    real_fixes += 1
    named = find_bad_receiver(receivers, times, row.geoAltitude, start)
    if named is not None:
        named_real[serials[named]] += 1
    for delay in DELAYS_S:
        victim = rng.randrange(len(receivers))
        late = list(times)
        late[victim] += delay
        named = find_bad_receiver(receivers, late, row.geoAltitude, start)
        planted[delay]["right" if named == victim else "none" if named is None else "wrong"] += 1

print(f"usable sensors {len(usable)}, fixes with {MIN_RECEIVERS}+ screened receivers: {real_fixes}")
print(f"\nreal timestamps: a receiver named in {sum(named_real.values())} fixes "
      f"({sum(named_real.values()) / max(real_fixes, 1):.1%}); most named sensors:")
for serial, times_named in named_real.most_common(8):
    print(f"  sensor {serial}: {times_named}")
print("\none receiver made late on purpose:")
print("delay     named right   named wrong   none")
for delay in DELAYS_S:
    tally = planted[delay]
    total = max(sum(tally.values()), 1)
    print(f"{delay * 1e6:4.0f} us  {tally['right']:6d} ({tally['right'] / total:5.1%})"
          f"  {tally['wrong']:5d} ({tally['wrong'] / total:5.1%})  {tally['none']:5d} ({tally['none'] / total:5.1%})")
