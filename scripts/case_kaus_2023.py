"""Austin 2023-02-04: what crowd-sourced ADS-B saw of FedEx 1432 and Southwest 708 on runway 18L.

    uv run python scripts/case_kaus_2023.py

One hour (12-13Z, 06-07 CST), small box around KAUS, from OpenSky state vectors; cached in data/.
Replays the hour second by second through the runway-occupancy logic and prints what it could and
could not see. Incident facts (runway, clearances, 150-170 ft) are from the NTSB, not from this data.
"""

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from surveillance_lab.opensky import Box, build_query
from surveillance_lab.surface.runway import (
    KAUS_18L,
    conflict,
    on_runway,
    on_short_final,
    runway_position,
)

DATA = Path(__file__).resolve().parent.parent / "data"
CACHE = DATA / "state_vectors_kaus_20230204T12.csv"
KAUS_BOX = Box(lat_min=30.10, lat_max=30.30, lon_min=-97.80, lon_max=-97.55)
START = datetime(2023, 2, 4, 12, tzinfo=UTC)
COLUMNS = ["time", "icao24", "callsign", "lat", "lon", "baroaltitude", "geoaltitude", "onground",
           "velocity", "heading", "vertrate", "lastcontact", "lastposupdate", "serials"]
FEDEX, SOUTHWEST = "a30ffd", "aa9b42"
MAX_AGE_S = 5.0


def load() -> pd.DataFrame:
    if not CACHE.exists():
        from pyopensky.trino import Trino

        Trino().query(build_query("state_vectors_data4", COLUMNS, START, hours=1, box=KAUS_BOX),
                      cached=False).to_csv(CACHE, index=False)
    return pd.read_csv(CACHE)


def clock(seconds: float) -> str:
    return pd.to_datetime(seconds, unit="s").strftime("%H:%M:%S")


def reports(frame: pd.DataFrame, icao24: str) -> pd.DataFrame:
    track = frame[frame["icao24"] == icao24].dropna(subset=["lat", "lon", "geoaltitude"])
    track = track.drop_duplicates(subset=["lastposupdate"]).sort_values("lastposupdate").copy()
    track["height_m"] = track["geoaltitude"] - KAUS_18L.elevation_m
    along_across = [runway_position(KAUS_18L, lat, lon) for lat, lon in zip(track["lat"], track["lon"])]
    track["along_m"] = [a for a, _ in along_across]
    track["receivers"] = track["serials"].fillna("").str.count(",") + track["serials"].notna()
    return track


frame = load()
fedex, southwest = reports(frame, FEDEX), reports(frame, SOUTHWEST)
print(f"OpenSky {START:%Y-%m-%d %H}Z, KAUS box: {len(frame)} rows, {frame['icao24'].nunique()} aircraft, "
      f"rows marked on the ground: {int(frame['onground'].sum())}")

print(f"\nFDX1432 ({FEDEX}): {len(fedex)} position reports, {clock(fedex['lastposupdate'].min())}-{clock(fedex['lastposupdate'].max())}")
final = fedex[[on_short_final(KAUS_18L, r.lat, r.lon, r.height_m) for r in fedex.itertuples()]]
print(f"  on 2 NM final to runway 18L from {clock(final['lastposupdate'].min())}")
crossing = fedex[fedex["along_m"] >= 0].iloc[0]
print(f"  first report past the 18L threshold {clock(crossing.lastposupdate)}, {crossing.along_m:.0f} m along, "
      f"{crossing.height_m:.0f} m above the runway (GNSS altitude, 25 ft steps)")
after = fedex[fedex["lastposupdate"] > crossing.lastposupdate].iloc[0]
print(f"  next report {after.lastposupdate - crossing.lastposupdate:.0f} s later at {clock(after.lastposupdate)}: "
      f"{after.along_m:.0f} m along, climbing {after.vertrate:.1f} m/s (the go-around)")

print(f"\nSWA708 ({SOUTHWEST}): {len(southwest)} position reports, {clock(southwest['lastposupdate'].min())}-{clock(southwest['lastposupdate'].max())}")
first = southwest.iloc[0]
print(f"  first report {first.along_m:.0f} m down runway 18L, {first.height_m:.0f} m up, "
      f"{first.velocity:.0f} m/s, heard by {first.receivers} receivers; no report from the taxiway or the takeoff roll")

print("\nrunway-occupancy logic, replayed second by second on this data:")
alerts = []
for second in range(int(frame["time"].min()), int(frame["time"].max()) + 1):
    seen = {}
    for name, track in (("FDX1432", fedex), ("SWA708", southwest)):
        recent = track[(track["lastposupdate"] <= second) & (track["lastposupdate"] > second - MAX_AGE_S)]
        if len(recent):
            last = recent.iloc[-1]
            seen[name] = (last.lat, last.lon, last.height_m)
    found = conflict(KAUS_18L, seen)
    if found:
        alerts.append((second, found))
occupied = [r for r in southwest.itertuples() if on_runway(KAUS_18L, r.lat, r.lon, r.height_m)]
print(f"  SWA708 reports that place it on the runway: {len(occupied)}")
print(f"  runway alerts: {len(alerts)}" + (f", first at {clock(alerts[0][0])}" if alerts else
      " (the logic never had Southwest on the runway while FedEx was on final)"))
print("\nNTSB (AIR-24-02): both airplanes on runway 18L; FedEx began the go-around as it crossed the threshold with")
print("Southwest 1,020 ft down the runway; closest point 150-170 ft; the tower had no surface detection equipment.")
