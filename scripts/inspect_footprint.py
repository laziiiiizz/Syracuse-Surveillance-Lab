"""For flagged reports: was the cell seen by any receiver during training?"""

import sys

from run_footprint import reports, rows

from surveillance_lab.integrity.footprint import (
    cell_of,
    learn_footprints,
    outside_footprint,
)

test_hour, *train_hours = sys.argv[1:]
footprints = learn_footprints(row for hour in train_hours for row in rows(reports(hour)))
seen_cells = set().union(*(entry["cells"] for entry in footprints.values()))

flagged = [row for row in rows(reports(test_hour)) if outside_footprint(row, footprints)]
unseen = sum(cell_of(lat, lon, alt) not in seen_cells for lat, lon, alt, _ in flagged)
print(f"flagged {len(flagged)}: cell never seen by any receiver in training {unseen}, seen by others {len(flagged) - unseen}")
