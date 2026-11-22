# Syracuse Surveillance Lab

Airport surveillance analysis on real OpenSky Network data around Syracuse Hancock
International (KSYR). Two parts, one for each generation of airport surface surveillance:

| Part | Folder | Question |
|---|---|---|
| MLAT network designer | `src/surveillance_lab/mlat/` | Where should multilateration sensors go, how accurate will positions be, and which receivers behave wrong? (The approach of ASDE-X: radar, multilateration and ADS-B.) |
| ADS-B integrity guard | `src/surveillance_lab/integrity/` | Can a self-reported ADS-B position be trusted? (Matters for ADS-B-only surface awareness such as the FAA Surface Awareness Initiative.) |

## Status

Every number below was measured on real data; details and limits are in
[AR-001](docs/reports/AR-001-integrity-analysis.md) (integrity),
[AR-002](docs/reports/AR-002-mlat-analysis.md) (MLAT) and
[TP-001](docs/reports/TP-001-integrity-checks.md) (test procedure).

| Check | Module | Measured result |
|---|---|---|
| Position jumps | `integrity/kinematics.py` | Planted errors of 1-5 km found 35 / 35, no false flags on 7 KSYR hours |
| Stale position label | `integrity/kinematics.py` | Labels all 9 non-common-mode wide-box jump flags; planted 1 / 5 km errors mislabelled 0 / 277 |
| Common-mode events | `integrity/common_mode.py` | 9 of 18 wide-box jump flags traced to one 2.5 s gap in the data feed |
| Altitude vs neighbours | `integrity/altitude.py` | 0 flags on 331 aircraft over 7 hours |
| Climb rate | `integrity/altitude.py` | Planted 1,000 m spikes found 200 / 200, 0 false flags on clean tracks |
| Altitude ceiling | `integrity/altitude.py` | 1 of 1,388,546 airborne reports; traced to a parked aircraft's state vector |
| Track continuity | `integrity/continuity.py` | 8 unexplained track ends in 1,773 aircraft-hours |
| Receiver footprint | `integrity/footprint.py` | Not a position check in dense coverage: claims moved 25 km found 0 / 223 |
| Claim vs receive times | `mlat/verification.py` | Claims moved 5 km found 95%, 25 km 99%+; 0.8% of real claims flagged (LocaRDS) |
| MLAT fixes | `mlat/solver.py` | Median 82 m after the quality gate; 5+ receivers median 50 m (LocaRDS) |
| 3-receiver track gate | `mlat/tracking.py` | p90 error 54 km -> 421 m |
| 3-receiver ambiguity | `mlat/ambiguity.py` | 981 more 3-receiver fixes kept, p90 449 m |
| Sensor clock health | `mlat/clock_health.py` | No lasting clock faults; 0.44% single-message timestamp errors |
| Sensor placement | `mlat/geometry.py` | KSYR needs about 6-8 ns timing for 7.5 m accuracy on flat ground |
| Terrain line of sight | `terrain.py` | On USGS 3DEP terrain flat layouts leave 1-3 of 33 targets unseen; terrain-aware layouts need about 5-6 ns (6-8 sensors) |
| ASTERIX CAT021 | `asterix/cat021.py` | 4 data items per EUROCONTROL Ed. 2.6; 284,664 real reports round-trip with at most 1.46 m position error, flight level and address exact |

The main finding: near KSYR only 0-6% of reports below 2 km reach the 4+ receivers a
multilateration fix needs, and only receive times (not who heard a report) can check where an
aircraft really is. That is the case for dedicated sensors at the airport.

## Layout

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
```

OpenSky login: `username` and `password` in pyopensky's `settings.conf`
(`%LOCALAPPDATA%\pyopensky\pyopensky\settings.conf` on Windows), never in this repository.

## Data rules

OpenSky data is used under its non-profit research terms. Queries always filter on the `hour`
partition, raw data is never committed, and reports cite OpenSky. Details:
[docs/OPENSKY-RULES.md](docs/OPENSKY-RULES.md). Sources for every claim:
[docs/REFERENCES.md](docs/REFERENCES.md).
