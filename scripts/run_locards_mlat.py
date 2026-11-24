"""MLAT on real LocaRDS receptions, with a calibration / evaluation split.

Calibration half: pair errors against ADS-B truth -> per-sensor clock offsets (optional) and
per-sensor median error; sensors above MAX_SENSOR_ERROR_M are excluded. Evaluation half: solve
from the remaining synchronized sensors and compare with the ADS-B position.

    uv run python scripts/run_locards_mlat.py 200000 [--no-tracking]

3-receiver fixes are accepted only when the aircraft's last 4+ receiver fix shows they are
reachable (mlat/tracking.py); --no-tracking accepts them on the horizon check alone; --chain
lets accepted 3-receiver fixes extend the track as well.
"""

import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.integrity.kinematics import distance_m
from surveillance_lab.mlat.ambiguity import unambiguous_fix
from surveillance_lab.mlat.calibration import sensor_offsets
from surveillance_lab.mlat.geometry import hdop
from surveillance_lab.mlat.solver import (
    SPEED_OF_LIGHT,
    ecef,
    locate,
    residual_rms_m,
    within_horizon,
)
from surveillance_lab.mlat.tracking import MAX_TRACK_AGE_S, reachable

RANGE_NOISE_M = 50.0

MAX_RESIDUAL_M = 300.0

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
MAX_SENSOR_ERROR_M = 300.0
rows = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200_000
TRACKING = "--no-tracking" not in sys.argv
CHAIN = "--chain" in sys.argv
AMBIGUITY = "--ambiguity" in sys.argv

sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
good = sensors[sensors["good"] == True]
positions = {serial: (r.latitude, r.longitude, r.height) for serial, r in good.iterrows()}
points = {serial: np.array(ecef(*p)) for serial, p in positions.items()}

data = pd.read_csv(SET / "set_5.csv", nrows=rows).dropna(subset=["latitude", "longitude", "geoAltitude"])
calibration, evaluation = data.iloc[: len(data) // 2], data.iloc[len(data) // 2 :]


def signed_pair_errors(frame):
    for row in frame.itertuples():
        aircraft = np.array(ecef(row.latitude, row.longitude, row.geoAltitude))
        synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in points]
        for (s1, t1), (s2, t2) in itertools.combinations(synced, 2):
            geometric = np.linalg.norm(aircraft - points[s1]) - np.linalg.norm(aircraft - points[s2])
            yield s1, s2, SPEED_OF_LIGHT * (t1 - t2) * 1e-9 - geometric


def evaluate(offsets: dict[int, float]) -> None:
    residuals = defaultdict(list)
    for s1, s2, error in pairs:
        if s1 in offsets and s2 in offsets:
            residual = abs(error - (offsets[s1] - offsets[s2]))
            residuals[s1].append(residual)
            residuals[s2].append(residual)
    usable = {s: positions[s] for s, v in residuals.items() if np.median(v) <= MAX_SENSOR_ERROR_M}

    errors = []
    tracks = {}
    for row in evaluation.sort_values("timeAtServer").itertuples():
        synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in usable]
        if len(synced) < 3:
            continue
        receivers = [usable[s] for s, _ in synced]
        times = [t * 1e-9 - offsets[s] / SPEED_OF_LIGHT for s, t in synced]
        last_time, last_fix = tracks.get(row.aircraft, (None, None))
        dt = row.timeAtServer - last_time if last_time is not None else np.inf
        start = (float(np.mean([r[0] for r in receivers])), float(np.mean([r[1] for r in receivers])))
        if TRACKING and len(synced) == 3 and dt <= MAX_TRACK_AGE_S:
            start = last_fix
        fix = locate(receivers, times, altitude_m=row.geoAltitude, start=start)
        if fix is None:
            continue
        if len(synced) == 3:
            verdict = reachable(fix, last_fix, dt) if TRACKING else True
            if verdict is None and AMBIGUITY:
                unique = unambiguous_fix(receivers, times, row.geoAltitude)
                verdict = unique is not None
                fix = unique or fix
            accepted = within_horizon(fix, receivers, row.geoAltitude) and verdict is True
            if accepted and CHAIN:
                tracks[row.aircraft] = (row.timeAtServer, fix)
        else:
            accepted = within_horizon(fix, receivers, row.geoAltitude) and (
                residual_rms_m(fix, receivers, times, row.geoAltitude) <= MAX_RESIDUAL_M
            )
            if accepted:
                tracks[row.aircraft] = (row.timeAtServer, fix)
        geometry = hdop((row.latitude, row.longitude, row.geoAltitude), receivers)
        errors.append((len(synced), distance_m(fix[0], fix[1], row.latitude, row.longitude), accepted, geometry))

    table = pd.DataFrame(errors, columns=["receivers", "error_m", "accepted", "hdop"])
    checked = table[table.accepted & (table.receivers >= 4) & np.isfinite(table.hdop)]
    if len(checked):
        print(f"  HDOP model, accepted 4+ receivers (n {len(checked)}): rank correlation HDOP vs error "
              f"{checked['hdop'].rank().corr(checked['error_m'].rank()):.2f}")
        bins = pd.cut(checked["hdop"], [0, 1, 2, 4, 8, np.inf])
        for interval, group in checked.groupby(bins, observed=True):
            print(f"    HDOP {interval!s:12} n {len(group):5d}  measured median {group.error_m.median():7.0f} m  "
                  f"predicted median {(group.hdop * RANGE_NOISE_M).median():7.0f} m")
    print(f"  usable sensors {len(usable)}, fixes {len(table)}, accepted {table.accepted.sum()} ({table.accepted.mean():.1%})")
    for name, part in [("accepted", table[table.accepted]), ("rejected", table[~table.accepted])]:
        for label, group in [("all", part), ("3", part[part.receivers == 3]), ("4", part[part.receivers == 4]), ("5+", part[part.receivers >= 5])]:
            if len(group):
                e = group["error_m"]
                print(f"  {name:8} {label:4} n {len(e):6d}  median {e.median():8.0f} m  p90 {e.quantile(.9):10.0f} m  under 100 m {np.mean(e < 100):6.1%}")


pairs = list(signed_pair_errors(calibration))
anchor = Counter(s for s1, s2, _ in pairs for s in (s1, s2)).most_common(1)[0][0]
offsets = sensor_offsets(pairs, anchor=anchor)
shifted = {s: round(o) for s, o in offsets.items() if abs(o) > 1_000}
print(f"calibration rows {len(calibration)}, pairs {len(pairs)}, anchor sensor {anchor}")
print(f"offsets over 1 km (m): {shifted}")

print("without offset correction:")
evaluate({s: 0.0 for s in offsets})
print("with offset correction:")
evaluate(offsets)
