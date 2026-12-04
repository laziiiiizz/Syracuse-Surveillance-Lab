"""Feed health: OK, DEGRADED or OFFLINE against the FAA 99.9% sensor availability requirement.

When most tracked aircraft go silent in the same second, the aircraft did not all fail; the data
path did. Those seconds are counted as outage. The FAA asks for at least 99.9% availability per
surveillance sensor, about 86 s of outage per day (3.6 s per hour). The 5-aircraft, 2 s and 50%
limits and the 50% OFFLINE line are project choices.
"""

from collections import defaultdict

OK = "OK"
DEGRADED = "DEGRADED"
OFFLINE = "OFFLINE"
AVAILABILITY = 0.999
OFFLINE_SHARE = 0.5
MIN_AIRCRAFT = 5
SILENT_AFTER_S = 2.0
TRACKED_WITHIN_S = 60.0
SILENT_SHARE = 0.5


def outage_seconds(rows, min_aircraft: int = MIN_AIRCRAFT, silent_after_s: float = SILENT_AFTER_S,
                   share: float = SILENT_SHARE) -> list:
    """Seconds in which at least `share` of the tracked aircraft were silent together.

    `rows` are (row time, icao24, last contact time) state vectors, one row per aircraft per whole
    second. An aircraft is tracked at a second if it was heard within the last minute, silent if
    not heard for more than 2 s. A second with no rows at all, after a second with enough traffic,
    is a blackout and counts too.
    """
    # For each second, one True/False per tracked aircraft: has it gone silent?
    silent_flags_by_second = defaultdict(list)
    for time, _, last_contact in rows:
        age = time - last_contact
        if age <= TRACKED_WITHIN_S:
            silent_flags_by_second[int(time)].append(age > silent_after_s)
    if not silent_flags_by_second:
        return []
    outage = []
    traffic_before = False
    for second in range(min(silent_flags_by_second), max(silent_flags_by_second) + 1):
        silent_flags = silent_flags_by_second.get(second)
        if silent_flags is None:
            if traffic_before:
                outage.append(second)
            continue
        traffic_before = len(silent_flags) >= min_aircraft
        if traffic_before and sum(silent_flags) >= share * len(silent_flags):
            outage.append(second)
    return outage


def health_state(outage_s: float, period_s: float) -> str:
    """OK within the 99.9% budget, OFFLINE when out more than half the period, else DEGRADED."""
    if outage_s <= (1 - AVAILABILITY) * period_s:
        return OK
    if outage_s > OFFLINE_SHARE * period_s:
        return OFFLINE
    return DEGRADED
