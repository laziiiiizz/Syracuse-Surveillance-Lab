"""One-page HTML dashboard for one cached KSYR hour: tracks by verdict, feed health, findings.

    uv run python scripts/dashboard.py 2026-11-22T16

Reads data/coverage_ksyr_<hour>.csv and data/verdicts_ksyr_<hour>.csv (run analyze_hour.py first)
and writes data/dashboard_ksyr_<hour>.html. The page has no scripts and no external files; data/
is never committed, so the page stays local.
"""

import html
import math
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from surveillance_lab.integrity.health import health_state, outage_seconds
from surveillance_lab.integrity.verdict import INVALID, UNKNOWN, VALID
from surveillance_lab.opensky import KSYR_BOX

DATA = Path(__file__).resolve().parent.parent / "data"
KSYR = (43.1112, -76.1063)
MAP_H, PAD = 560, 24
STRIP_W, STRIP_H = 760, 36

CSS = """
:root { --surface: #fcfcfb; --ink: #1d1d1b; --ink-2: #55554f; --ink-3: #8a8a83; --grid: #e4e4df;
        --track: #9a9a92; --critical: #d03b3b; --good: #0ca30c; color-scheme: light dark; }
@media (prefers-color-scheme: dark) {
  :root { --surface: #1a1a19; --ink: #ededea; --ink-2: #b4b4ad; --ink-3: #85857e; --grid: #33332f;
          --track: #6e6e67; }
}
body { background: var(--surface); color: var(--ink); font: 14px/1.45 system-ui, sans-serif; margin: 32px; max-width: 820px; }
h1 { font-size: 20px; margin: 0 0 4px; } h2 { font-size: 15px; margin: 28px 0 8px; }
.sub { color: var(--ink-2); margin: 0 0 20px; }
.tiles { display: flex; gap: 12px; flex-wrap: wrap; }
.tile { border: 1px solid var(--grid); border-radius: 8px; padding: 10px 14px; min-width: 120px; }
.tile b { display: block; font-size: 22px; font-variant-numeric: tabular-nums; }
.tile span { color: var(--ink-2); font-size: 12px; }
svg text { fill: var(--ink-2); font-size: 11px; }
.legend { display: flex; gap: 18px; color: var(--ink-2); font-size: 12px; margin: 6px 0; align-items: center; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 4px 8px; border-bottom: 1px solid var(--grid); }
th { color: var(--ink-2); font-weight: 600; }
.track:hover { stroke: var(--ink); stroke-width: 2.5; }
.note { color: var(--ink-3); font-size: 12px; }
"""


def projector(box):
    """((lat, lon) -> (x, y), map width): equal scale in metres north and east, MAP_H tall."""
    lat0 = (box.lat_min + box.lat_max) / 2
    kx = math.cos(math.radians(lat0))
    scale = (MAP_H - 2 * PAD) / (box.lat_max - box.lat_min)
    width = (box.lon_max - box.lon_min) * kx * scale + 2 * PAD

    def xy(lat, lon):
        return PAD + (lon - box.lon_min) * kx * scale, MAP_H - PAD - (lat - box.lat_min) * scale

    return xy, width


def map_svg(reports: pd.DataFrame, verdicts: pd.DataFrame) -> str:
    xy, width = projector(KSYR_BOX)
    parts = [(f'<svg viewBox="0 0 {width:.0f} {MAP_H}" width="{width:.0f}" height="{MAP_H}" role="img" '
              'aria-label="Aircraft tracks near KSYR coloured by verdict">'),
             f'<rect x="{PAD}" y="{PAD}" width="{width - 2 * PAD:.0f}" height="{MAP_H - 2 * PAD}" fill="none" stroke="var(--grid)"/>']
    by_report = {(r.icao24, round(r.time, 3)): r for r in verdicts.itertuples()}
    for icao24, track in reports.groupby("icao24"):
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in (xy(a, b) for a, b in zip(track["lat"], track["lon"])))
        counts = Counter(by_report[(icao24, round(t, 3))].verdict for t in track["lastposupdate"] if (icao24, round(t, 3)) in by_report)
        name = str(track["callsign"].dropna().iloc[0]).strip() if track["callsign"].notna().any() else "?"
        tip = f"{icao24} {name}: {len(track)} reports, {counts[VALID]} Valid, {counts[INVALID]} Invalid, {counts[UNKNOWN]} Unknown"
        dash = ' stroke-dasharray="2 3"' if counts[UNKNOWN] > counts[VALID] else ""
        parts.append(f'<polyline class="track" points="{points}" fill="none" stroke="var(--track)" stroke-width="1.2"{dash}>'
                     f"<title>{html.escape(tip)}</title></polyline>")
    x, y = xy(*KSYR)
    parts.append(f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" fill="var(--ink)"/>'
                 f'<text x="{x + 8:.1f}" y="{y + 4:.1f}">KSYR</text>')
    bad = verdicts[verdicts["verdict"] == INVALID]
    for row in bad.itertuples():
        match = reports[(reports["icao24"] == row.icao24) & ((reports["lastposupdate"] - row.time).abs() < 1e-3)]
        if match.empty:
            continue
        x, y = xy(match["lat"].iloc[0], match["lon"].iloc[0])
        tip = f"Invalid: {row.icao24} failed {row.failed}, {row.receivers} receivers, t={row.time:.1f}"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="var(--critical)" stroke="var(--surface)" stroke-width="2">'
                     f"<title>{html.escape(tip)}</title></circle>")
    for icao24 in bad["icao24"].unique():
        first = bad[bad["icao24"] == icao24].iloc[0]
        match = reports[(reports["icao24"] == icao24) & ((reports["lastposupdate"] - first.time).abs() < 1e-3)]
        if not match.empty:
            x, y = xy(match["lat"].iloc[0], match["lon"].iloc[0])
            parts.append(f'<text x="{x + 9:.1f}" y="{y - 7:.1f}">{html.escape(icao24)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def strip_svg(outage: list[int], start: int) -> str:
    parts = [f'<svg viewBox="0 0 {STRIP_W} {STRIP_H}" role="img" aria-label="Feed outage seconds across the hour">',
             f'<rect x="0" y="8" width="{STRIP_W}" height="16" fill="var(--grid)" rx="3"/>']
    for second in outage:
        x = (second - start) / 3600 * STRIP_W
        parts.append(f'<rect x="{x:.1f}" y="6" width="3" height="20" fill="var(--critical)"><title>outage second {second - start} s into the hour</title></rect>')
    for minute in range(0, 61, 10):
        anchor = "end" if minute == 60 else "middle" if minute else "start"
        parts.append(f'<text x="{minute / 60 * STRIP_W:.1f}" y="35" text-anchor="{anchor}">{minute:02d}m</text>')
    parts.append("</svg>")
    return "".join(parts)


def main(hour: str) -> None:
    stem = hour.replace("-", "")
    rows = pd.read_csv(DATA / f"coverage_ksyr_{stem}.csv")
    verdicts = pd.read_csv(DATA / f"verdicts_ksyr_{stem}.csv")
    reports = rows.dropna(subset=["lat", "lon", "lastposupdate"])
    reports = reports[reports["onground"] == False].sort_values("lastposupdate").drop_duplicates(subset=["icao24", "lastposupdate"])
    names = pd.read_csv(DATA / f"altitude2_ksyr_{stem}.csv", usecols=["icao24", "callsign"]).dropna()
    callsign = names.drop_duplicates("icao24").set_index("icao24")["callsign"]
    reports = reports.assign(callsign=reports["icao24"].map(callsign))
    outage = outage_seconds(list(zip(rows["time"], rows["icao24"], rows["lastcontact"])))
    state = health_state(len(outage), 3600)
    counts = Counter(verdicts["verdict"])
    total = len(verdicts)
    start = int(rows["time"].min()) // 3600 * 3600

    tiles = "".join(f'<div class="tile"><b>{value}</b><span>{label}</span></div>' for value, label in (
        (f"{total:,}", "position reports"),
        (f"{reports['icao24'].nunique()}", "aircraft"),
        (f"{counts[VALID] / total:.1%}", "Valid"),
        (f"{counts[INVALID]}", "Invalid"),
        (f"{counts[UNKNOWN]}", "Unknown (one receiver or stale)"),
        (f"{state}", f"feed, {len(outage)} outage s"),
    ))
    bad = verdicts[verdicts["verdict"] == INVALID]
    findings = "".join(
        f"<tr><td>{html.escape(r.icao24)}</td><td>{pd.to_datetime(r.time, unit='s', utc=True):%H:%M:%S}</td>"
        f"<td>{html.escape(str(r.failed))}</td><td>{r.receivers}</td></tr>" for r in bad.itertuples()
    ) or '<tr><td colspan="4">No Invalid reports this hour.</td></tr>'
    legend = ('<div class="legend"><span><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke="var(--track)" stroke-width="1.5"/></svg> '
              'track, mostly Valid</span><span><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke="var(--track)" '
              'stroke-width="1.5" stroke-dasharray="2 3"/></svg> mostly Unknown</span><span><svg width="12" height="12"><circle cx="6" cy="6" '
              'r="5" fill="var(--critical)"/></svg> Invalid report (labelled)</span><span><svg width="10" height="10"><rect width="8" height="8" '
              'fill="var(--ink)"/></svg> KSYR</span></div>')
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>KSYR {hour}Z integrity</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><style>{CSS}</style></head><body>
<h1>ADS-B integrity near KSYR, {hour[:10]} {hour[11:]}:00 UTC</h1>
<p class="sub">Every airborne position report judged Valid, Invalid or Unknown (FAA SRT-047 states). Data: OpenSky Network.</p>
<div class="tiles">{tiles}</div>
<h2>Tracks</h2>{legend}{map_svg(reports, verdicts)}
<p class="note">Hover a track or a red mark for details. Box {KSYR_BOX.lat_min}-{KSYR_BOX.lat_max} N, {KSYR_BOX.lon_min} to {KSYR_BOX.lon_max} E.</p>
<h2>Feed health, second by second</h2>{strip_svg(outage, start)}
<p class="note">Red ticks are seconds in which most tracked aircraft went silent at once (data path, not aircraft). Budget: 3.6 s per hour (99.9%).</p>
<h2>Invalid reports</h2>
<table><thead><tr><th>Aircraft</th><th>Time (UTC)</th><th>Failed check</th><th>Receivers</th></tr></thead><tbody>{findings}</tbody></table>
</body></html>"""
    out = DATA / f"dashboard_ksyr_{stem}.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out.name}: {total} reports, {counts[INVALID]} Invalid, feed {state}, {len(page):,} characters")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-22T16")
