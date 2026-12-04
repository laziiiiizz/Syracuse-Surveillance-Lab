"""The walk along a track shared by the jump check and the climb check.

Each report is judged against the last trusted report. If it fails there but passes against the
report before, the next report decides which of the two is bad: the one further from the straight
line between the reports on either side. After ACCEPT_AFTER_FLAGS flags in a row the track is taken
to have really moved.
"""

# Flags in a row before the track is taken to have really moved.
ACCEPT_AFTER_FLAGS = 3


def look_back_flags(track, plausible, off_line, flag) -> list[dict]:
    """Flags for `track` (reports with the time first), sorted by time.

    plausible(a, b): could the aircraft get from report a to report b?
    off_line(a, middle, b): how far `middle` sits from a straight, steady track from a to b.
    flag(a, b): the flag for report b, reached from report a.
    """
    flags = []
    trusted = before = pending = None
    flags_in_a_row = 0
    for report in sorted(track):
        if trusted is None:
            trusted = report
            continue
        if pending is not None:
            earlier, suspect, candidate = pending
            pending = None
            if _next_report_backs_candidate(earlier, suspect, candidate, report, plausible, off_line):
                flags.append(flag(earlier, suspect))
                before, trusted = earlier, candidate
            else:
                flags.append(flag(suspect, candidate))
                flags_in_a_row = 1
        if report[0] <= trusted[0]:
            continue
        if plausible(trusted, report):
            before, trusted, flags_in_a_row = trusted, report, 0
        elif flags_in_a_row == 0 and before is not None and plausible(before, report):
            pending = (before, trusted, report)
        else:
            flags.append(flag(trusted, report))
            flags_in_a_row += 1
            if flags_in_a_row >= ACCEPT_AFTER_FLAGS:
                before, trusted, flags_in_a_row = trusted, report, 0
    if pending is not None:
        _, suspect, candidate = pending
        flags.append(flag(suspect, candidate))
    return sorted(flags, key=lambda row: row["time"])


def _next_report_backs_candidate(earlier, suspect, candidate, report, plausible, off_line) -> bool:
    """True if `report` is reachable from `candidate` and leaves `suspect` further off the line."""
    if report[0] <= candidate[0] or not plausible(candidate, report):
        return False
    return off_line(earlier, suspect, report) > off_line(earlier, candidate, report)


def window_pairs(reports, window_s: float):
    """(earlier, report, dt) for each report and the last report at least `window_s` before it.

    `reports` must be sorted by time; reports with no report `window_s` earlier are skipped.
    """
    start = 0
    for report in reports:
        while start + 1 < len(reports) and report[0] - reports[start + 1][0] >= window_s:
            start += 1
        earlier = reports[start]
        dt = report[0] - earlier[0]
        if dt >= window_s:
            yield earlier, report, dt
