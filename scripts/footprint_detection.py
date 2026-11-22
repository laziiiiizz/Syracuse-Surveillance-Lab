"""Footprint check: real flags and detection of planted position errors, per margin and distance.

    uv run python scripts/footprint_detection.py 2026-11-19T20 <training hours...> --wide

Each planted report keeps its real receivers and is moved a fixed distance in a random direction.
"No verdict" means the moved position fell in the edge band or in a cell with too little training.
"""

import random

from run_footprint import HOURS, reports, rows, verdict

from surveillance_lab.integrity.footprint import learn_footprints
from surveillance_lab.integrity.kinematics import moved

MARGINS = (0, 1, 2, 3)
OFFSETS_KM = (25, 50, 100, 200)
SAMPLE = 300

test_hour, *train_hours = HOURS
footprints = learn_footprints(row for hour in train_hours for row in rows(reports(hour)))
test = list(rows(reports(test_hour)))
print(f"train {train_hours}, test {test_hour}, receivers learned {len(footprints)}")

for margin in MARGINS:
    verdicts = [verdict(row, footprints, margin) for row in test]
    clean = [row for row, result in zip(test, verdicts) if result is False]
    line = f"margin {margin}: judged {sum(v is not None for v in verdicts)}, flagged {sum(v is True for v in verdicts)}"
    for offset in OFFSETS_KM:
        rng = random.Random(11)
        found = judged = 0
        for lat, lon, altitude, serials in rng.sample(clean, min(SAMPLE, len(clean))):
            new_lat, new_lon = moved(lat, lon, offset * 1000, rng.uniform(0, 360))
            result = verdict((new_lat, new_lon, altitude, serials), footprints, margin)
            judged += result is not None
            found += result is True
        line += f" | {offset} km {found}/{judged}"
    print(line, flush=True)
