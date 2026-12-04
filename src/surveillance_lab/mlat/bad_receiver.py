"""Name the one receiver that spoils an MLAT fix.

A bad timestamp (multipath, a clock in the wrong state) pulls the whole fix off. Least squares
spreads the error over every receiver, so the fix residual alone does not say whose it is, and it
can stay under the claim-check limit. Solving again with each receiver left out once does: leaving
out the culprit makes the rest agree far better than leaving out anyone else. Sensis used receiver
subsets the same way against multipath at ASDE-X sites.
"""

from surveillance_lab.mlat.solver import (
    MIN_LEAVE_ONE_OUT_RECEIVERS,
    locate,
    residual_rms_m,
)

MIN_RECEIVERS = MIN_LEAVE_ONE_OUT_RECEIVERS
MIN_RESIDUAL_M = 100.0
CLEAR_WINNER = 3.0


def find_bad_receiver(receivers, times, altitude_m: float, start, min_residual_m: float = MIN_RESIDUAL_M):
    """Index of the single receiver whose timestamp spoils the fix, or None.

    Named only when the fix residual is above `min_residual_m` and leaving that receiver out gives
    a residual at least 3 times lower than leaving out any other. None with fewer than 5 receivers:
    leaving one of four out keeps three, which always fit exactly.
    """
    if len(receivers) < MIN_RECEIVERS:
        return None
    fix = locate(receivers, times, altitude_m, start)
    if fix is None or residual_rms_m(fix, receivers, times, altitude_m) <= min_residual_m:
        return None
    residual_without = []
    for i in range(len(receivers)):
        others, other_times = receivers[:i] + receivers[i + 1 :], times[:i] + times[i + 1 :]
        refit = locate(others, other_times, altitude_m, start)
        residual_without.append(float("inf") if refit is None else residual_rms_m(refit, others, other_times, altitude_m))
    best = residual_without.index(min(residual_without))
    runner_up = min(value for index, value in enumerate(residual_without) if index != best)
    return best if residual_without[best] * CLEAR_WINNER <= runner_up else None
