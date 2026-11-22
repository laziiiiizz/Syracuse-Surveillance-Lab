"""KSYR sensor placement with terrain line of sight, compared with flat ground.

    uv run python scripts/run_placement_terrain.py data/dem/USGS_1_n44w077_20260316.tif

Same candidates and targets as run_placement.py; 10 m masts. A target counts only the sites that
see it; one seen by fewer than 3 is uncovered.
"""

import sys

from run_placement import candidates, targets

from surveillance_lab.mlat.geometry import greedy_placement, hdop, placement_score
from surveillance_lab.terrain import line_of_sight, load_dem

MAST_M = 10.0

dem = load_dem(sys.argv[1])
visibility = {}
for site in candidates:
    for target in targets:
        above_ground = target[2] - dem.elevation(target[0], target[1])
        visibility[(site, target)] = line_of_sight(dem, (site[0], site[1], MAST_M), (target[0], target[1], above_ground))


def sees(site, target):
    return visibility[(site, target)]


print(f"targets {len(targets)}, sites {len(candidates)}, pairs with line of sight {sum(visibility.values())}/{len(visibility)}")
print("sensors  flat: uncovered worst | terrain: uncovered  mean  worst  sites changed")
for count in range(4, 9):
    flat_sites = greedy_placement(candidates, targets, count)
    flat_under_terrain = placement_score(flat_sites, targets, sees)
    sites = greedy_placement(candidates, targets, count, sees=sees)
    uncovered, mean = placement_score(sites, targets, sees)
    worst = max(v for v in (hdop(t, [s for s in sites if sees(s, t)]) for t in targets) if v != float("inf"))
    changed = len(set(sites) - set(flat_sites))
    print(f"{count:7d}  flat layout on terrain: {flat_under_terrain[0]:2d} uncovered | "
          f"terrain layout: {uncovered:2d} uncovered, mean {mean:.2f}, worst {worst:.2f}, {changed} sites changed")
