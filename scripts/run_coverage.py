"""Receiver redundancy by altitude over KSYR for one real hour.

    uv run python scripts/run_coverage.py 2026-11-14T15
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from pyopensky.trino import Trino

from surveillance_lab.coverage import redundancy_by_band, serial_list
from surveillance_lab.opensky import KSYR_BOX, KSYR_WIDE_BOX, build_query

DATA = Path(__file__).resolve().parent.parent / "data"


def load_hour(start: datetime, wide: bool = False) -> pd.DataFrame:
    cache = DATA / f"coverage_{'wide' if wide else 'ksyr'}_{start:%Y%m%dT%H}.csv"
    if cache.exists():
        return pd.read_csv(cache)
    sql = build_query(
        "state_vectors_data4",
        ["time", "icao24", "lat", "lon", "baroaltitude", "onground", "lastcontact", "lastposupdate", "serials"],
        start,
        hours=1,
        box=KSYR_WIDE_BOX if wide else KSYR_BOX,
    )
    frame = Trino().query(sql, cached=False)
    DATA.mkdir(exist_ok=True)
    frame.to_csv(cache, index=False)
    return frame


def main(hour_text: str) -> None:
    start = datetime.strptime(hour_text, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
    frame = load_hour(start, wide="--wide" in sys.argv)
    reports = frame.dropna(subset=["lastposupdate"]).drop_duplicates(subset=["icao24", "lastposupdate"])
    reports = reports[reports["onground"] == False]  # noqa: E712
    pairs = list(zip(reports["baroaltitude"], reports["serials"].map(lambda v: len(serial_list(v)))))

    all_serials = set()
    for value in frame["serials"]:
        all_serials.update(serial_list(value))

    print(f"hour {start:%Y-%m-%d %H}:00 UTC, airborne reports {len(pairs)}, receivers {len(all_serials)}")
    print(" band (m)  reports  heard  2+ rx  4+ rx")
    for row in redundancy_by_band(pairs).values():
        print(f"{row['band_m']:8d}  {row['reports']:7d}  {row['heard']:5.0%}  {row['two_plus']:5.0%}  {row['four_plus']:5.0%}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-14T15")
