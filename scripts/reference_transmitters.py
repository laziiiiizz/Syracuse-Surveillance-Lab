"""Reference transmitters for the terrain-aware KSYR layouts: how many, and where?

    uv run python scripts/reference_transmitters.py data/dem/USGS_1_n44w077_20260316.tif

Rebuilds the 6- and 8-sensor layouts of run_placement_terrain.py, then checks which sensors each
candidate transmitter site can see over the USGS terrain. Candidate sites: the 25 airfield points
and the 24 sensor candidate sites, all on 10 m masts.
"""

import sys

from run_placement import ARP, candidates, surface, targets

from surveillance_lab.integrity.drift import bearing_deg
from surveillance_lab.integrity.kinematics import distance_m
from surveillance_lab.mlat.geometry import greedy_placement
from surveillance_lab.mlat.sync import cover_with_references
from surveillance_lab.terrain import line_of_sight, load_dem

MAST_M = 10.0
dem = load_dem(sys.argv[1])


def on_mast(site):
    return (site[0], site[1], MAST_M)


def sees(site, target):
    return line_of_sight(dem, on_mast(site), (target[0], target[1], target[2] - dem.elevation(target[0], target[1])))


transmitter_sites = [(lat, lon, MAST_M) for lat, lon, _ in surface] + candidates
print(f"\nreference transmitter candidates: {len(transmitter_sites)} (25 on the airfield, 24 off it)")
for count in (6, 8):
    sensors = greedy_placement(candidates, targets, count, sees=sees)
    seen_from = {
        site: {sensor for sensor in sensors if line_of_sight(dem, on_mast(site), on_mast(sensor))}
        for site in transmitter_sites
    }
    at_airport = seen_from[transmitter_sites[0]]
    print(f"\n{count} sensors: a transmitter at the airport reference point sees {len(at_airport)} of {count}")
    best = max(transmitter_sites, key=lambda site: len(seen_from[site]))
    print(f"  best single site sees {len(seen_from[best])} of {count} ({distance_m(*ARP, best[0], best[1]):,.0f} m from the ARP)")
    for each_sees in (1, 2):
        chosen = cover_with_references(sensors, seen_from, each_sees)
        if chosen is None:
            print(f"  every sensor seeing {each_sees}: impossible, a sensor sees too few candidate sites")
            continue
        where = ", ".join(f"{distance_m(*ARP, s[0], s[1]):,.0f} m at {bearing_deg(*ARP, s[0], s[1]):.0f} deg" for s in chosen)
        print(f"  every sensor seeing {each_sees}: {len(chosen)} transmitter(s) at {where}")
