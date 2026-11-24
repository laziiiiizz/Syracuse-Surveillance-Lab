"""KSYR siting v2: coverage depth and single-sensor loss over USGS terrain.

    uv run python scripts/siting_v2.py data/dem/USGS_1_n44w077_20260316.tif

For 6, 8, 10 and 12 sensors, compares the HDOP-first layout (run_placement_terrain.py) with a
depth-first layout that tries to put 6 sensors on every target (6+ are needed to name a faulty
receiver). For each: depth, depth after the worst single loss, worst HDOP before and after it.
"""

import sys

from run_placement import candidates, targets

from surveillance_lab.mlat.geometry import greedy_placement, hdop, placement_score
from surveillance_lab.mlat.resilience import depth, losing_one, place_for_depth
from surveillance_lab.terrain import line_of_sight, load_dem

MAST_M = 10.0
DEPTH_GOAL = int(sys.argv[2]) if len(sys.argv) > 2 else 6
dem = load_dem(sys.argv[1])
visible = {
    (site, target): line_of_sight(dem, (site[0], site[1], MAST_M), (target[0], target[1], target[2] - dem.elevation(target[0], target[1])))
    for site in candidates
    for target in targets
}


def sees(site, target):
    return visible[(site, target)]


def worst_hdop(sites):
    return max(hdop(target, [s for s in sites if sees(s, target)]) for target in targets)


def worst_after_loss(sites):
    return max(worst_hdop([s for s in sites if s != lost]) for lost in sites)


def describe(name, sites):
    deep = sum(1 for target in targets if sum(sees(s, target) for s in sites) >= DEPTH_GOAL)
    after, _ = losing_one(sites, targets, sees)
    print(f"  {name:12s} depth {depth(sites, targets, sees):2d}, after worst loss {after:2d} | "
          f"targets with {DEPTH_GOAL}+ sensors {deep:2d}/{len(targets)} | "
          f"worst HDOP {worst_hdop(sites):5.2f}, after worst loss {worst_after_loss(sites):6.2f}")


print(f"\n{len(targets)} targets, {len(candidates)} candidate sites, sight lines {sum(visible.values())}/{len(visible)}")
for count in (6, 8, 10, 12):
    print(f"{count} sensors:")
    describe("HDOP-first", greedy_placement(candidates, targets, count, sees=sees))
    describe("depth-first", place_for_depth(candidates, targets, count, sees, DEPTH_GOAL,
                                            tie_break=lambda sites: placement_score(sites, targets, sees)))
