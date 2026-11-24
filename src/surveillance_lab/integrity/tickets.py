"""Turn integrity findings into tickets a technician can act on.

The fields follow what an FAA equipment malfunction report records (FAA Form 7230-4 style): what
was seen, the evidence, how serious it is and what to do next. Four categories:

- data path: the feed, not the aircraft (common-mode events, outages, old positions under new times)
- nuisance: a flag caused by how the data was cut (the first or last seconds of an hour)
- false target: one bad report in an otherwise good track
- real event: repeated unexplained flags on one aircraft, worth a person's look

The order matters: a data-path explanation wins over everything else, because many aircraft
failing together cannot be an aircraft fault. Severity levels are project choices.
"""

DATA_PATH = "data path"
NUISANCE = "nuisance"
FALSE_TARGET = "false target"
REAL_EVENT = "real event"
REPEATED_FLAGS = 3

ACTIONS = {
    DATA_PATH: "Check the feed and receiver logs for the time shown; no action on the aircraft.",
    NUISANCE: "No action; widen the data window if it repeats.",
    FALSE_TARGET: "Note the report; act only if the same aircraft or receiver repeats it.",
    REAL_EVENT: "Review the track by hand; check other sources (radar, another feed) for the aircraft.",
}
SEVERITY = {DATA_PATH: "low", NUISANCE: "low", FALSE_TARGET: "medium", REAL_EVENT: "high"}


def classify(finding: dict) -> dict:
    """Category, severity and action for one finding.

    `finding` has kind ("jump", "climb" or "outage"), common_mode, stale, near_hour_edge and
    flags_on_aircraft (how many flags the same aircraft got in the hour).
    """
    if finding["kind"] == "outage" or finding["common_mode"] or finding["stale"]:
        category = DATA_PATH
    elif finding["near_hour_edge"]:
        category = NUISANCE
    elif finding["flags_on_aircraft"] >= REPEATED_FLAGS:
        category = REAL_EVENT
    else:
        category = FALSE_TARGET
    return {"category": category, "severity": SEVERITY[category], "action": ACTIONS[category]}
