# AR-002 Analysis Report: Multilateration Coverage, Accuracy and Sensor Placement

| Item | Value |
|---|---|
| Document | AR-002, revision A, 2026-11-21 |
| Data | OpenSky Network state vectors around KSYR (3 hours); LocaRDS subset 5 (200,000 receptions, Central Europe, CC BY-SA 4.0) |
| Code | `surveillance_lab.coverage`, `surveillance_lab.mlat` (solver, calibration, geometry) |

## 1. Summary

Airport surface and approach surveillance (ASDE-X style) combines radar, multilateration (MLAT)
and ADS-B. This work asks three questions with real data: can the community receiver network
around Syracuse support MLAT where an airport needs it; how accurate is MLAT from real receiver
timestamps; and how many sensors, with what timing, would a dedicated KSYR network need.

1. Around KSYR the community network cannot locate aircraft at low altitude: below 2 km only
   0-6% of reports reach the 4 receivers needed for a fix.
2. On real LocaRDS timestamps, a TDOA solver with clock-offset calibration and a fix-quality gate
   reaches a median error of 50 m with 5+ receivers (p90 243 m).
3. A placement study for KSYR shows diminishing returns beyond 6 sensors; meeting 7.5 m (ED-117)
   at the worst surface/approach point needs about 6-8 ns timing, about 20-25x better than the
   community receivers measured here.

## 2. Community coverage near KSYR

Share of airborne reports heard by 4+ receivers (MLAT possible), three hours in Nov 2026:

| Altitude | 2+ receivers | 4+ receivers |
|---|---|---|
| below 1 km | 66-84% | 0% |
| 1-2 km | 76-93% | 3-6% |
| 2-4 km | 84-100% | 16-46% |
| above 7 km | 100% | 94-100% |

Line of sight limits low-altitude reception (radio horizon d = 4.12 (sqrt h1 + sqrt h2) km).

## 3. MLAT accuracy on real timestamps (LocaRDS)

Method: TDOA least squares (WGS84 ECEF, Gauss-Newton), barometric/geometric altitude fixed,
3+ receivers. Rows 1-100k calibrate, rows 100k-200k evaluate (no overlap).

| Step | Usable sensors | Fixes | Median error | 5+ receivers |
|---|---|---|---|---|
| All `good` sensors | 41 | 24,104 | 22 km | 27 km |
| Exclude sensors with median pair error > 300 m | 29-34 | 7,053-8,669 | 288-331 m | 103 m (p90 458 m) |
| Calibrate constant clock offsets from ADS-B truth | 36 | 10,187 | 98 m | 53 m (p90 301 m) |
| Fix-quality gate (radio horizon; residual <= 300 m with 4+) | 36 | 9,324 accepted (91.5%) | 82 m | 50 m (p90 243 m), 72% < 100 m |

Findings:
- Only sensors flagged `good` share a clock (median pair error 123 m); all others are off by
  billions of metres.
- Five GRX1090 sensors carry a constant offset of about 120.6 us (-36,150 to -36,236 m). Estimating
  it from aircraft of opportunity and correcting it brings them back (cause not verified).
- The gate rejects almost only bad fixes: rejected median 4,399 km, 0.1% under 100 m. (Later the
  solver was fixed to return no fix for impossible positions beyond 90 degrees latitude; that
  removes 505 fixes, all of them rejected, and leaves every accepted figure unchanged.)
- 3-receiver fixes can converge to the mirror solution (p90 54,232 m after the gate). Track gate
  (`mlat/tracking.py`): start from the aircraft's last accepted 4+ receiver fix and accept the
  3-receiver fix only if it is reachable from it (400 m/s x dt + 1 km, last fix at most 30 s old).
  Same 200,000 rows: accepted 3-receiver fixes 4,602 -> 3,093, median 135 -> 98 m, p90 54,232 ->
  421 m. Cost: 2,060 3-receiver fixes rejected, 31% of them under 100 m (no recent 4+ fix).
  Letting accepted 3-receiver fixes extend the track (`--chain`) adds only 13 fixes (p90 390 m):
  the rejected ones mostly belong to aircraft with no 4+ receiver fix at all.
- For those, `mlat/ambiguity.py` solves from 17 start points (centre, rings at 50 and 120 km) and
  accepts the fix only if every solution inside the horizon agrees within 1 km (`--ambiguity`).
  Accepted 3-receiver fixes 3,093 -> 4,074, median 95 m, p90 449 m; rejected 3-receiver fixes
  1,706 -> 725, of which 13.4% are under 100 m (was 37.5%).

### Checking ADS-B claims with receive times

`mlat/verification.py` asks whether the claimed ADS-B position fits the receivers' time
differences (first run: residual RMS at most 300 m; default now 500 m, see sweep). LocaRDS, 200,000 rows, evaluation half, 36 sensors
(`scripts/verify_claims_locards.py`); share of claims flagged:

| Claim | 3 receivers (n 5,153) | 4 receivers (n 2,577) | 5+ receivers (n 2,457) |
|---|---|---|---|
| Real | 4.3% | 6.6% | 5.1% |
| Moved 1 km | 79.0% | 86.3% | 92.6% |
| Moved 5 km | 97.0% | 98.5% | 99.6% |
| Moved 25 km | 99.8% | 99.9% | 100.0% |
| Moved 100 km | 100.0% | 100.0% | 100.0% |

The receiver-footprint check (AR-001) found 0 of 223 claims moved 25 km. Receive times catch
almost all of them: this is the independent check ADS-B-only surveillance lacks. Real claims have
residual median 31 m, p95 303 m, p99 527 m, so the 300 m limit flags about 5% of real claims by
design; flags are spread over sensors (worst sensor 21.7% of its rows). Sweep of the limit (all
receiver counts, share flagged):

| Limit | Real | Moved 1 km | Moved 5 km | Moved 25 km |
|---|---|---|---|---|
| 300 m | 5.09% | 84.11% | 98.01% | 99.88% |
| 500 m | 1.17% | 69.66% | 96.43% | 99.63% |
| 700 m | 0.87% | 53.78% | 94.38% | 99.30% |
| 1,000 m | 0.76% | 29.95% | 90.72% | 98.83% |
| 1,500 m | 0.62% | 6.03% | 83.86% | 97.77% |

The default limit is now 500 m. Above it the false flags fall only slowly (0.6-0.9%). That tail
is not timing noise: of 77 real claims above 1,000 m, 48 belong to 4 aircraft in the same
55-second window, with residuals up to about 96,000 km (0.3 s). Each sensor's implied emission
time shows the cause: sensor 134 is exactly +1,000.000 ms off in its tail rows and sensor 10 up to
+1,000.001 ms; others jump by 410-590 ms. These are sensor timestamps in the wrong second, not
aircraft faults. With 5+ receivers the check now also accepts a claim that fits once one receiver
is left out (with 4, leaving one out keeps only 3 and lets 5 km moves through: found 96.9% ->
82.8%). At 500 m: real flagged 1.17% -> 0.97%, moved 5 km found 96.4% -> 95.1%.

A per-sensor clock monitor (`mlat/clock_health.py`: median deviation per 10 s window,
`scripts/clock_health_locards.py`) finds no bad window in the 200,000 rows (116 s of data). The
bad timestamps are single messages, not clock states: 352 of 79,961 sensor samples (0.44%) are
more than 1 ms off, spread over the whole 116 s for every sensor. The 49 whole-second errors come
from two sensors (10: 23, 134: 26); others are off by fractions of a second. Checking each claim
with one receiver left out is therefore the right defence; excluding a sensor for a while is not.
Longer clock outages cannot be ruled out from 116 s of data.

Whole-second errors can be repaired instead of dropped (`repair_whole_seconds`): a sensor whose
implied emission time is a whole number of seconds (within 1 ms) off the median is shifted back.
A moved claim changes these times by microseconds, so the repair cannot hide it. With repair and
leave-one-out at 500 m: real claims flagged 0.97% -> 0.80% (81 of 10,187); moved 5 km found
94.9 / 96.9 / 93.5% for 3 / 4 / 5+ receivers, the same as without repair. The remaining flags are
mostly the fractional-second errors. The LocaRDS authors group receptions of one transmission by
timestamp and payload and state that a small number of falsely grouped measurements remains as
noise; with position reports twice per second, a reception from a neighbouring transmission
would sit a few hundred milliseconds off. Our offsets (250-590 ms) fit that, but are not clean
0.5 s multiples, so false grouping is the likely cause, not a proven one.

## 4. Sensor placement for KSYR

Model: HDOP for TDOA with altitude known; targets are 25 surface points within 1.8 km of the
airport reference point and 8 points on 3-degree approaches to runways 10 and 15; 24 candidate
sites 2-6 km out; greedy selection with a swap pass.

| Sensors | Mean HDOP | Worst HDOP | Timing for 7.5 m at worst point |
|---|---|---|---|
| 4 | 1.14 | 4.17 | 6.0 ns |
| 6 | 0.89 | 3.35 | 7.5 ns |
| 8 | 0.77 | 3.15 | 7.9 ns |

Model check on LocaRDS (accepted fixes, 4+ receivers, n 4,722): measured error rises with HDOP
(median 43 m at HDOP <= 1, 314 m above 8); HDOP x 50 m matches at HDOP <= 1 and is 2-3x
conservative at high HDOP. The ranking of layouts is therefore reliable and the timing figures
are on the safe side.

### Terrain line of sight

The placement model assumes flat ground. `terrain.py` reads the USGS 3DEP 1 arc-second tile
(public domain, bare earth; 125.8 m at the KSYR reference point against the published 128.3 m)
and tests the radio path every 30 m with a 4/3 earth. With a 10 m mast at each of the 24
candidate sites and the 25 surface targets 5 m above ground (`scripts/terrain_visibility.py`),
20 sites have at least one surface target hidden by terrain, and three sites at 6 km see 0, 0
and 1 of 25. Only 4 sites see all 25. Buildings and trees are not in the DEM, so the real picture
is worse. The HDOP figures above therefore hold only for sites with a clear view; placement has
to use only sensors that can see each target.

`greedy_placement(..., sees=...)` does that: each target uses only the sites that see it, and a
layout is scored by uncovered targets first, then mean HDOP (`scripts/run_placement_terrain.py`;
without `sees` the flat results above are reproduced exactly). 686 of 792 site-target pairs have
line of sight. The flat-ground layouts leave 1-3 of the 33 targets without a fix on real terrain.
Terrain-aware layouts cover all 33, change 2-4 sites, and have worse geometry:

| Sensors | Worst HDOP flat | Worst HDOP terrain | Mean HDOP terrain | Timing for 7.5 m (worst) |
|---|---|---|---|---|
| 4 | 4.17 | 7.59 | 1.55 | 3.3 ns |
| 5 | 4.12 | 5.15 | 1.18 | 4.9 ns |
| 6 | 3.35 | 4.98 | 1.06 | 5.0 ns |
| 7 | 3.16 | 4.30 | 0.98 | 5.8 ns |
| 8 | 3.15 | 3.94 | 0.91 | 6.3 ns |

So terrain tightens the timing requirement from about 6-8 ns to about 5-6 ns for 6-8 sensors,
with bare-earth terrain only.

## 5. Limitations

- LocaRDS covers Central Europe, not KSYR; KSYR receiver positions are not public.
- No terrain or building line of sight in the placement model; independent-noise assumption.
- Surface targets assume line of sight from ground sites; real sites need survey.

## 6. References

See [docs/REFERENCES.md](../REFERENCES.md). Data: The OpenSky Network; LocaRDS (Schafer et al.,
Sensors 2021, 21, 5516), CC BY-SA 4.0.
