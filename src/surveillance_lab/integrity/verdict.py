"""One verdict per report and one grade per track, from the individual integrity checks.

Verdicts follow the three states of the FAA ADS-B position check (SRT-047): Valid, Invalid, or
Unknown when there is not enough to judge. Stale rows are Unknown, not Invalid: a repeated old
position trips the jump check by itself and says nothing about the aircraft.

The track grade counts independent confirmations, as MIT Lincoln Lab counted an MLAT track as real
only when another source agreed: heard by 2+ receivers, altitude agrees with neighbouring traffic,
and motion that stays inside physical limits. 0 means nothing confirms the track; 3 means all do.
"""

VALID = "Valid"
INVALID = "Invalid"
UNKNOWN = "Unknown"
MIN_RECEIVERS = 2


def report_verdict(fresh: bool, receivers: int, failed: list[str]) -> str:
    """Valid, Invalid or Unknown for one report; `failed` names the checks it did not pass."""
    if not fresh:
        return UNKNOWN
    if failed:
        return INVALID
    if receivers < MIN_RECEIVERS:
        return UNKNOWN
    return VALID


def track_grade(median_receivers: float, altitude_agrees: bool | None, motion_consistent: bool) -> int:
    """0-3 independent confirmations; an altitude that could not be judged confirms nothing."""
    return int(median_receivers >= MIN_RECEIVERS) + int(altitude_agrees is True) + int(motion_consistent)
