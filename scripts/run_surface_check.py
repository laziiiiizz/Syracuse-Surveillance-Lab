"""State vectors that say airborne while the aircraft only sent surface position messages.

    uv run python scripts/run_surface_check.py 2026-11-19T20 2026-11-12T03 --wide

Raw counts per aircraft come from position_data4, counted on the server (one hour per query).
"""

from datetime import datetime, timezone

import pandas as pd
from pyopensky.trino import Trino

from run_footprint import BOX, DATA, HOURS, reports

from surveillance_lab.opensky import build_count_query


def surface_counts(hour_text: str) -> pd.DataFrame:
    cache = DATA / f"surface_counts_{hour_text.replace('-', '')}.csv"
    if cache.exists():
        return pd.read_csv(cache)
    start = datetime.strptime(hour_text, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
    frame = Trino().query(build_count_query("position_data4", ["icao24", "surface"], start, hours=1, box=BOX), cached=False)
    frame.to_csv(cache, index=False)
    return frame


def main() -> None:
    for hour_text in HOURS:
        counts = surface_counts(hour_text).pivot_table(index="icao24", columns="surface", values="n", fill_value=0)
        surface_only = set(counts.index[(counts.get(False, 0) == 0) & (counts.get(True, 0) > 0)])
        airborne = reports(hour_text)
        wrong = airborne[airborne["icao24"].isin(surface_only)]
        print(
            f"{hour_text}: aircraft with raw positions {len(counts)}, surface only {len(surface_only)}, "
            f"of those with airborne state vectors {wrong['icao24'].nunique()} ({len(wrong)} reports)"
        )
        for icao, group in wrong.groupby("icao24"):
            print(
                f"  {icao} {len(group)} reports, alt {group['baroaltitude'].min():.0f}-{group['baroaltitude'].max():.0f} m, "
                f"at {group['lat'].median():.3f},{group['lon'].median():.3f}, rx median {group['serials'].map(len).median():.0f}"
            )


if __name__ == "__main__":
    main()
