import json
import random

import numpy as np
import pandas as pd
import pytest

from surveillance_lab.mlat.locards import calibrate, synced_times
from surveillance_lab.mlat.solver import SPEED_OF_LIGHT, ecef

SENSORS = {1: (43.00, -76.30, 150.0), 2: (43.30, -76.00, 200.0), 3: (42.90, -75.80, 120.0),
           4: (43.20, -75.60, 300.0), 5: (42.80, -76.10, 180.0)}
POINTS = {s: np.array(ecef(*p)) for s, p in SENSORS.items()}
# Clock offsets in metres (offset / c seconds); sensor 5 also has 2 km of timing noise.
OFFSETS_M = {1: 0.0, 2: 1_500.0, 3: -800.0, 4: 40.0, 5: 0.0}


def receptions(n=300, seed=4):
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        lat, lon, alt = 43.0 + rng.uniform(-0.3, 0.3), -76.0 + rng.uniform(-0.3, 0.3), rng.uniform(3_000, 11_000)
        aircraft = np.array(ecef(lat, lon, alt))
        measured = []
        for s, point in POINTS.items():
            metres = np.linalg.norm(aircraft - point) + OFFSETS_M[s] + (rng.gauss(0, 2_000) if s == 5 else 0.0)
            measured.append([s, 50e9 + metres / SPEED_OF_LIGHT * 1e9, 0])
        rows.append({"latitude": lat, "longitude": lon, "geoAltitude": alt, "measurements": json.dumps(measured)})
    return pd.DataFrame(rows)


def test_clock_offsets_are_recovered_relative_to_the_busiest_sensor():
    offsets, usable = calibrate(receptions(), POINTS)
    anchor = next(s for s, o in offsets.items() if o == 0.0)
    for s in (1, 2, 3, 4):
        assert offsets[s] - offsets[anchor] == pytest.approx(OFFSETS_M[s] - OFFSETS_M[anchor], abs=1.0)
    assert {1, 2, 3, 4} <= usable


def test_sensor_with_bad_timing_is_screened_out():
    _, usable = calibrate(receptions(), POINTS)
    assert 5 not in usable


def test_synced_times_remove_the_offset_and_keep_only_usable_sensors():
    offsets, usable = calibrate(receptions(), POINTS)
    row = receptions(n=1, seed=9).iloc[0]
    heard = synced_times(json.loads(row["measurements"]), offsets, usable)
    assert [s for s, _ in heard] == [s for s in SENSORS if s in usable]
    s, t = heard[0]
    raw = next(m[1] for m in json.loads(row["measurements"]) if m[0] == s)
    assert t == pytest.approx(raw * 1e-9 - offsets[s] / SPEED_OF_LIGHT)


def test_synced_times_agree_on_one_emission_time_across_sensors():
    # Physics, not the formula again: with clocks corrected, arrival minus range / c is the same
    # emission time at every noise-free sensor, whatever each clock's offset was.
    offsets, usable = calibrate(receptions(), POINTS)
    row = receptions(n=1, seed=9).iloc[0]
    aircraft = np.array(ecef(row["latitude"], row["longitude"], row["geoAltitude"]))
    heard = dict(synced_times(json.loads(row["measurements"]), offsets, usable))
    emission = [heard[s] - np.linalg.norm(aircraft - POINTS[s]) / SPEED_OF_LIGHT for s in (1, 2, 3, 4)]
    assert max(emission) - min(emission) == pytest.approx(0.0, abs=1.0 / SPEED_OF_LIGHT)
