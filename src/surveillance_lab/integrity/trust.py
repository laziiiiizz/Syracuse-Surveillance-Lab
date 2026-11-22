"""Trust score per aircraft (0-100) from the integrity checks.

Weights are project choices, not from a standard. Jumps count as events, not as a share of
reports, so a few faults in a long track still lower the score.
"""

JUMP_WEIGHT = 40.0
JUMPS_FOR_FULL_PENALTY = 3
FOOTPRINT_WEIGHT = 30.0
MIN_JUDGED_FOOTPRINT = 10
ALTITUDE_PENALTY = 30.0


def trust_score(
    reports: int,
    jumps: int,
    outside_footprint: int,
    judged_footprint: int,
    altitude_outlier: bool,
) -> float | None:
    """Score from one aircraft's check results; None without reports."""
    if reports == 0:
        return None
    score = 100.0 - JUMP_WEIGHT * min(1.0, jumps / JUMPS_FOR_FULL_PENALTY)
    if judged_footprint >= MIN_JUDGED_FOOTPRINT:
        score -= FOOTPRINT_WEIGHT * outside_footprint / judged_footprint
    if altitude_outlier:
        score -= ALTITUDE_PENALTY
    return max(0.0, score)
