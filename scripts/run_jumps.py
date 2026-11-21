"""Run the impossible-jump check on one hour of real OpenSky data around KSYR.

Downloads state vectors for one hour (rule-safe query), keeps a local copy in data/, then
reports every aircraft with a position report above MAX_GROUND_SPEED_MPS.

    uv run python scripts/run_jumps.py 2026-11-14T15
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

from pyopensky.trino import Trino

from surveillance_lab.integrity.kinematics import MAX_GROUND_SPEED_MPS, implausible_jumps
from surveillance_lab.opensky import KSYR_BOX, build_query

DATA = Path(__file__).resolve().parent.parent / "data"


def main(hour_text: str) -> None:
    start = datetime.strptime(hour_text, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
    cache = DATA / f"state_vectors_ksyr_{start:%Y%m%dT%H}.csv"

    if cache.exists():
        import pandas as pd

        frame = pd.read_csv(cache)
    else:
        sql = build_query(
            "state_vectors_data4",
            ["time", "icao24", "callsign", "lat", "lon", "baroaltitude", "onground", "lastposupdate"],
            start,
            hours=1,
            box=KSYR_BOX,
        )
        frame = Trino().query(sql, cached=False)
        DATA.mkdir(exist_ok=True)
        frame.to_csv(cache, index=False)

    # State vectors repeat the last known position every second; lastposupdate is the time of
    # the actual position report, so one row per report is kept.
    reports = frame.dropna(subset=["lat", "lon", "lastposupdate"])
    reports = reports.drop_duplicates(subset=["icao24", "lastposupdate"])

    print(f"hour {start:%Y-%m-%d %H}:00 UTC, KSYR box")
    print(f"rows {len(frame)}, position reports {len(reports)}, aircraft {reports['icao24'].nunique()}")
    print(f"limit {MAX_GROUND_SPEED_MPS:.0f} m/s\n")

    flagged = 0
    for icao24, group in reports.groupby("icao24"):
        track = list(zip(group["lastposupdate"], group["lat"], group["lon"]))
        jumps = implausible_jumps(track)
        if jumps:
            flagged += 1
            callsign = str(group["callsign"].dropna().iloc[0]).strip() if group["callsign"].notna().any() else "?"
            worst = max(jump["speed_mps"] for jump in jumps)
            print(f"{icao24} {callsign:8} reports {len(track):5}  jumps {len(jumps):3}  worst {worst:10.0f} m/s")

    print(f"\naircraft with impossible jumps: {flagged} of {reports['icao24'].nunique()}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-14T15")
