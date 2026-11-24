"""HTML timeline of the 2023 Austin runway incursion from public ADS-B data.

    uv run python scripts/dashboard_austin.py

Reads data/state_vectors_kaus_20230204T12.csv (see case_kaus_2023.py) and writes
data/dashboard_austin_2023.html: distance along runway 18L against time for FedEx 1432 and
Southwest 708, with the runway itself as a band. No scripts, no external files.
"""

import html
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from surveillance_lab.surface.runway import KAUS_18L, runway_position

DATA = Path(__file__).resolve().parent.parent / "data"
AIRCRAFT = {"a30ffd": ("FedEx 1432", "--fedex"), "aa9b42": ("Southwest 708", "--southwest")}
START, END = "12:39:00", "12:41:30"
# Only reports lined up with the runway: farther out, distance along it no longer describes the aircraft.
MAX_ACROSS_M = 600.0
W, H, LEFT, RIGHT, TOP, BOTTOM = 760, 420, 64, 120, 16, 36
LOW, HIGH = -4_000.0, 3_000.0

CSS = """
:root { --surface: #fcfcfb; --ink: #1d1d1b; --ink-2: #55554f; --grid: #e4e4df; --band: #ecece7;
        --fedex: #2a78d6; --southwest: #eb6834; color-scheme: light dark; }
@media (prefers-color-scheme: dark) {
  :root { --surface: #1a1a19; --ink: #ededea; --ink-2: #b4b4ad; --grid: #33332f; --band: #262624;
          --fedex: #3987e5; --southwest: #d95926; }
}
body { background: var(--surface); color: var(--ink); font: 14px/1.45 system-ui, sans-serif; margin: 32px; max-width: 820px; }
h1 { font-size: 20px; margin: 0 0 4px; } .sub { color: var(--ink-2); margin: 0 0 16px; }
svg text { fill: var(--ink-2); font-size: 11px; } .label { fill: var(--ink); font-size: 12px; }
.legend { display: flex; gap: 18px; color: var(--ink-2); font-size: 12px; margin: 6px 0; }
.note { color: var(--ink-2); font-size: 12px; } table { border-collapse: collapse; margin-top: 16px; }
th, td { text-align: left; padding: 3px 10px 3px 0; border-bottom: 1px solid var(--grid); font-variant-numeric: tabular-nums; }
"""


def clock(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, UTC).strftime("%H:%M:%S")


def main() -> None:
    frame = pd.read_csv(DATA / "state_vectors_kaus_20230204T12.csv").dropna(subset=["lat", "lon", "lastposupdate"])
    frame = frame[frame["icao24"].isin(AIRCRAFT)].drop_duplicates(subset=["icao24", "lastposupdate"])
    day = datetime.fromtimestamp(frame["lastposupdate"].iloc[0], UTC).strftime("%Y-%m-%d")
    t0 = datetime.fromisoformat(f"{day}T{START}+00:00").timestamp()
    t1 = datetime.fromisoformat(f"{day}T{END}+00:00").timestamp()
    frame = frame[(frame["lastposupdate"] >= t0) & (frame["lastposupdate"] <= t1)]

    def x(t):
        return LEFT + (t - t0) / (t1 - t0) * (W - LEFT - RIGHT)

    def y(along):
        return TOP + (HIGH - along) / (HIGH - LOW) * (H - TOP - BOTTOM)

    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Distance along runway 18L against time for both aircraft">',
             (f'<rect x="{LEFT}" y="{y(KAUS_18L.length_m):.1f}" width="{W - LEFT - RIGHT}" '
              f'height="{y(0) - y(KAUS_18L.length_m):.1f}" fill="var(--band)"/>'),
             f'<text x="{LEFT + 6}" y="{y(KAUS_18L.length_m) + 14:.1f}">runway 18L ({KAUS_18L.length_m:,.0f} m)</text>']
    for along in range(-4_000, 3_001, 1_000):
        parts.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(along):.1f}" y2="{y(along):.1f}" stroke="var(--grid)"/>'
                     f'<text x="{LEFT - 6}" y="{y(along) + 4:.1f}" text-anchor="end">{along:,} m</text>')
    for minute in range(4):
        t = t0 + 60 + minute * 60 - 60
        if t <= t1:
            parts.append(f'<text x="{x(t):.1f}" y="{H - 14}" text-anchor="middle">{clock(t)[:5]}</text>')
    parts.append(f'<text x="{LEFT - 6}" y="{y(0) + 16:.1f}" text-anchor="end">threshold</text>')
    rows = []
    for icao24, (name, colour) in AIRCRAFT.items():
        track = frame[frame["icao24"] == icao24].sort_values("lastposupdate")
        points = [(t, *runway_position(KAUS_18L, lat, lon)) for t, lat, lon in zip(track["lastposupdate"], track["lat"], track["lon"])]
        kept = [LOW <= a <= HIGH and abs(c) <= MAX_ACROSS_M for _, a, c in points]
        segments, current = [], []
        for point, keep in zip(points, kept):
            if keep:
                current.append(point)
            elif current:
                segments.append(current)
                current = []
        if current:
            segments.append(current)
        points = [p for p, keep in zip(points, kept) if keep]
        if not points:
            continue
        # A gap in the kept reports starts a new line, so no line is drawn where there are no reports.
        for segment in segments:
            path = " ".join(f"{x(t):.1f},{y(a):.1f}" for t, a, _ in segment)
            parts.append(f'<polyline points="{path}" fill="none" stroke="var({colour})" stroke-width="2"/>')
        for t, a, c in points:
            tip = f"{name} {clock(t)}: {a:,.0f} m along, {c:,.0f} m from the centreline"
            parts.append(f'<circle cx="{x(t):.1f}" cy="{y(a):.1f}" r="4" fill="transparent">'
                         f"<title>{html.escape(tip)}</title></circle>")
        first_on = next(((t, a) for t, a, _ in points if a >= 0), None)
        # Each name sits at the aircraft's key moment: FedEx crossing the threshold, Southwest first seen.
        if first_on and first_on[0] == points[0][0]:
            t, a = first_on
            parts.append(f'<circle cx="{x(t):.1f}" cy="{y(a):.1f}" r="4" fill="var({colour})" stroke="var(--surface)" stroke-width="2"/>'
                         f'<text class="label" x="{x(t) - 10:.1f}" y="{y(a) + 4:.1f}" text-anchor="end">{html.escape(name)}, first report</text>')
        elif first_on:
            t, a = first_on
            parts.append(f'<circle cx="{x(t):.1f}" cy="{y(a):.1f}" r="4" fill="var({colour})" stroke="var(--surface)" stroke-width="2"/>'
                         f'<text class="label" x="{x(t) + 10:.1f}" y="{y(a) + 16:.1f}">{html.escape(name)} over the threshold</text>')
        rows.append((name, clock(points[0][0]), clock(first_on[0]) if first_on else "-", f"{first_on[1]:,.0f} m" if first_on else "-", len(points)))
    parts.append("</svg>")
    table = "".join(f"<tr><td>{n}</td><td>{a}</td><td>{b}</td><td>{c}</td><td>{k}</td></tr>" for n, a, b, c, k in rows)
    legend = "".join(f'<span><svg width="26" height="8"><line x1="0" y1="4" x2="26" y2="4" stroke="var({c})" stroke-width="2"/></svg> {n}</span>'
                     for n, c in AIRCRAFT.values())
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Austin 2023 runway incursion, ADS-B</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><style>{CSS}</style></head><body>
<h1>Austin, 4 February 2023: FedEx 1432 and Southwest 708 on runway 18L</h1>
<p class="sub">Distance along runway 18L from its landing threshold (negative = still on final), from OpenSky ADS-B, for reports within 600 m of the centreline. Times UTC.</p>
<div class="legend">{legend}</div>{"".join(parts)}
<p class="note">NTSB (DCA23FA149): FedEx began the go-around as it crossed the threshold with Southwest 1,020 ft (311 m) down the
runway; closest point 150-170 ft. The public feed has no Southwest report on the runway until after the go-around, so a
runway-occupancy check on this data gives no alert. Hover a line for each report.</p>
<table><thead><tr><th>Aircraft</th><th>First report</th><th>First report past threshold</th><th>there, along</th><th>Reports shown</th></tr></thead>
<tbody>{table}</tbody></table></body></html>"""
    out = DATA / "dashboard_austin_2023.html"
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out.name}: " + "; ".join(f"{n} first {a}, past threshold {b} at {c}, {k} reports" for n, a, b, c, k in rows))


if __name__ == "__main__":
    main()
