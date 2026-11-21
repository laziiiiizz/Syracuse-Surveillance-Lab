# Syracuse Surveillance Lab

Airport surveillance analysis on real OpenSky Network data around Syracuse Hancock
International (KSYR). Two parts, one for each generation of airport surface surveillance:

| Part | Folder | Question |
|---|---|---|
| MLAT network designer | `src/surveillance_lab/mlat/` | Where should multilateration sensors go, how accurate will positions be, and which receivers behave wrong? (The approach of ASDE-X: radar, multilateration and ADS-B.) |
| ADS-B integrity guard | `src/surveillance_lab/integrity/` | Can a self-reported ADS-B position be trusted? (Matters for ADS-B-only surface awareness such as the FAA Surface Awareness Initiative.) |

Status: early. Working so far: rule-safe OpenSky queries (`opensky.py`) and the first
integrity check, physically impossible position jumps (`integrity/kinematics.py`).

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
