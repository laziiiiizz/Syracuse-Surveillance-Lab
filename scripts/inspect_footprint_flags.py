"""Where are the footprint flags, and how many receivers heard each one?

    uv run python scripts/inspect_footprint_flags.py 2026-11-19T20 2026-11-12T03 2026-11-14T15 --wide
"""

from run_footprint import HOURS, reports, rows

from surveillance_lab.integrity.footprint import (
    cell_of,
    learn_footprints,
    outside_footprint,
)
from surveillance_lab.opensky import KSYR_WIDE_BOX

test_hour, *train_hours = HOURS
footprints = learn_footprints(row for hour in train_hours for row in rows(reports(hour)))
test = reports(test_hour)
flags = [row for row in rows(test) if outside_footprint(row, footprints) is True]

edge = sum(
    min(lat - KSYR_WIDE_BOX.lat_min, KSYR_WIDE_BOX.lat_max - lat, lon - KSYR_WIDE_BOX.lon_min, KSYR_WIDE_BOX.lon_max - lon) < 0.3
    for lat, lon, _, _ in flags
)
one_receiver = sum(len(serials) == 1 for *_, serials in flags)
learned = sum(all(s in footprints for s in serials) for *_, serials in flags)
print(f"flags {len(flags)}: within 0.3 deg of the box edge {edge}, heard by 1 receiver {one_receiver}, all receivers known {learned}")
for lat, lon, alt, serials in flags[:8]:
    counts = [footprints[s]["reports"] if s in footprints else 0 for s in serials]
    print(f"  {lat:7.3f} {lon:8.3f} {alt:6.0f} m  receivers {serials}  training reports {counts}  cell {cell_of(lat, lon, alt)}")
