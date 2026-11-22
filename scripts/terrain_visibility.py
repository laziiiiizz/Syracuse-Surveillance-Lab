"""Which KSYR candidate sensor sites can see the airfield surface over real terrain?

    uv run python scripts/terrain_visibility.py data/dem/USGS_1_n44w077_20260316.tif

Same candidates and surface targets as run_placement.py: a 10 m mast at each site, targets 5 m
above ground. The placement model assumes flat ground; this shows where that is wrong.
"""

import sys

from run_placement import candidates, surface

from surveillance_lab.terrain import line_of_sight, load_dem

MAST_M = 10.0
TARGET_M = 5.0

dem = load_dem(sys.argv[1])
print(f"KSYR reference point ground {dem.elevation(43.111, -76.106):.1f} m (published 421 ft = 128.3 m)")
blocked_sites = 0
for lat, lon, _ in candidates:
    seen = sum(line_of_sight(dem, (lat, lon, MAST_M), (t_lat, t_lon, TARGET_M)) for t_lat, t_lon, _ in surface)
    blocked_sites += seen < len(surface)
    print(f"  site {lat:.4f},{lon:.4f} ground {dem.elevation(lat, lon):6.1f} m: sees {seen:2d}/{len(surface)} surface targets")
print(f"sites with at least one surface target hidden by terrain: {blocked_sites}/{len(candidates)}")
