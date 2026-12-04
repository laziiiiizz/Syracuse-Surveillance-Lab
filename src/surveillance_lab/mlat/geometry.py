"""Receiver geometry: horizontal dilution of precision (HDOP) for TDOA and sensor placement.

HDOP multiplies the range-measurement noise into horizontal position error:
    position error ~ HDOP x range noise.
Model: independent range-difference errors against the first receiver, altitude known.
"""

import itertools
import math

import numpy as np

from surveillance_lab.mlat.solver import MIN_FIX_RECEIVERS, ecef

# Below this the receivers lie on one line as seen from the target, and HDOP has no finite value.
SINGULAR_DET = 1e-12


def hdop(target: tuple[float, float, float], receivers: list[tuple[float, float, float]]) -> float:
    """HDOP at `target` (lat, lon, alt) for `receivers`; inf with fewer than 3 or a degenerate layout."""
    if len(receivers) < MIN_FIX_RECEIVERS:
        return math.inf
    lat, lon = math.radians(target[0]), math.radians(target[1])
    east = np.array([-math.sin(lon), math.cos(lon), 0.0])
    north = np.array([-math.sin(lat) * math.cos(lon), -math.sin(lat) * math.sin(lon), math.cos(lat)])

    position = np.array(ecef(*target))
    directions = []
    for receiver in receivers:
        offset = np.array(ecef(*receiver)) - position
        directions.append(offset / np.linalg.norm(offset))
    rows = [[(d - directions[0]) @ east, (d - directions[0]) @ north] for d in directions[1:]]

    normal = np.array(rows).T @ np.array(rows)
    if abs(np.linalg.det(normal)) < SINGULAR_DET:
        return math.inf
    return float(math.sqrt(np.trace(np.linalg.inv(normal))))


def mean_hdop(receivers, targets) -> float:
    """Mean HDOP over `targets`; inf if any target cannot be fixed."""
    values = [hdop(target, receivers) for target in targets]
    return math.inf if any(math.isinf(v) for v in values) else float(np.mean(values))


def placement_score(receivers, targets, sees=None) -> tuple[int, float]:
    """(targets without a usable fix, mean HDOP over the others); lower is better.

    `sees(site, target)` says whether a site has line of sight to a target (terrain.line_of_sight);
    without it every site sees every target. Each target uses only the sites that see it.
    """
    values = []
    for target in targets:
        visible = receivers if sees is None else [r for r in receivers if sees(r, target)]
        values.append(hdop(target, visible))
    covered = [v for v in values if not math.isinf(v)]
    return len(values) - len(covered), float(np.mean(covered)) if covered else math.inf


def greedy_placement(candidates, targets, count: int, sees=None) -> list:
    """Best 3 sites by exhaustive search, grow greedily, then swap sites while the score improves.

    The score puts coverage first, then mean HDOP (placement_score).
    """

    def score(sites):
        return placement_score(list(sites), targets, sees)

    chosen = list(min(itertools.combinations(candidates, 3), key=score))
    while len(chosen) < count:
        remaining = [c for c in candidates if c not in chosen]
        chosen.append(min(remaining, key=lambda site: score(chosen + [site])))

    best = score(chosen)
    improved = True
    while improved:
        improved = False
        for index, site in itertools.product(range(len(chosen)), candidates):
            if site in chosen:
                continue
            trial = chosen[:index] + [site] + chosen[index + 1 :]
            value = score(trial)
            missed, mean = value
            best_missed, best_mean = best
            # Fewer unseen targets wins; on a tie, a clearly lower mean HDOP (not float noise).
            if missed < best_missed or (missed == best_missed and mean < best_mean - 1e-9):
                chosen, best, improved = trial, value, True
    return chosen
