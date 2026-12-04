# Syracuse Surveillance Lab in one page

**Problem.** Airport surface surveillance has two generations: ASDE-X style systems that combine
radar, multilateration (MLAT) and ADS-B, and ADS-B-only systems such as the FAA Surface Awareness
Initiative. ADS-B is a position the aircraft reports about itself, so it can be wrong or spoofed.
This lab asks, on real public data around Syracuse (KSYR): how far can a self-reported position be
trusted, and what would a multilateration network at KSYR need to check it independently?

**What was built.**
- An ADS-B integrity guard: physics checks (position jumps, climbs, sustained over-speed and
  over-climb, altitude against neighbouring traffic), data-path detection (feed outages, common-mode
  events), a Valid / Invalid / Unknown verdict per report, and technician tickets.
- An MLAT designer: a WGS-84 time-difference solver, a check of claimed positions against receive
  times, a finder for the one receiver with a bad clock, sensor siting on real terrain, reference
  transmitters for clock sync, and the effect of losing a sensor.
- Outputs a surveillance engineer would recognise: EUROCONTROL ASTERIX CAT020 (MLAT) and CAT021
  (ADS-B) encoders, a runway-occupancy replay of the 2023 Austin incursion, a live-style replay with
  timing, a command-line tool and local HTML dashboards.

**Five numbers that matter** (method and limits in the reports):

| Result | Number | Where |
|---|---|---|
| Real tracks falsely alarmed by the 15-in-a-row track alarm | 0 of 235 (95% upper bound about 1.6%) | AR-002 |
| Claims moved 5 km caught by receive times, on rows never used to tune the limit | 95.8%, with 1.3% of real claims flagged | AR-002 |
| Unseen KSYR hours: share of reports judged Valid | 95.9-98.8%; every Invalid has a physical cause in the raw rows | AR-001 |
| Sensors KSYR would need to name a bad receiver and survive losing one | 10-12 (terrain-aware siting) | AR-002 |
| Austin 2023: runway alerts possible from the public feed | 0, because the feed has no Southwest report on the runway before the go-around | AR-003 |

**How to check it yourself.** Clone, `uv sync`, `uv run pytest` (266 tests, synthetic data only).
With the data downloaded (OpenSky login, LocaRDS from Zenodo), `uv run surveillance-lab reproduce`
re-runs every script behind the report numbers and compares the output. `scripts/check_refs.py`
confirms every cited source is in `docs/REFERENCES.md`.

**What it is not.** Not a live system, not a receiver, and not assured software: see the README
section "What this is not". The MLAT numbers come from LocaRDS receivers in Central Europe; KSYR
placement is a model on terrain data.
