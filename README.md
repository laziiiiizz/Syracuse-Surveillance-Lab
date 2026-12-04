# Syracuse Surveillance Lab

[![tests](https://github.com/laziiiiizz/Syracuse-Surveillance-Lab/actions/workflows/ci.yml/badge.svg)](https://github.com/laziiiiizz/Syracuse-Surveillance-Lab/actions/workflows/ci.yml)

One-page summary: [docs/SUMMARY.md](docs/SUMMARY.md).

Airport surveillance analysis on real OpenSky Network data around Syracuse Hancock
International (KSYR). Two parts, one for each generation of airport surface surveillance:

| Part | Folder | Question |
|---|---|---|
| MLAT network designer | `src/surveillance_lab/mlat/` | Where should multilateration sensors go, how accurate will positions be, and which receivers behave wrong? (The approach of ASDE-X: radar, multilateration and ADS-B.) |
| ADS-B integrity guard | `src/surveillance_lab/integrity/` | Can a self-reported ADS-B position be trusted? (Matters for ADS-B-only surface awareness such as the FAA Surface Awareness Initiative.) |
| Runway safety replay | `src/surveillance_lab/surface/` | Would a runway-occupancy check have warned in a real incident, using only public data? |

## Status

Every number below was measured on real data (planted faults where noted); details and limits are in
[AR-001](docs/reports/AR-001-integrity-analysis.md) (integrity),
[AR-002](docs/reports/AR-002-mlat-analysis.md) (MLAT),
[AR-003](docs/reports/AR-003-kaus-2023-replay.md) (Austin 2023 runway incident replay) and
[TP-001](docs/reports/TP-001-integrity-checks.md) (test procedure).

| Check | Module | Measured result |
|---|---|---|
| Position jumps | `integrity/kinematics.py` | Planted errors of 1-5 km found 35 / 35, no false flags on 7 KSYR hours; steady +300 m/s over 10 s found 19 / 20 (per-report check 10), 0 flags in 2,258 real aircraft-hours |
| Stale position label | `integrity/kinematics.py` | Labels all 9 non-common-mode wide-box jump flags; planted 1 / 5 km errors mislabelled 0 / 277 |
| Common-mode events | `integrity/common_mode.py` | 9 of 18 wide-box jump flags traced to one 2.5 s gap in the data feed |
| Altitude vs neighbours | `integrity/altitude.py` | 0 flags on 331 aircraft over 7 hours |
| Climb rate | `integrity/altitude.py` | Planted 1,000 m spikes found 200 / 200, 0 false flags on clean tracks; steady 70 m/s climbs over 10 s found 19 / 20 (spike check alone 9), 0 flags in 485 real aircraft-hours |
| Altitude ceiling | `integrity/altitude.py` | 1 of 1,388,546 airborne reports; traced to a parked aircraft's state vector |
| Track continuity | `integrity/continuity.py` | 8 unexplained track ends in 1,773 aircraft-hours |
| Receiver footprint | `integrity/footprint.py` | Not a position check in dense coverage: claims moved 25 km found 0 / 223 |
| Claim vs receive times | `mlat/verification.py` | Claims moved 5 km found 95%, 25 km 99%+; 0.8% of real claims flagged (LocaRDS) |
| Slow GNSS drift | `integrity/drift.py` | Planted drift on 300 LocaRDS tracks: about half caught once the gap reaches 800 m; the gap decides, not the angle |
| Track alarm | `integrity/persistence.py` | 15 misfits in a row: 0 / 235 real tracks falsely alarmed; planted 5 km jump caught 83% (median 35 s) |
| One verdict per report | `integrity/verdict.py` | Valid / Invalid / Unknown per report and a 0-3 track grade; 7 KSYR hours 96-99.6% Valid, 0 Invalid; 3 planted faults give exactly 3 Invalid |
| Live-style replay | `scripts/stream_hour.py` | 45,750 reports streamed: all but 4 verdicts final on arrival (those 4 settle 1-2 reports later), 0.44 ms median work per report |
| Feed health | `integrity/health.py` | OK / DEGRADED / OFFLINE against the FAA 99.9% budget; 14 hours, one 1 s outage, the same second as the common-mode event |
| Tickets | `integrity/tickets.py` | 20 wide-box findings sorted into 19 data-path and 1 false-target tickets, 0 real events |
| Bad receiver in a fix | `mlat/bad_receiver.py` | Leave-one-out names a planted 10 us timestamp error 77.8% of the time, wrong 2.6% (5,000 LocaRDS fixes) |
| MLAT fixes | `mlat/solver.py` | Median 82 m after the quality gate; 5+ receivers median 50 m (LocaRDS) |
| 3-receiver track gate | `mlat/tracking.py` | p90 error 54 km -> 421 m |
| 3-receiver ambiguity | `mlat/ambiguity.py` | 981 more 3-receiver fixes kept, p90 449 m |
| Sensor clock health | `mlat/clock_health.py` | No lasting clock faults; 0.44% single-message timestamp errors |
| Sensor placement | `mlat/geometry.py` | KSYR needs about 6-8 ns timing for 7.5 m accuracy on flat ground |
| Terrain line of sight | `terrain.py` | On USGS 3DEP terrain flat layouts leave 1-3 of 33 targets unseen; terrain-aware layouts need about 5-6 ns (6-8 sensors) |
| Depth and sensor loss | `mlat/resilience.py` | 10 sensors keep every target seen by 7, and by 6 after any one sensor fails |
| Reference transmitters | `mlat/sync.py` | One transmitter at the airport reference point is seen by all 8 sensors of the terrain-aware layout |
| Runway occupancy | `surface/runway.py` | Austin 2023 replay: 0 alerts; the public feed has no Southwest report on the runway until FedEx had already gone around |
| ASTERIX CAT020 | `asterix/cat020.py` | MLAT reports per EUROCONTROL Part 14 Ed. 1.11 (5 items); 200,000 LocaRDS positions round-trip with at most 0.37 m and 3.88 ms error (half an LSB), addresses exact; 29,557 calibrated MLAT fixes (median 54 m from the ADS-B position) sent the same way, at most 0.38 m added |
| ASTERIX CAT021 | `asterix/cat021.py` | 5 data items per EUROCONTROL Ed. 2.6, the verdict carried as Confidence Level (valid / suspect / no information) and a failed receive-time check as IPC; 284,664 real reports round-trip with at most 1.46 m position error, flight level and address exact |

How sure these numbers are (95% Wilson intervals on the counts above):

| Result | Count | 95% interval |
|---|---|---|
| Track alarm at 15 in a row, real tracks falsely alarmed | 0 / 235 | 0 - 1.6% |
| Same alarm, planted 5 km jump caught | 196 / 235 | 78 - 88% |
| Planted 1-5 km position jumps found | 35 / 35 | 90 - 100% |
| Planted 500 m position jumps found | 25 / 35 | 55 - 84% |
| Planted 10 us timestamp error, receiver named right | 3,890 / 5,000 | 76.6 - 78.9% |
| Same, wrong receiver named | 128 / 5,000 | 2.2 - 3.0% |

Zero false alarms on 235 tracks does not prove the rate is zero; it shows it is below about 1.6%.

The tests are checked the same way: one operator at a time was changed in the source (`>` to `>=`,
`+` to `-`, `and` to `or`, ...) and the test suite run against each change, one module at a time.
415 of 498 such planted bugs make a test fail (83.3%, run of 3 December 2026 on the current code).
Of the 83 left, 65 change a comparison only at one exact value (`>` to `>=`), 9 sit in tie-breaks
(7 between look-back candidates on a track, 2 between equally good sensor sites), 4 change fixed box and
runway coordinates that the real-data `reproduce` run checks, 4 cannot change any result (a symmetric
search range, a guard that can never be reached), and 1 only changes how finely terrain is sampled.

The main finding: near KSYR only 0-6% of reports below 2 km reach the 4+ receivers a
multilateration fix needs, and only receive times (not who heard a report) can check where an
aircraft really is. That is the case for dedicated sensors at the airport: about 10-12 of them, so
that a bad receiver can be named and the layout survives losing one.

## Layout

Data flow from sources to verdicts and outputs: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```
src/surveillance_lab/   code
tests/                  pytest tests
scripts/                one-off probes and runs
docs/                   rules, references, reports
data/                   downloaded OpenSky data (never committed)
```

## Run

```powershell
uv sync
uv run pytest
uv run python scripts/probe_schema.py
uv run python scripts/reproduce.py     # re-runs the scripts behind the report numbers
uv run python scripts/check_refs.py    # every cited source and named file exists
```

The main scripts also run through one command (from a checkout of this repository; it calls the
scripts in `scripts/` unchanged):

```powershell
uv run surveillance-lab hour 2026-11-14T15   # verdict per report, grade per track
uv run surveillance-lab health               # feed health of every cached hour
uv run surveillance-lab tickets              # wide-box findings as technician tickets
uv run surveillance-lab austin               # the 2023 Austin runway incursion replay
uv run surveillance-lab dashboard 2026-11-22T16   # one-page HTML: tracks by verdict, feed health, findings
uv run python scripts/dashboard_austin.py         # HTML timeline of the Austin 2023 incursion
uv run surveillance-lab reproduce            # every published number, re-run and compared
```

`reproduce.py` needs the cached hours in `data/` (downloaded by the run scripts with an OpenSky
login) and the LocaRDS subset from Zenodo.

OpenSky login: `username` and `password` in pyopensky's `settings.conf`
(`%LOCALAPPDATA%\pyopensky\pyopensky\settings.conf` on Windows), never in this repository.

## What this is not

- Not a live system. Every check runs after the fact on OpenSky's historical database, so nothing
  here measures network or decoding latency. The replay (`scripts/stream_hour.py`) shows the checks
  themselves take well under a millisecond, but the look-back and 10 s sustained checks need more
  than the 1 s that ICAO Doc 9830 allows for validation, so those cases would show as unconfirmed.
- Not a receiver. OpenSky and LocaRDS deliver decoded messages, so 1090 MHz problems that a real
  multilateration sensor must handle (overlapping replies, FRUIT, garbled messages) are invisible
  here, and multipath appears only as a wrong timestamp.
- The MLAT numbers come from LocaRDS receivers in Central Europe, not from sensors at KSYR; the KSYR
  placement results are a model on terrain data, not measurements.
- Research code without software assurance. Ground ATM software is built to processes such as
  RTCA DO-278A; none of that was done here.

## Data rules

OpenSky data is used under its non-profit research terms. Queries always filter on the `hour`
partition, raw data is never committed, and reports cite OpenSky. Details:
[docs/OPENSKY-RULES.md](docs/OPENSKY-RULES.md). Sources for every claim:
[docs/REFERENCES.md](docs/REFERENCES.md).
