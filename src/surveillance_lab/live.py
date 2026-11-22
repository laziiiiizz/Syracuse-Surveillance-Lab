"""Live OpenSky state vectors over HTTPS, with the jump check run as reports arrive.

Field order of a state vector follows the OpenSky REST API documentation
(docs/REFERENCES.md): 0 icao24, 1 callsign, 3 time_position, 5 longitude, 6 latitude,
7 baro_altitude, 8 on_ground.
"""

import json
import urllib.error
import urllib.request

from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.integrity.kinematics import implausible_jumps
from surveillance_lab.opensky import Box

STATES_URL = "https://opensky-network.org/api/states/all"
TIMEOUT_S = 20


def parse_states(payload: dict, fresh_only: bool = False) -> list[dict]:
    """Reports with a position from a /states/all response; fresh_only drops ones not heard recently."""
    reports = []
    for state in payload.get("states") or []:
        if state[3] is None or state[5] is None or state[6] is None:
            continue
        if fresh_only and not is_fresh(payload["time"], state[4], state[3]):
            continue
        reports.append({
            "icao24": state[0],
            "callsign": (state[1] or "").strip(),
            "time": state[3],
            "lat": state[6],
            "lon": state[5],
            "baro_m": state[7],
            "on_ground": state[8],
        })
    return reports


def fetch_states(box: Box) -> tuple[dict | None, int]:
    """One anonymous request for `box`: (payload, 0) or (None, seconds to wait) when rate-limited."""
    query = f"?lamin={box.lat_min}&lamax={box.lat_max}&lomin={box.lon_min}&lomax={box.lon_max}"
    try:
        with urllib.request.urlopen(STATES_URL + query, timeout=TIMEOUT_S) as response:
            return json.load(response), 0
    except urllib.error.HTTPError as error:
        if error.code == 429:
            return None, int(error.headers.get("X-Rate-Limit-Retry-After-Seconds", "60"))
        raise


class Tracker:
    """Per-aircraft position history; reports each new impossible jump once."""

    def __init__(self) -> None:
        self.tracks: dict[str, dict[float, tuple[float, float]]] = {}
        self.reported: set[tuple[str, float]] = set()

    def update(self, reports: list[dict]) -> list[dict]:
        new_jumps = []
        for report in reports:
            history = self.tracks.setdefault(report["icao24"], {})
            history[report["time"]] = (report["lat"], report["lon"])
        for icao24, history in self.tracks.items():
            track = [(time, lat, lon) for time, (lat, lon) in history.items()]
            for jump in implausible_jumps(track):
                key = (icao24, jump["time"])
                if key not in self.reported:
                    self.reported.add(key)
                    new_jumps.append({"icao24": icao24, **jump})
        return new_jumps
