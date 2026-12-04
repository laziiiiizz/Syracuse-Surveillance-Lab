"""Freshness of a state-vector row: was the aircraft actually heard recently?

14 CFR 91.227 requires position and velocity at least once per second (DO-260B nominal: twice
per second), so a row whose last message is older than MAX_AGE_S repeats stale values.
"""

import math

MAX_AGE_S = 10.0


def is_fresh(row_time: float, last_contact: float | None, last_position: float | None) -> bool:
    """True if the last message and the last position are both at most MAX_AGE_S old; missing is stale."""
    for stamp in (last_contact, last_position):
        if stamp is None or (isinstance(stamp, float) and math.isnan(stamp)):
            return False
        if row_time - stamp > MAX_AGE_S:
            return False
    return True
