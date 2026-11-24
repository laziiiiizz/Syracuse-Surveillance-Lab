"""Re-run the scripts behind the report numbers and check every headline number still comes out.

    uv run python scripts/reproduce.py

Needs the cached data in data/ (OpenSky hours, LocaRDS subset 5, USGS terrain); about 4 minutes.
Each check names the report that quotes the number. Prints "all match" only if every one does.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEM = "data/dem/USGS_1_n44w077_20260316.tif"

CHECKS = [
    ("AR-001 F6: planted 500 m jumps, 25 found, 0 extra", ["planted_fault.py", "data/state_vectors_ksyr_20261114T15.csv"],
     [r"500 m\s+35\s+25\s+10\s+0", r"1000 m\s+35\s+35\s+0\s+0"]),
    ("AR-001 verdicts: 2026-11-14 15Z", ["analyze_hour.py", "2026-11-14T15"],
     [r"11398 position reports from 37 aircraft", r"Invalid\s+0 ", r"Unknown\s+205 "]),
    ("AR-001 fresh hour: 2026-11-22 16Z, 4 Invalid from the climb check", ["analyze_hour.py", "2026-11-22T16"],
     [r"17406 position reports from 50 aircraft", r"Invalid\s+4 ",
      r"Invalid: adbf26 at 1795366195\.2 failed climb \(15 receivers\)"]),
    ("AR-002 held-out: 500 m limit on rows never used to choose it", ["verify_claims_locards.py", "1200000"],
     [r"500\s+1\.30%\s+66\.55%\s+95\.78%\s+99\.49%"]),
    ("ASTERIX CAT021 round trip: 284,664 real reports, at most 1.46 m position error", ["asterix_roundtrip.py", "2026-11-19T20", "--wide"],
     [r"reports 284664,", r"max position error 1\.46 m, max flight level error 0\.000 FL, addresses kept True"]),
    ("ASTERIX CAT020 round trip: 200,000 LocaRDS positions, at most 0.37 m and 3.88 ms", ["cat020_roundtrip.py", "200000"],
     [r"reports 200000, octets 3812000", r"max position error 0\.37 m, max time error 3\.88 ms, addresses kept True"]),
    ("AR-001 live-style replay: 16Z, 4 verdicts settle late, all ace263", ["stream_hour.py", "2026-11-22T16"],
     [r"17406 reports streamed, 17406 compared", r"after 0 more reports: 17402 ", r"after 1 more reports: 2 ", r"after 2 more reports: 2 ",
      r"at once: false Invalid shown 2, at once: real Invalid shown 4, confirmed: false Invalid shown 0, confirmed: real Invalid shown 4"]),
    ("ASTERIX CAT020 with real MLAT fixes: 29,557 calibrated fixes, median 54 m", ["cat020_roundtrip.py", "1200000", "--fixes"],
     [r"usable sensors 36; MLAT fixes from 4\+ receivers: 29557, distance to the ADS-B position median 54 m",
      r"max position error 0\.38 m"]),
    ("AR-001 steady faults: per-report vs sustained checks on 20 real tracks", ["planted_steady.py", "2026-11-14T15"],
     [r"extra climb   70 m/s for 30 s: per-report check 9/20, sustained check 19/20, either 20/20",
      r"extra speed  300 m/s for 30 s: per-report check 10/20, sustained check 19/20, either 19/20"]),
    ("AR-001 feed health: one outage second at 20:29:11", ["feed_health.py"],
     [r"coverage_wide_20261119T20\s+397\s+1\s+1\s+OK\s+20:29:11", r"coverage_ksyr_20261114T15\s+37\s+0\s+0\s+OK"]),
    ("AR-001 tickets: 19 data path, 1 false target", ["make_tickets.py"],
     [r"'data path': 19, 'false target': 1"]),
    ("AR-002 drift + persistence: 0 of 235 real tracks alarmed at 15 in a row", ["planted_drift.py", "1200000", "300"],
     [r"tracks with at least one verdict: 235 of 300", r"0 deg\s+15\s+0/235", r"5 km jump\s+15\s+196/235"]),
    ("AR-002 bad receiver: 10 us named right 77.8%", ["planted_bad_receiver.py", "1200000", "5000"],
     [r"10 us\s+3890 \(77\.8%\)", r"named in 116 fixes \(2\.3%\)"]),
    ("AR-002 sync: transmitter at the ARP sees every sensor", ["reference_transmitters.py", DEM],
     [r"8 sensors: a transmitter at the airport reference point sees 8 of 8"]),
    ("AR-002 siting v2: 10 sensors keep depth 6 after a loss", ["siting_v2.py", DEM, "7"],
     [r"10 sensors:\n.*\n\s+depth-first\s+depth\s+7, after worst loss\s+6"]),
    ("AR-003 Austin: threshold 12:40:28, Southwest first seen 12:40:56, 0 alerts", ["case_kaus_2023.py"],
     [r"past the 18L threshold 12:40:28", r"SWA708 \(aa9b42\): 95 position reports, 12:40:56", r"runway alerts: 0"]),
]

failures = 0
for name, command, patterns in CHECKS:
    done = subprocess.run([sys.executable, f"scripts/{command[0]}", *command[1:]], check=False, cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    missing = [p for p in patterns if not re.search(p, done.stdout)]
    ok = done.returncode == 0 and not missing
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"  (exit {done.returncode}, not found: {missing})"), flush=True)

print("all match" if failures == 0 else f"{failures} of {len(CHECKS)} checks failed")
sys.exit(1 if failures else 0)
