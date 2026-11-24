"""Feed health per cached hour: seconds when most tracked aircraft went silent together.

    uv run python scripts/feed_health.py

Reads every coverage_ksyr_* and coverage_wide_* cache in data/. Prints outage seconds, the longest
run, and OK / DEGRADED / OFFLINE against the 99.9% budget (3.6 s per hour).
"""

from itertools import pairwise
from pathlib import Path

import pandas as pd

from surveillance_lab.integrity.health import AVAILABILITY, health_state, outage_seconds

DATA = Path(__file__).resolve().parent.parent / "data"


def longest_run(seconds: list) -> int:
    longest = run = 1 if seconds else 0
    for a, b in pairwise(seconds):
        run = run + 1 if b - a == 1 else 1
        longest = max(longest, run)
    return longest


print(f"budget: {(1 - AVAILABILITY) * 3_600:.1f} s per hour (99.9%)")
print("cache                       aircraft  outage s  longest  state     outage times (UTC)")
for path in sorted(DATA.glob("coverage_*_*.csv")):
    frame = pd.read_csv(path).dropna(subset=["lastcontact"])
    seconds = outage_seconds(zip(frame["time"], frame["icao24"], frame["lastcontact"]))
    period = int(frame["time"].max() - frame["time"].min() + 1)
    when = ", ".join(pd.to_datetime(s, unit="s").strftime("%H:%M:%S") for s in seconds[:4])
    more = f" (+{len(seconds) - 4} more)" if len(seconds) > 4 else ""
    print(f"{path.stem:27s} {frame['icao24'].nunique():8d}  {len(seconds):8d}  {longest_run(seconds):7d}  "
          f"{health_state(len(seconds), period):8s}  {when}{more}")
