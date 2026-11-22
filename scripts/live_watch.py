"""Watch live traffic over KSYR: poll OpenSky anonymously and flag impossible jumps as they arrive.

    uv run python scripts/live_watch.py 300 15
    (duration seconds, poll interval seconds)
"""

import sys
import time
from datetime import datetime, timezone

from surveillance_lab.live import Tracker, fetch_states, parse_states
from surveillance_lab.opensky import KSYR_BOX

duration = int(sys.argv[1]) if len(sys.argv) > 1 else 300
interval = int(sys.argv[2]) if len(sys.argv) > 2 else 15

tracker = Tracker()
end = time.monotonic() + duration
polls = flags = 0
latencies = []
while time.monotonic() < end:
    started = time.monotonic()
    payload, wait = fetch_states(KSYR_BOX)
    elapsed = time.monotonic() - started
    if payload is None:
        print(f"rate-limited, waiting {wait} s")
        time.sleep(wait)
        continue
    polls += 1
    everything = parse_states(payload)
    reports = parse_states(payload, fresh_only=True)
    if reports:
        latencies.append(payload["time"] - min(r["time"] for r in reports))
    new = tracker.update(reports)
    flags += len(new)
    stamp = datetime.fromtimestamp(payload["time"], timezone.utc).strftime("%H:%M:%S")
    print(f"{stamp} UTC  aircraft {len(everything):3d}  fresh {len(reports):3d}  request {elapsed * 1000:5.0f} ms  new flags {len(new)}")
    for row in new:
        print(f"  FLAG {row['icao24']} t={row['time']} speed {row['speed_mps']:.0f} m/s")
    time.sleep(max(0.0, interval - (time.monotonic() - started)))

print(f"\npolls {polls}, aircraft seen {len(tracker.tracks)}, flags {flags}")
if latencies:
    print(f"oldest position age per poll (s): median {sorted(latencies)[len(latencies) // 2]}, max {max(latencies)}")
