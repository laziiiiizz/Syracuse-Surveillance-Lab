"""Planted test for the footprint check: move real reports into covered cells their receivers never heard.

    uv run python scripts/planted_footprint.py 2026-11-19T20 2026-11-12T03 2026-11-14T15
"""

import random

from run_footprint import BOX, EDGE_MARGIN_DEG, HOURS, reports, rows, verdict

from surveillance_lab.integrity.footprint import (
    BAND_M,
    CELL_DEG,
    MIN_CELL_REPORTS,
    cell_of,
    learn_footprints,
)
from surveillance_lab.opensky import near_edge

SAMPLE = 300

test_hour, *train_hours = HOURS
footprints = learn_footprints(row for hour in train_hours for row in rows(reports(hour)))
cell_totals = {}
for entry in footprints.values():
    for cell, count in entry["cells"].items():
        cell_totals[cell] = cell_totals.get(cell, 0) + count
covered = [
    cell
    for cell, count in cell_totals.items()
    if count >= MIN_CELL_REPORTS and not near_edge((cell[0] + 0.5) * CELL_DEG, (cell[1] + 0.5) * CELL_DEG, BOX, EDGE_MARGIN_DEG)
]

rng = random.Random(11)
clean = [row for row in rows(reports(test_hour)) if verdict(row, footprints) is False]
found = no_verdict = missed = skipped = 0
for lat, lon, altitude, serials in rng.sample(clean, min(SAMPLE, len(clean))):
    own = set().union(*(footprints[s]["cells"].keys() for s in serials if s in footprints))
    targets = [c for c in covered if c not in own and c[2] == cell_of(lat, lon, altitude)[2]]
    if not targets:
        skipped += 1
        continue
    cell = rng.choice(targets)
    moved = ((cell[0] + 0.5) * CELL_DEG, (cell[1] + 0.5) * CELL_DEG, (cell[2] + 0.5) * BAND_M, serials)
    result = verdict(moved, footprints)
    found += result is True
    no_verdict += result is None
    missed += result is False

print(f"planted {found + no_verdict + missed} (skipped {skipped}: no covered cell outside own footprint)")
print(f"found {found}, no verdict {no_verdict}, missed {missed}")
