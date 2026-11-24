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
   community receivers measured here. Over real terrain and with any one sensor failed, the need
   is 10-12 sensors (6+ on every target) and reference-transmitter synchronisation.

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

The 500 m limit was picked from this table, so the same rows cannot also show it works. The sweep
was run again on 1,200,000 rows, whose evaluation half (rows 600,000-1,200,000) played no part in
the choice: at 500 m, 1.30% of real claims flagged and 66.6% / 95.8% / 99.5% of claims moved
1 / 5 / 25 km found, against 1.17% and 69.7% / 96.4% / 99.6% above. The limit holds on unseen data.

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

### Slow drift instead of a jump

A careful spoofer bends the track a few degrees instead of moving it. Baege et al. report that a
TDOA check caught simulated GNSS drift far less often (47.95%) than injected messages (81-97%).
`scripts/planted_drift.py` plants this on real tracks: from its first evaluation report on, each of
300 LocaRDS tracks (1.2 M rows, median speed 221 m/s) claims a course turned 5, 10 or 20 degrees
at its own speed (`integrity/drift.py`; the gap is 2 v t sin(turn / 2)). Every report is checked
on its own, limit 500 m, leave-one-out and 36 screened sensors as above.

| Time since drift start | 0-10 s | 10-30 s | 30-60 s | 60-120 s | 120-600 s |
|---|---|---|---|---|---|
| Real claims flagged | 0.4% | 0.4% | 0.3% | 0.8% | 0.7% |
| 5 deg (median gap) | 0.5% (88 m) | 12.1% (367 m) | 49.4% (838 m) | 78.0% (1,665 m) | 94.1% (4,295 m) |
| 10 deg | 2.2% (176 m) | 43.8% (734 m) | 78.0% (1,674 m) | 93.5% (3,328 m) | 98.3% (8,581 m) |
| 20 deg | 16.5% (351 m) | 73.5% (1,462 m) | 92.6% (3,335 m) | 97.3% (6,630 m) | 99.6% (17,097 m) |

What decides detection is the size of the gap, not the angle: about half the reports are flagged
once the gap is near 800 m, whatever the turn. A 5-degree drift is invisible for the first 10 s
and caught in half its reports after 30-60 s. Averaged over a drift episode, the catch rate only
says how long the episode lasted (here 80-95% over up to 10 minutes; the first 30 s alone would
look far worse), which is why a single drift percentage, ours or Baege's, should not be compared
without the time window. Turning the per-report flags into a track alarm (several misfits in a row)
is the next step.

### From report flags to a track alarm

A single misfit is a poor alarm: on the same 300 tracks, 82 real tracks misfit at least once
within 10 minutes. Strohmeier et al. alarm only when the error persists (500 m over 15 messages)
and saw no false positives on 1,341 real flights. `integrity/persistence.py` raises an alarm after
N misfits in a row; a report that fits restarts the count, and a report without a verdict is
skipped. Same verdicts as above, plus a plain 5 km jump from the drift start:

| Misfits in a row | Real tracks alarmed (false) | 5 deg drift caught, median time | 20 deg drift | 5 km jump |
|---|---|---|---|---|
| 1 | 82 / 235 (34.9%) | 98.7%, 43 s | 99.1%, 16 s | 99.1%, 2 s |
| 3 | 10 / 235 (4.3%) | 96.6%, 67 s | 97.9%, 26 s | 97.0%, 7 s |
| 5 | 5 / 235 (2.1%) | 90.2%, 76 s | 94.5%, 32 s | 93.2%, 12 s |
| 15 | 0 / 235 (0.0%) | 80.9%, 118 s | 86.0%, 57 s | 83.4%, 35 s |

The persistence window buys false alarms with time: at 15 in a row no real track alarmed, but a
5 km jump took 35 s instead of 2 s, and 1 in 6 attacked tracks never produced 15 misfits in a row
(gaps with too few receivers and occasional fitting reports reset the run). The choice depends on
the job: a controller display can afford a short "suspect" label after 3, an automatic alert
needs the long window. 65 of the 300 tracks (22%) never had 3 screened receivers at once; those
aircraft cannot be checked at all and must be reported as unknown, not as fine.

### Which receiver spoiled the fix?

A late timestamp (multipath, a clock in a bad state) pulls an MLAT fix off, and least squares
spreads the error over every receiver: with 5 receivers and one 3 microseconds late, the fix
residual was only 315 m, under the 500 m claim limit. `mlat/bad_receiver.py` solves again with
each receiver left out once and names a receiver only when the fix residual is above 100 m and
leaving it out fits at least 3 times better than leaving out any other; otherwise it names nobody.
`scripts/planted_bad_receiver.py 1200000 5000`, 5,000 LocaRDS fixes with 5+ screened receivers,
solver started at the mean receiver position:

| One receiver made late by | Named right | Named wrong | Named nobody |
|---|---|---|---|
| 1 microsecond (300 m) | 43.3% | 2.4% | 54.3% |
| 3 microseconds (900 m) | 70.2% | 2.7% | 27.1% |
| 10 microseconds (3 km) | 77.8% | 2.6% | 19.6% |

Even a 3 km error goes unnamed in a fifth of the fixes. Splitting 2,000 of the 10-microsecond
cases by receiver count shows why: 30% missed with 5 receivers (352 / 1,178), 10% with 6
(53 / 542), 4% with 7 (7 / 182). With 5, leaving one out leaves 4, one measurement more than the
minimum, and another receiver's removal often fits just as well. Naming a faulty sensor needs
6 or more receivers on the target; that is a siting requirement, not a software one.

On the real timestamps a receiver was named in 116 of 5,000 fixes (2.3%), most often sensors 474
(39), 632 (18) and 143 (17); sensor 10, which had whole-second errors above, was named 4 times.
These are candidates for a sensor health check, not confirmed faults.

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

### Keeping the clocks within 5-6 ns

The NLR/Eurocontrol WAM report sorts synchronisation into accuracy classes: low (worse than
10-20 ns), medium (2-5 to 10-20 ns), high (better than 2-5 ns). Our 5-6 ns sits at the medium/high
boundary. The options it describes, checked against that number:

| Method | What the source says | Meets 5-6 ns? |
|---|---|---|
| GPS-disciplined oscillator at each site | "within 10-20ns" (NLR 2005) | No |
| Common-view GNSS | "Sub-nanosecond accuracies can be achieved" (NLR 2005) | Yes, needs GNSS at every site and processing |
| Reference transmitter (transponder sync) | Common delays cancel; needs line of sight to every receiver (NLR 2005). Sensis: free-running clocks aligned this way "support accuracy of approximately 3-5 meters", a common GPS time source "approximately 10 meters" | Yes, if every receiver hears a transmitter |
| Aircraft as beacons (crowd networks, LocaRDS) | Offsets from ADS-B positions; our median 82-103 m | No, an order of magnitude short |

Real ASDE-X sites use the reference-transmitter design: Atlanta 16 remote units with 2 reference
transmitters, Milwaukee 10 with 2, Heathrow 20 with 3, Vienna 11 with 1 (Sensis, 2007).
`scripts/reference_transmitters.py` checks whether that works with the terrain-aware KSYR layouts:
49 candidate transmitter sites (25 airfield points, 24 off-field) on 10 m masts, line of sight over
the USGS terrain to each sensor, then the fewest sites that cover every sensor
(`mlat/sync.py`, greedy).

| Layout | Transmitter at the airport reference point sees | Every sensor sees 1 | Every sensor sees 2 |
|---|---|---|---|
| 6 sensors | 6 of 6 | 1 transmitter (ARP) | 2 (ARP + 600 m north) |
| 8 sensors | 8 of 8 | 1 transmitter (ARP) | 2 (ARP + 600 m north) |

This is not automatic: for the 8-sensor layout, 12 of the 25 airfield sites miss one or two
sensors, and off-field sites see as few as 0-2. Recommendation: reference-transmitter
synchronisation with two transmitters on the airfield (one is a single point of failure), plus
GPS-disciplined clocks as a coarse fallback. Same limit as above: bare-earth terrain, no buildings,
and the airfield points were not checked against real mast locations.

### Depth and single-sensor loss

Accuracy is not the only requirement. A fix needs 3 receivers, naming a faulty receiver needs 6+
(leave-one-out, above), and the layout should survive any one sensor failing (N-1).
`scripts/siting_v2.py` checks both over the USGS terrain (`mlat/resilience.py`): depth is the
number of sensors on the worst-covered of the 33 targets. It compares the HDOP-first layouts used
so far with depth-first layouts that try to put k sensors on every target. Timing is what a 7.5 m
error needs at the worst HDOP after the worst single loss.

| Sensors | Layout | Depth | Depth after worst loss | Worst HDOP | After worst loss | Timing needed after loss |
|---|---|---|---|---|---|---|
| 6 | HDOP-first | 4 | 3 | 4.98 | 10.21 | 2.5 ns |
| 8 | HDOP-first | 5 | 4 | 3.94 | 7.19 | 3.5 ns |
| 8 | depth-first, k = 6 | 6 | 5 | 5.20 | 10.13 | 2.5 ns |
| 10 | depth-first, k = 7 | 7 | 6 | 3.89 | 5.65 | 4.4 ns |
| 12 | HDOP-first | 6 | 5 | 3.06 | 4.08 | 6.1 ns |
| 12 | depth-first, k = 7 | 7 | 6 | 3.01 | 4.25 | 5.9 ns |

The hardest airfield point (43.0996 N, 76.1217 W) is in line of sight of only 9 of the 24
candidate sites, so depth costs sites quickly. With 6-8 sensors one failure pushes the worst HDOP
to 7-10 and the timing need to 2.5-3.5 ns, past what reference transmitters deliver (Sensis 3-5 m).
Ten sensors placed for depth keep 6 sensors on every target after any single loss, enough to still
name a faulty receiver; twelve also keep the post-failure timing need near 6 ns. That puts KSYR at
10-12 remote units, inside the range of real ASDE-X sites (Milwaukee 10, Vienna 11, Atlanta 16,
Heathrow 20), and replaces the earlier 6-8 sensor estimate, which only held with every sensor up.
Limits: 24 candidate sites on three rings, bare-earth terrain, HDOP as the accuracy model.

## 5. Limitations

- LocaRDS covers Central Europe, not KSYR; KSYR receiver positions are not public.
- No terrain or building line of sight in the placement model; independent-noise assumption.
- Surface targets assume line of sight from ground sites; real sites need survey.
- The receive-time check assumes the attacker transmits from one place. Chevrot et al. note that "FDIAs can also
  be created to attack multilateration systems", "assuming an organized attacker with several devices"; several
  synchronised transmitters can fake consistent time differences, and nothing here tests that case.
- Independent work agrees on the size of what the check can see: a 2023 TU Delft thesis (Landzaat) that validates
  ADS-B positions with time of arrival and a particle filter detects a spoofer "roughly 1000 to 2000 meters" from
  the claimed position; here, at the 500 m limit, claims moved 1 km are found 66.6% of the time and 5 km 95.8%.

## 6. References

See [docs/REFERENCES.md](../REFERENCES.md). Data: The OpenSky Network; LocaRDS (Schäfer et al.,
Sensors 2021, 21, 5516), CC BY-SA 4.0.
