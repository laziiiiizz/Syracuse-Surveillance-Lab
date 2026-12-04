"""Check a claimed ADS-B position against independent receive times.

The receivers' clocks say where the signal came from. If the claimed position does not fit the
time differences, the claim is wrong, whatever the aircraft broadcasts. The limit comes from a
sweep on LocaRDS (AR-002): 500 m flags 1.2% of real claims and 96% of claims moved 5 km.
"""

from statistics import median

from surveillance_lab.mlat.solver import (
    MIN_FIX_RECEIVERS,
    MIN_LEAVE_ONE_OUT_RECEIVERS,
    SPEED_OF_LIGHT,
    ecef,
    residual_rms_m,
)

MAX_RESIDUAL_M = 500.0
WHOLE_SECOND_TOLERANCE_S = 1e-3


def repair_whole_seconds(claimed, receivers, times, altitude_m: float) -> list[float]:
    """Arrival times with whole-second timestamp errors removed.

    A sensor whose implied emission time is off from the others' median by a whole number of
    seconds (within 1 ms) stamped the message in the wrong second. A wrong claimed position shifts
    these times by microseconds, so the repair cannot hide a moved claim.
    """
    source = ecef(claimed[0], claimed[1], altitude_m)
    emission = []
    for (lat, lon, height), time in zip(receivers, times):
        point = ecef(lat, lon, height)
        distance = sum((a - b) ** 2 for a, b in zip(source, point)) ** 0.5
        emission.append(time - distance / SPEED_OF_LIGHT)
    middle = median(emission)
    repaired = []
    for value, time in zip(emission, times):
        seconds = round(value - middle)
        if seconds and abs(value - middle - seconds) < WHOLE_SECOND_TOLERANCE_S:
            time -= seconds
        repaired.append(time)
    return repaired


def claim_fits_times(
    claimed: tuple[float, float],
    receivers: list[tuple[float, float, float]],
    times: list[float],
    altitude_m: float,
    max_residual_m: float = MAX_RESIDUAL_M,
) -> bool | None:
    """True if `claimed` (lat, lon) fits the arrival times; None with fewer than 3 receivers.

    With 5+ receivers one bad sensor clock is not blamed on the aircraft: the claim also fits if
    it fits once any single receiver is left out (LocaRDS: sensor timestamps exactly 1 s off).
    With 4, leaving one out keeps only 3 and lets moved claims pass, so it is not done.
    """
    if len(receivers) < MIN_FIX_RECEIVERS:
        return None
    if residual_rms_m(claimed, receivers, times, altitude_m) <= max_residual_m:
        return True
    if len(receivers) < MIN_LEAVE_ONE_OUT_RECEIVERS:
        return False
    return any(
        residual_rms_m(claimed, receivers[:i] + receivers[i + 1 :], times[:i] + times[i + 1 :], altitude_m) <= max_residual_m
        for i in range(len(receivers))
    )
