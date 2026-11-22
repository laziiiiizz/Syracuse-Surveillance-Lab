"""Track continuity check on cached wide-box hours.

    uv run python scripts/run_continuity.py 2026-11-19T20 2026-11-12T03 --wide
"""

from datetime import datetime, timezone

from run_footprint import BOX, HOURS, reports

from surveillance_lab.integrity.continuity import unexplained_track_ends


def main() -> None:
    for hour_text in HOURS:
        start = datetime.strptime(hour_text, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc).timestamp()
        frame = reports(hour_text)
        found = []
        for icao, group in frame.groupby("icao24"):
            track = list(zip(group["lastposupdate"], group["lat"], group["lon"], group["baroaltitude"], group["serials"].map(len)))
            for time, kind in unexplained_track_ends(track, BOX, (start, start + 3600)):
                row = group.loc[(group["lastposupdate"] - time).abs().idxmin()]
                found.append((icao, kind, time - start, row["lat"], row["lon"], row["baroaltitude"], len(row["serials"]), len(group)))
        print(f"{hour_text}: aircraft {frame['icao24'].nunique()}, unexplained ends {len(found)}")
        for icao, kind, minute_s, lat, lon, altitude, receivers, size in found:
            print(f"  {icao} {kind:8s} +{minute_s:4.0f} s {lat:.3f},{lon:.3f} alt {altitude:.0f} rx {receivers} reports {size}")


if __name__ == "__main__":
    main()
