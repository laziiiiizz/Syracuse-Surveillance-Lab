"""Encode real LocaRDS positions as ASTERIX CAT020 MLAT reports, decode them again, and measure
what the format loses.

    uv run python scripts/cat020_roundtrip.py 200000

By default this checks the format only: the positions are LocaRDS reference positions, the time is
the dataset's time at server, and the address is the dataset's aircraft number.

    uv run python scripts/cat020_roundtrip.py 1200000 --fixes

sends real MLAT fixes instead: sensor clocks are calibrated on the first half of the rows
(mlat.locards, as in AR-002), and each message of the second half heard by 4+ usable sensors is
solved with mlat.solver.locate at its reported altitude.
SAC/SIC 0/0 marks a local test source (real codes are allocated by EUROCONTROL).
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance_lab.asterix.cat020 import decode_block, encode_block
from surveillance_lab.integrity.kinematics import distance_m
from surveillance_lab.mlat.locards import calibrate, synced_times
from surveillance_lab.mlat.solver import ecef, locate

SET = Path(__file__).resolve().parent.parent / "data" / "locards" / "subset_5"
RECORDS_PER_BLOCK = 50

rows = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200_000
if "--fixes" in sys.argv:
    data = pd.read_csv(SET / "set_5.csv", nrows=rows).dropna(subset=["latitude", "longitude", "geoAltitude"])
    sensors = pd.read_csv(SET / "set_5_sensors.csv").set_index("serial")
    good = sensors[sensors["good"] == True]
    positions = {serial: (r.latitude, r.longitude, r.height) for serial, r in good.iterrows()}
    points = {serial: np.array(ecef(*p)) for serial, p in positions.items()}
    calibration, evaluation = data.iloc[: len(data) // 2], data.iloc[len(data) // 2 :]
    offsets, usable = calibrate(calibration, points)
    fixes, errors = [], []
    for row in evaluation.itertuples():
        heard = synced_times(json.loads(row.measurements), offsets, usable)
        if len(heard) < 4:
            continue
        receivers = [positions[s] for s, _ in heard]
        start = (float(np.mean([r[0] for r in receivers])), float(np.mean([r[1] for r in receivers])))
        fix = locate(receivers, [t for _, t in heard], row.geoAltitude, start)
        if fix is None:
            continue
        errors.append(distance_m(*fix, row.latitude, row.longitude))
        fixes.append({"sac": 0, "sic": 0, "time_of_day": row.timeAtServer, "lat": fix[0], "lon": fix[1],
                      "address": int(row.aircraft) & 0xFFFFFF})
    print(f"usable sensors {len(usable)}; MLAT fixes from 4+ receivers: {len(fixes)}, "
          f"distance to the ADS-B position median {np.median(errors):.0f} m, p90 {np.percentile(errors, 90):.0f} m")
else:
    columns = ["timeAtServer", "aircraft", "latitude", "longitude"]
    data = pd.read_csv(SET / "set_5.csv", nrows=rows, usecols=columns).dropna()
    fixes = [
        {"sac": 0, "sic": 0, "time_of_day": t, "lat": lat, "lon": lon, "address": int(a) & 0xFFFFFF}
        for t, a, lat, lon in zip(data["timeAtServer"], data["aircraft"], data["latitude"], data["longitude"])
    ]

octets, decoded = 0, []
for start in range(0, len(fixes), RECORDS_PER_BLOCK):
    block = encode_block(fixes[start : start + RECORDS_PER_BLOCK])
    octets += len(block)
    decoded += decode_block(block)

position_error = max(distance_m(f["lat"], f["lon"], d["lat"], d["lon"]) for f, d in zip(fixes, decoded))
time_error = max(abs((f["time_of_day"] % 86_400) - d["time_of_day"]) for f, d in zip(fixes, decoded))
addresses = all(f["address"] == d["address"] for f, d in zip(fixes, decoded))
print(f"reports {len(fixes)}, octets {octets} ({octets / len(fixes):.1f} per report)")
print(f"max position error {position_error:.2f} m, max time error {time_error * 1000:.2f} ms, addresses kept {addresses}")
