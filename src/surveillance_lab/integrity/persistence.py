"""Turn per-report misfits into a track alarm.

A single misfit is often a bad timestamp, not a bad aircraft (about 1% of real claims on LocaRDS).
Strohmeier et al. alarm only when the error persists over many messages. Here an alarm needs
`needed` misfits in a row; a report that fits starts the count again, and a report with no verdict
(too few receivers) is skipped without breaking the run.
"""


def first_alarm(times, misfits, needed: int):
    """Time of the report that completes `needed` misfits in a row, or None if it never happens.

    `misfits` holds True (does not fit), False (fits) or None (no verdict) per report.
    """
    run = 0
    for time, misfit in zip(times, misfits, strict=True):
        if misfit is None:
            continue
        run = run + 1 if misfit else 0
        if run >= needed:
            return time
    return None
