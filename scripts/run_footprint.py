"""Footprint cross-check: learn on some cached hours, test on another.

    uv run python scripts/run_footprint.py 2026-11-12T03 2026-11-14T15 2026-11-19T20 [--wide]
    (first hour is tested, the rest are training; uses coverage_ksyr_* or, with --wide,
    coverage_wide_* caches from run_coverage.py; rows older than 10 s are dropped unless --stale)
"""

import sys
from pathlib import Path

import pandas as pd

from surveillance_lab.coverage import serial_list
from surveillance_lab.integrity.footprint import learn_footprints, outside_footprint
from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.opensky import KSYR_BOX, KSYR_WIDE_BOX, near_edge

DATA = Path(__file__).resolve().parent.parent / "data"
WIDE = "--wide" in sys.argv
PREFIX = "coverage_wide" if WIDE else "coverage_ksyr"
BOX = KSYR_WIDE_BOX if WIDE else KSYR_BOX
HOURS = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
MIN_RECEIVERS = 2
EDGE_MARGIN_DEG = 0.3
FRESH_ONLY = "--stale" not in sys.argv


def verdict(row, footprints, margin_cells=0):
    """Footprint verdict with the run rules: 2+ experienced receivers, not near the box edge."""
    if near_edge(row[0], row[1], BOX, EDGE_MARGIN_DEG):
        return None
    return outside_footprint(row, footprints, min_receivers=MIN_RECEIVERS, margin_cells=margin_cells)


def reports(hour_text: str) -> pd.DataFrame:
    frame = pd.read_csv(DATA / f"{PREFIX}_{hour_text.replace('-', '')}.csv")
    frame = frame.dropna(subset=["lat", "lon", "baroaltitude", "lastposupdate"])
    frame = frame.drop_duplicates(subset=["icao24", "lastposupdate"])
    if FRESH_ONLY:
        frame = frame[[is_fresh(t, c, p) for t, c, p in zip(frame["time"], frame["lastcontact"], frame["lastposupdate"])]]
    return frame[frame["onground"] == False].assign(serials=lambda f: f["serials"].map(serial_list))  # noqa: E712


def rows(frame: pd.DataFrame):
    return zip(frame["lat"], frame["lon"], frame["baroaltitude"], frame["serials"])


def main() -> None:
    test_hour, *train_hours = HOURS
    footprints = learn_footprints(row for hour in train_hours for row in rows(reports(hour)))
    test = reports(test_hour)
    test = test.assign(verdict=[verdict(row, footprints) for row in rows(test)])

    judged = test[test["verdict"].notna()]
    flagged = judged[judged["verdict"] == True]  # noqa: E712
    print(f"train {train_hours}, test {test_hour}")
    print(f"receivers learned {len(footprints)}, test reports {len(test)}, judged {len(judged)}, flagged {len(flagged)}")
    if len(flagged):
        summary = flagged.groupby("icao24").agg(flags=("verdict", "size"), alt=("baroaltitude", "median"))
        summary["share_of_aircraft"] = summary["flags"] / test.groupby("icao24").size().reindex(summary.index)
        print(summary.sort_values("flags", ascending=False).head(15).round(2).to_string())


if __name__ == "__main__":
    main()
