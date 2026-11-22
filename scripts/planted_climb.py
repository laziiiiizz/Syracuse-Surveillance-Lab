"""Plant altitude spikes in real tracks and check the climb check finds exactly them.

    uv run python scripts/planted_climb.py 2026-11-19T20 --wide

One report per track is raised by a fixed amount. Found = a flag at that report; extra = any
other flag on the planted track that the clean track does not have.
"""

import random

from run_footprint import HOURS, reports

from surveillance_lab.integrity.altitude import implausible_climbs

SPIKES_M = (50, 100, 300, 1_000)
SAMPLE = 200

frame = reports(HOURS[0])
tracks = [
    sorted(zip(group["lastposupdate"], group["baroaltitude"]))
    for _, group in frame.groupby("icao24")
    if len(group) >= 20
]
rng = random.Random(5)
sample = rng.sample(tracks, min(SAMPLE, len(tracks)))
baseline = sum(len(implausible_climbs(track)) for track in sample)
print(f"hour {HOURS[0]}: tracks {len(sample)}, flags on clean tracks {baseline}")

for spike in SPIKES_M:
    found = extra = 0
    for track in sample:
        index = rng.randrange(5, len(track) - 5)
        planted = list(track)
        time, altitude = planted[index]
        planted[index] = (time, altitude + spike)
        clean = {flag["time"] for flag in implausible_climbs(track)}
        flags = {flag["time"] for flag in implausible_climbs(planted)}
        found += time in flags
        extra += len(flags - clean - {time})
    print(f"spike {spike:5d} m: found {found}/{len(sample)}, extra flags {extra}")
