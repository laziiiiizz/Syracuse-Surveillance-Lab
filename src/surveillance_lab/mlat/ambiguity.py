"""3-receiver fixes without a track: accept only when there is one solution.

Two time differences plus a known altitude can fit two positions. Solving from many start points
finds every solution the solver can reach; if all of them inside the radio horizon agree, the fix
is unique.
"""

import numpy as np

from surveillance_lab.integrity.kinematics import distance_m, moved
from surveillance_lab.mlat.solver import (
    MIN_FIX_RECEIVERS,
    locate,
    residual_rms_m,
    within_horizon,
)

START_RINGS_M = (0.0, 50_000.0, 120_000.0)
START_BEARINGS_DEG = tuple(range(0, 360, 45))
CONVERGED_M = 1.0
AGREE_M = 1_000.0


def unambiguous_fix(
    receivers: list[tuple[float, float, float]],
    times: list[float],
    altitude_m: float,
    agree_m: float = AGREE_M,
) -> tuple[float, float] | None:
    """The fix if every solution found inside the horizon agrees within `agree_m`, else None."""
    if len(receivers) < MIN_FIX_RECEIVERS:
        return None
    centre = (float(np.mean([r[0] for r in receivers])), float(np.mean([r[1] for r in receivers])))
    solutions = []
    for ring in START_RINGS_M:
        for bearing in START_BEARINGS_DEG if ring else (0,):
            fix = locate(receivers, times, altitude_m, moved(*centre, ring, bearing))
            if fix is None or not within_horizon(fix, receivers, altitude_m):
                continue
            if residual_rms_m(fix, receivers, times, altitude_m) <= CONVERGED_M:
                solutions.append(fix)
    if not solutions:
        return None
    first = solutions[0]
    if any(distance_m(*first, *other) > agree_m for other in solutions[1:]):
        return None
    return first
