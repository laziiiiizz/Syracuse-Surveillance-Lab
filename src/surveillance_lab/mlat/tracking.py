"""Track gate for weak MLAT fixes.

With 3 receivers and a known altitude the two time differences can cross twice, so a fix can be
the mirror solution. The aircraft's previous fix decides: a fix it could not have reached is
rejected.
"""

from surveillance_lab.integrity.kinematics import MAX_GROUND_SPEED_MPS, distance_m

MAX_TRACK_AGE_S = 30.0
SLACK_M = 1_000.0


def reachable(
    fix: tuple[float, float],
    previous: tuple[float, float] | None,
    dt_s: float,
    max_age_s: float = MAX_TRACK_AGE_S,
    slack_m: float = SLACK_M,
) -> bool | None:
    """True if `fix` is within flying range of the previous fix; None without a recent one."""
    if previous is None or dt_s > max_age_s:
        return None
    return distance_m(*previous, *fix) <= MAX_GROUND_SPEED_MPS * dt_s + slack_m
