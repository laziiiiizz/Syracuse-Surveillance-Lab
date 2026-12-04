"""Sensor clock offsets from aircraft of opportunity.

For a reception with a known aircraft position, the pair error
    e_ij = c (t_i - t_j) - (range_i - range_j)
equals offset_i - offset_j (metres) when sensor clocks differ by a constant. Offsets are solved
relative to one anchor sensor with median updates, so outlier receptions have little effect.
"""

from collections import defaultdict, deque
from statistics import median

ITERATIONS = 30


def sensor_offsets(pair_errors, anchor: int) -> dict[int, float]:
    """Offset in metres per sensor connected to `anchor`, from (sensor_i, sensor_j, e_ij) tuples."""
    # Each sensor's neighbours: (other sensor, pair error seen from this sensor's side).
    links_by_sensor = defaultdict(list)
    for sensor_i, sensor_j, error in pair_errors:
        links_by_sensor[sensor_i].append((sensor_j, error))
        links_by_sensor[sensor_j].append((sensor_i, -error))

    # Breadth-first from the anchor, so every sensor is solved after a neighbour that has an offset.
    order, seen, queue = [], {anchor}, deque([anchor])
    while queue:
        sensor = queue.popleft()
        order.append(sensor)
        for other, _ in links_by_sensor[sensor]:
            if other not in seen:
                seen.add(other)
                queue.append(other)

    offsets = {anchor: 0.0}
    for _ in range(ITERATIONS):
        for sensor in order[1:]:
            values = [error + offsets[other] for other, error in links_by_sensor[sensor] if other in offsets]
            if values:
                offsets[sensor] = median(values)
    return offsets
