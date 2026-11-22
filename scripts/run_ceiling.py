"""Airborne reports above the civil altitude ceiling, per aircraft, on cached hours.

    uv run python scripts/run_ceiling.py 2026-11-19T20 2026-11-12T03 --wide
"""

from run_footprint import HOURS, reports

from surveillance_lab.integrity.altitude import above_ceiling


def main() -> None:
    for hour_text in HOURS:
        frame = reports(hour_text)
        high = frame[frame["baroaltitude"].map(above_ceiling)]
        print(f"{hour_text}: airborne reports {len(frame)}, above ceiling {len(high)}, aircraft {high['icao24'].nunique()}")
        for icao, group in high.groupby("icao24"):
            whole = frame[frame["icao24"] == icao]
            print(
                f"  {icao} {len(group)}/{len(whole)} reports, alt {group['baroaltitude'].min():.0f}-{group['baroaltitude'].max():.0f} m, "
                f"at {group['lat'].median():.3f},{group['lon'].median():.3f}, rx median {group['serials'].map(len).median():.0f}, "
                f"rest of track alt median {whole['baroaltitude'].median():.0f} m"
            )


if __name__ == "__main__":
    main()
