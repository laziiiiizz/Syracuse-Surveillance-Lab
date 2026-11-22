# TP-001 Test Procedure: ADS-B Integrity Checks

| Item | Value |
|---|---|
| Document | TP-001, revision A, 2026-11-21 |
| System under test | `surveillance_lab.integrity` (kinematics, altitude, footprint, trust) |
| Data | OpenSky Network `state_vectors_data4`, KSYR box 42.6-43.6 N, 76.6-75.6 W |
| Results | AR-001 |

## 1. Purpose

Verify that each integrity check (a) raises no flag on normal traffic and (b) flags injected
faults above its stated detection floor.

## 2. Setup

1. `uv sync`; OpenSky login in pyopensky `settings.conf`.
2. Cache the test hours (one rule-safe query each):
   `uv run python scripts/run_jumps.py <hour>`, `scripts/run_altitude.py <hour>`, `scripts/run_coverage.py <hour>`
   for 2026-11-08T13, 2026-11-10T22, 2026-11-12T03, 2026-11-14T15, 2026-11-15T18, 2026-11-17T11, 2026-11-19T20.

## 3. Procedure

| Step | Action | Pass criterion |
|---|---|---|
| 3.1 | `uv run pytest` | All tests pass. |
| 3.2 | `scripts/run_jumps.py` on each of the 7 hours | 0 aircraft flagged on normal traffic, or every flag explained. |
| 3.3 | `scripts/planted_fault.py data/state_vectors_ksyr_20261114T15.csv` | Planted 1,000 / 2,000 / 5,000 m errors: 100% found, 0 extra flags. 500 m (below floor) reported, not required. |
| 3.4 | `scripts/run_altitude.py` on each of the 7 hours | 0 flags, or every flag explained. |
| 3.5 | `scripts/run_footprint.py`, each of 3 coverage hours tested against the other two | False flags below 0.1% of judged reports; every flag explained. |
| 3.6 | `scripts/run_trust.py 2026-11-19T20 2026-11-12T03 2026-11-14T15` | Real aircraft score 100 unless a flag is explained; planted copy (5 jumps) scores 60 or lower. |

## 4. Detection floors (by design)

| Check | Floor |
|---|---|
| Position jump | Step > 400 m/s x gap + 2 x 92.6 m (585 m at a 1 s gap). |
| Altitude offset | Deviation from neighbours > max(150 m, 5 x robust spread), 5+ neighbours within 1,500 m. |
| Footprint | Cell 0.1 deg x 2 km covered by some receiver in training; receivers with 50+ training reports. |
