"""Slow GNSS drift planted on real LocaRDS tracks: how soon does the receive-time check see it?

    uv run python scripts/planted_drift.py 1200000 300

Arguments: rows to read (about 1,000 rows per second of traffic), tracks to test.
Calibration half: sensor clock offsets and sensor screening (as in verify_claims_locards.py).
Evaluation half: each track's claimed position is bent off its true course by 5, 10 or 20 degrees
from its first evaluation report on, at the aircraft's own speed. Every report is checked on its
own first, so the first table shows the per-report catch rate as the drift grows. The second table
turns the same verdicts into track alarms (N misfits in a row) and adds a plain 5 km jump.
"""

import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.integrity.drift import bearing_deg, drift_offset_m, drifted
from surveillance_lab.integrity.kinematics import distance_m, moved
from surveillance_lab.integrity.persistence import first_alarm
from surveillance_lab.mlat.calibration import sensor_offsets
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef
from surveillance_lab.mlat.verification import claim_fits_times

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
MAX_SENSOR_ERROR_M = 300.0
TURNS_DEG = (0, 5, 10, 20)
JUMP_M = 5_000
MISFITS_IN_A_ROW = (1, 2, 3, 5, 10, 15)
ELAPSED_BINS_S = ((0, 10), (10, 30), (30, 60), (60, 120), (120, 600))
HEADING_BASELINE_S = 5.0
MIN_TRACK_S = 60.0
rows = int(sys.argv[1]) if len(sys.argv) > 1 else 1_200_000
max_tracks = int(sys.argv[2]) if len(sys.argv) > 2 else 300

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


def course(track: pd.DataFrame, i: int) -> tuple[float, float] | None:
    """Heading and ground speed at report i, from the true positions about 5 s away."""
    times = track["timeAtServer"].to_numpy()
    later = np.searchsorted(times, times[i] + HEADING_BASELINE_S)
    j = later if later < len(times) else np.searchsorted(times, times[i] - HEADING_BASELINE_S, side="right") - 1
    if j < 0 or j == i:
        return None
    a, b = (i, j) if j > i else (j, i)
    lat1, lon1, lat2, lon2 = track["latitude"].iat[a], track["longitude"].iat[a], track["latitude"].iat[b], track["longitude"].iat[b]
    gap = times[b] - times[a]
    if gap <= 0:
        return None
    return bearing_deg(lat1, lon1, lat2, lon2), distance_m(lat1, lon1, lat2, lon2) / gap


tracks = [t.sort_values("timeAtServer") for _, t in evaluation.groupby("aircraft")]
tracks = [t for t in tracks if t["timeAtServer"].iat[-1] - t["timeAtServer"].iat[0] >= MIN_TRACK_S]
tracks = sorted(tracks, key=len, reverse=True)[:max_tracks]

flagged = defaultdict(lambda: [0, 0])  # (turn, bin) -> [flagged, checked]
offset_seen = defaultdict(list)  # (turn, bin) -> offsets in metres
verdicts = defaultdict(lambda: ([], []))  # (claim kind, track number) -> (times, misfits)
speeds = []
for number, track in enumerate(tracks):
    start = track["timeAtServer"].iat[0]
    for i, row in enumerate(track.itertuples()):
        synced = [(s, t) for s, t, _ in json.loads(row.measurements) if s in usable]
        if len(synced) < 3:
            continue
        found = course(track, i)
        if found is None:
            continue
        heading, speed = found
        speeds.append(speed)
        elapsed = row.timeAtServer - start
        window = next((b for b in ELAPSED_BINS_S if b[0] <= elapsed < b[1]), None)
        if window is None:
            continue
        receivers = [positions[s] for s, _ in synced]
        times = [t * 1e-9 - offsets[s] / SPEED_OF_LIGHT for s, t in synced]
        for turn in TURNS_DEG:
            claim = drifted(row.latitude, row.longitude, heading, speed, turn, elapsed)
            verdict = claim_fits_times(claim, receivers, times, row.geoAltitude)
            tally = flagged[(turn, window)]
            tally[0] += verdict is False
            tally[1] += 1
            offset_seen[(turn, window)].append(drift_offset_m(speed, turn, elapsed))
            verdicts[(f"{turn} deg", number)][0].append(elapsed)
            verdicts[(f"{turn} deg", number)][1].append(verdict is False if verdict is not None else None)
        jumped = moved(row.latitude, row.longitude, JUMP_M, heading + 90)
        verdict = claim_fits_times(jumped, receivers, times, row.geoAltitude)
        verdicts[("5 km jump", number)][0].append(elapsed)
        verdicts[("5 km jump", number)][1].append(verdict is False if verdict is not None else None)

print(f"usable sensors {len(usable)}, tracks {len(tracks)}, median speed {np.median(speeds):.0f} m/s")
print("\nshare of reports flagged, by time since the drift started (turn 0 = real, unmoved claims)")
header = "turn    " + "".join(f"{f'{lo}-{hi} s':>22s}" for lo, hi in ELAPSED_BINS_S)
print(header)
for turn in TURNS_DEG:
    line = f"{turn:3d} deg "
    for window in ELAPSED_BINS_S:
        hit, total = flagged[(turn, window)]
        median_offset = np.median(offset_seen[(turn, window)]) if offset_seen[(turn, window)] else 0
        line += f"  {hit / max(total, 1):6.1%} ({total:5d}) {median_offset:5.0f}m"
    print(line)

for turn in TURNS_DEG[1:]:
    hit = sum(flagged[(turn, w)][0] for w in ELAPSED_BINS_S)
    total = sum(flagged[(turn, w)][1] for w in ELAPSED_BINS_S)
    print(f"{turn:3d} deg, whole drift: {hit}/{total} reports flagged ({hit / max(total, 1):.1%})")

# A track heard only by unscreened sensors never gets a verdict: it is unknown, not missed.
checked = [n for n in range(len(tracks)) if verdicts[("0 deg", n)][0]]
print(f"\ntracks with at least one verdict: {len(checked)} of {len(tracks)} (the rest cannot be checked)")
print("track alarms: N misfits in a row (0 deg = real tracks, so any alarm there is false)")
print("kind        N   tracks alarmed   median / 90th pct seconds to alarm")
for kind in [f"{turn} deg" for turn in TURNS_DEG] + ["5 km jump"]:
    for needed in MISFITS_IN_A_ROW:
        delays = [first_alarm(*verdicts[(kind, number)], needed=needed) for number in checked]
        alarmed = [delay for delay in delays if delay is not None]
        timing = f"{np.median(alarmed):6.1f} / {np.percentile(alarmed, 90):6.1f}" if alarmed else "     -"
        print(f"{kind:10s} {needed:2d}   {len(alarmed):3d}/{len(checked)} ({len(alarmed) / len(checked):6.1%})   {timing}")
