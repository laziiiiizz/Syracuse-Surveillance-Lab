"""Altitude cross-check on one real hour around KSYR.

    uv run python scripts/run_altitude.py 2026-11-14T15
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from pyopensky.trino import Trino

from statistics import median

from surveillance_lab.integrity.altitude import fresh_readings, implausible_climbs, offset_outliers
from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.opensky import KSYR_BOX, build_query

DATA = Path(__file__).resolve().parent.parent / "data"
MIN_REPORTS = 20


def load_hour(start: datetime) -> pd.DataFrame:
    cache = DATA / f"altitude2_ksyr_{start:%Y%m%dT%H}.csv"
    if cache.exists():
        return pd.read_csv(cache)
    sql = build_query(
        "state_vectors_data4",
        ["time", "icao24", "callsign", "baroaltitude", "geoaltitude", "onground", "lastcontact", "lastposupdate"],
        start,
        hours=1,
        box=KSYR_BOX,
    )
    frame = Trino().query(sql, cached=False)
    DATA.mkdir(exist_ok=True)
    frame.to_csv(cache, index=False)
    return frame


def main(hour_text: str) -> None:
    start = datetime.strptime(hour_text, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
    frame = load_hour(start)
    airborne = frame[(frame["onground"] == False) & frame["baroaltitude"].notna() & frame["geoaltitude"].notna()]  # noqa: E712
    mode = sys.argv[2] if len(sys.argv) > 2 else "age"
    if mode == "age":
        keep = [is_fresh(t, c, p) for t, c, p in zip(airborne["time"], airborne["lastcontact"], airborne["lastposupdate"])]
        airborne = airborne[keep]

    climb_flags = []
    for icao24, group in airborne.drop_duplicates(subset=["icao24", "lastposupdate"]).groupby("icao24"):
        for row in implausible_climbs(list(zip(group["lastposupdate"], group["baroaltitude"]))):
            climb_flags.append((icao24, row))
    for icao24, row in climb_flags:
        print(f"CLIMB {icao24} t={row['time']:.0f} altitude {row['altitude_m']:.0f} m rate {row['rate_mps']:.0f} m/s")
    print(f"climb-rate flags: {len(climb_flags)}")

    aircraft = {}
    for icao24, group in airborne.groupby("icao24"):
        readings = list(zip(group["time"], group["baroaltitude"], group["geoaltitude"]))
        if mode == "changed":
            readings = fresh_readings(readings)
        if len(readings) >= MIN_REPORTS:
            aircraft[icao24] = (median(b for _, b, _ in readings), median(g - b for _, b, g in readings))

    offsets = pd.Series([offset for _, offset in aircraft.values()])
    print(f"hour {start:%Y-%m-%d %H}:00 UTC, aircraft with {MIN_REPORTS}+ airborne reports: {len(aircraft)}")
    if len(offsets):
        print(f"geo - baro offset (m): min {offsets.min():.0f}, median {offsets.median():.0f}, max {offsets.max():.0f}")
    for row in offset_outliers(aircraft):
        callsign = frame.loc[frame["icao24"] == row["icao24"], "callsign"].dropna()
        name = str(callsign.iloc[0]).strip() if len(callsign) else "?"
        print(
            f"FLAG {row['icao24']} {name:8} baro {row['baro_m']:6.0f} m  offset {row['offset_m']:5.0f} m  "
            f"neighbours {row['neighbour_offset_m']:5.0f} m (n={row['neighbours']})  "
            f"deviation {row['deviation_m']:5.0f} m  limit {row['limit_m']:4.0f} m"
        )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-14T15")
