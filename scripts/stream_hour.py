"""Replay one cached KSYR hour report by report, as a live system would see it.

    uv run python scripts/stream_hour.py 2026-11-14T15

The batch run (analyze_hour.py) judges each report knowing the whole hour. Here each report gets
the verdict it would get on arrival, from the reports of its aircraft up to that moment only (the
last WINDOW_S seconds), and again after each of the next few reports. The output compares those
with the batch verdicts in data/verdicts_ksyr_<hour>.csv and times the work per report.
"""

import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from surveillance_lab.coverage import serial_list
from surveillance_lab.integrity.altitude import (
    above_ceiling,
    implausible_climbs,
    sustained_climbs,
)
from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.integrity.kinematics import implausible_jumps, sustained_jumps
from surveillance_lab.integrity.verdict import INVALID, report_verdict

DATA = Path(__file__).resolve().parent.parent / "data"
WINDOW_S = 60.0
LOOK_AHEAD = 3
CONFIRM_AFTER = 2  # evaluations in a row: on arrival and after the next report


def failed_checks(history: list, report) -> list[str]:
    """Checks `report` fails, judged from `history` (fresh reports of its aircraft, oldest first)."""
    positions = [(r.lastposupdate, r.lat, r.lon) for r in history]
    altitudes = [(r.lastposupdate, r.baroaltitude) for r in history]
    jumps = {j["time"] for j in implausible_jumps(positions) + sustained_jumps(positions)}
    climbs = {c["time"] for c in implausible_climbs(altitudes) + sustained_climbs(altitudes)}
    return [name for name, hit in (
        ("jump", report.lastposupdate in jumps),
        ("climb", report.lastposupdate in climbs),
        ("ceiling", above_ceiling(report.baroaltitude)),
    ) if hit]


def settled(entry, final: dict) -> str:
    """After how many more reports the streamed verdict matched the batch verdict for good."""
    report, verdicts = entry
    target = final.get((report.icao24, round(report.lastposupdate, 3)))
    later = next((k for k in range(len(verdicts)) if all(v == target for v in verdicts[k:])), None)
    return "never within look-ahead" if later is None else f"after {later} more reports"


def main(hour: str) -> None:
    frame = pd.read_csv(DATA / f"coverage_ksyr_{hour.replace('-', '')}.csv")
    frame = frame.dropna(subset=["lat", "lon", "baroaltitude", "lastposupdate"])
    frame = frame[frame["onground"] == False].sort_values("time")
    frame = frame.drop_duplicates(subset=["icao24", "lastposupdate"], keep="first")
    frame = frame.assign(serials=frame["serials"].map(serial_list)).sort_values("lastposupdate")
    batch = pd.read_csv(DATA / f"verdicts_ksyr_{hour.replace('-', '')}.csv")
    final = {(row.icao24, round(row.time, 3)): row.verdict for row in batch.itertuples()}

    history = defaultdict(list)
    pending = defaultdict(list)  # reports still being re-judged: [report, verdicts so far]
    settled_after = Counter()
    timings = []
    delayed = []
    policy = Counter()

    def note(entry):
        outcome = settled(entry, final)
        settled_after[outcome] += 1
        verdicts, target = entry[1], final.get((entry[0].icao24, round(entry[0].lastposupdate, 3)))
        # Display policies on the verdict as it changes: show Invalid whenever it is the current verdict,
        # or only once it has held for CONFIRM_AFTER evaluations in a row.
        shown_now = INVALID in verdicts
        shown_confirmed = any(all(v == INVALID for v in verdicts[k : k + CONFIRM_AFTER])
                              for k in range(len(verdicts) - CONFIRM_AFTER + 1))
        policy["at once: false Invalid shown"] += shown_now and target != INVALID
        policy["at once: real Invalid shown"] += shown_now and target == INVALID
        policy["confirmed: false Invalid shown"] += shown_confirmed and target != INVALID
        policy["confirmed: real Invalid shown"] += shown_confirmed and target == INVALID
        policy["real Invalid in batch"] += target == INVALID
        if outcome != "after 0 more reports":
            delayed.append((entry[0].icao24, entry[0].lastposupdate, outcome, entry[1]))

    for report in frame.itertuples():
        started = time.perf_counter()
        fresh = is_fresh(report.time, report.lastcontact, report.lastposupdate)
        track = history[report.icao24]
        if fresh:
            track.append(report)
            while track and report.lastposupdate - track[0].lastposupdate > WINDOW_S:
                track.pop(0)
        for entry in pending[report.icao24]:
            earlier = entry[0]
            entry[1].append(report_verdict(True, len(earlier.serials), failed_checks(track, earlier)))
        verdict = report_verdict(fresh, len(report.serials), failed_checks(track, report) if fresh else [])
        timings.append(time.perf_counter() - started)
        if fresh:
            pending[report.icao24].append([report, [verdict]])
        else:
            pending[report.icao24].append([report, [verdict] * (LOOK_AHEAD + 1)])
        done = [e for e in pending[report.icao24] if len(e[1]) > LOOK_AHEAD]
        pending[report.icao24] = [e for e in pending[report.icao24] if len(e[1]) <= LOOK_AHEAD]
        for entry in done:
            note(entry)
    # The last reports of each aircraft never get LOOK_AHEAD more; judge them on what came.
    for entries in pending.values():
        for entry in entries:
            note(entry)

    total = sum(settled_after.values())
    print(f"{hour}: {len(frame)} reports streamed, {total} compared with the batch verdicts")
    for key in sorted(settled_after):
        print(f"  final verdict {key}: {settled_after[key]} ({settled_after[key] / total:.2%})")
    for icao24, at, outcome, verdicts in delayed:
        print(f"  delayed: {icao24} at {at:.1f}, final {outcome}, verdicts on arrival and after: {verdicts}")
    print("  display: " + ", ".join(f"{k} {v}" for k, v in policy.items()))
    series = pd.Series(timings) * 1000
    print(f"  work per report: median {series.median():.2f} ms, p99 {series.quantile(0.99):.2f} ms, max {series.max():.2f} ms")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-14T15")
