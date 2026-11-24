"""Tickets for every finding in the cached wide-box hours: jumps, climbs and feed outages.

    uv run python scripts/make_tickets.py

Writes data/tickets_wide.csv and prints one line per ticket plus a count per category.
"""

from collections import Counter
from itertools import groupby
from pathlib import Path

import pandas as pd

from surveillance_lab.integrity.altitude import implausible_climbs, sustained_climbs
from surveillance_lab.integrity.common_mode import split_common_mode
from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.integrity.health import outage_seconds
from surveillance_lab.integrity.kinematics import (
    distance_m,
    implausible_jumps,
    stale_position,
    sustained_jumps,
)
from surveillance_lab.integrity.tickets import classify

DATA = Path(__file__).resolve().parent.parent / "data"
HOUR_EDGE_S = 10.0


def speed(a, b) -> float:
    return distance_m(a[1], a[2], b[1], b[2]) / max(b[0] - a[0], 1e-3)


def fresh_reports(frame: pd.DataFrame) -> pd.DataFrame:
    air = frame.dropna(subset=["lat", "lon", "lastposupdate"])
    air = air[air["onground"] == False]
    fresh = [is_fresh(t, c, p) for t, c, p in zip(air["time"], air["lastcontact"], air["lastposupdate"])]
    return air[fresh].drop_duplicates(subset=["icao24", "lastposupdate"])


def hour_findings(frame: pd.DataFrame) -> list[dict]:
    start, end = frame["time"].min(), frame["time"].max()
    findings = []
    for icao24, group in fresh_reports(frame).groupby("icao24"):
        track = list(zip(group["lastposupdate"], group["lat"], group["lon"]))
        times = [report[0] for report in track]
        for jump in implausible_jumps(track):
            i = times.index(jump["time"])
            inside = 0 < i < len(track) - 1
            stale = inside and stale_position(track[i - 1], track[i], track[i + 1])
            steps = [speed(track[j], track[j + 1]) for j in (i - 1, i) if 0 <= j < len(track) - 1]
            findings.append({"kind": "jump", "icao24": icao24, "time": jump["time"], "stale": stale,
                             "evidence": "speed in / out " + " / ".join(f"{s:.0f}" for s in steps) + " m/s"})
        for jump in sustained_jumps(track):
            findings.append({"kind": "jump", "icao24": icao24, "time": jump["time"], "stale": False,
                             "evidence": f"{jump['speed_mps']:.0f} m/s held over 10 s"})
        heights = group.dropna(subset=["baroaltitude"])
        altitudes = list(zip(heights["lastposupdate"], heights["baroaltitude"]))
        for climb in implausible_climbs(altitudes):
            findings.append({"kind": "climb", "icao24": icao24, "time": climb["time"], "stale": False,
                             "evidence": f"{climb['rate_mps']:.0f} m/s vertical"})
        for climb in sustained_climbs(altitudes):
            findings.append({"kind": "climb", "icao24": icao24, "time": climb["time"], "stale": False,
                             "evidence": f"{climb['rate_mps']:.0f} m/s vertical held over 10 s"})
    _, common = split_common_mode([(f["icao24"], f["time"]) for f in findings if f["kind"] == "jump"])
    common = set(common)
    per_aircraft = Counter(f["icao24"] for f in findings)
    for f in findings:
        f["common_mode"] = (f["icao24"], f["time"]) in common
        f["near_hour_edge"] = f["time"] - start < HOUR_EDGE_S or end - f["time"] < HOUR_EDGE_S
        f["flags_on_aircraft"] = per_aircraft[f["icao24"]]
    seconds = outage_seconds(zip(frame["time"], frame["icao24"], frame["lastcontact"]))
    for _, run in groupby(enumerate(seconds), key=lambda pair: pair[1] - pair[0]):
        run = [second for _, second in run]
        findings.append({"kind": "outage", "icao24": "-", "time": run[0], "stale": False, "common_mode": False,
                         "near_hour_edge": False, "flags_on_aircraft": 0,
                         "evidence": f"{len(run)} s with most tracked aircraft silent"})
    return findings


tickets = []
for path in sorted(DATA.glob("coverage_wide_*.csv")):
    frame = pd.read_csv(path).dropna(subset=["lastcontact"])
    for finding in hour_findings(frame):
        tickets.append({"hour": path.stem[-11:], **finding, **classify(finding)})

table = pd.DataFrame(tickets)
table.to_csv(DATA / "tickets_wide.csv", index=False)
for t in table.itertuples():
    when = pd.to_datetime(t.time, unit="s").strftime("%Y-%m-%d %H:%M:%S")
    print(f"{when}  {t.icao24:6s} {t.kind:6s} {t.category:12s} {t.severity:6s} {t.evidence}")
print("\ntickets per category:", dict(Counter(table["category"])))
