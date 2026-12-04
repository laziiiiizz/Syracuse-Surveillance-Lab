"""Track continuity: high tracks should not start or stop in the middle of good coverage.

Jump physics cannot judge a long silence (anything is reachable in 40 minutes). In dense coverage a
high aircraft is heard by many receivers (AR-001 section 4: 94-100% of reports above 7 km reach 4+
receivers), so a track that appears or vanishes far from the box edge, far from the hour boundary,
above departure/arrival height and while heard by several receivers is unexplained. An end heard
by only one or two receivers is a coverage gap. The limits below are project choices.
"""

from surveillance_lab.opensky import Box, near_edge

GAP_S = 60.0
MIN_ALTITUDE_M = 3_000.0
EDGE_MARGIN_DEG = 0.3
MIN_RECEIVERS = 4


def unexplained_track_ends(
    track,
    box: Box,
    window: tuple[float, float],
    gap_s: float = GAP_S,
    min_altitude_m: float = MIN_ALTITUDE_M,
    edge_margin_deg: float = EDGE_MARGIN_DEG,
    min_receivers: int = MIN_RECEIVERS,
) -> list[tuple[float, str]]:
    """(time, "appears" | "vanishes") for track ends with no explanation.

    `track` holds (time, lat, lon, altitude, receivers) reports of one aircraft; `window` is the
    time span of the data. A silence longer than `gap_s` splits the track.
    """
    reports = sorted(track)
    if not reports:
        return []
    segments = split_on_gaps(reports, gap_s)

    def unexplained(report, boundary) -> bool:
        time, lat, lon, altitude, receivers = report
        return (
            abs(time - boundary) > gap_s
            and altitude >= min_altitude_m
            and receivers >= min_receivers
            and not near_edge(lat, lon, box, edge_margin_deg)
        )

    ends = []
    for segment in segments:
        if unexplained(segment[0], window[0]):
            ends.append((segment[0][0], "appears"))
        if unexplained(segment[-1], window[1]):
            ends.append((segment[-1][0], "vanishes"))
    return ends


def split_on_gaps(reports: list, gap_s: float) -> list[list]:
    """Runs of `reports` (sorted by time, at least one) with no silence longer than `gap_s`."""
    segments, current = [], [reports[0]]
    for report in reports[1:]:
        if report[0] - current[-1][0] > gap_s:
            segments.append(current)
            current = []
        current.append(report)
    segments.append(current)
    return segments
