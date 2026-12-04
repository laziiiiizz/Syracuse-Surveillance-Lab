"""Live OpenSky state vectors over HTTPS, with the jump check run as reports arrive.

State-vector fields are read by position; the positions are the named constants below, taken from
the OpenSky REST API documentation (docs/REFERENCES.md).
"""

import json
import urllib.error
import urllib.request

from surveillance_lab.integrity.freshness import is_fresh
from surveillance_lab.integrity.kinematics import implausible_jumps
from surveillance_lab.opensky import Box

STATES_URL = "https://opensky-network.org/api/states/all"
TIMEOUT_S = 20
HTTP_TOO_MANY_REQUESTS = 429
# Wait used when a rate-limited answer does not say how long to wait.
DEFAULT_RETRY_S = "60"

# Positions in a state vector, from the OpenSky REST API documentation.
ICAO24, CALLSIGN, TIME_POSITION, LAST_CONTACT, LONGITUDE, LATITUDE, BARO_ALTITUDE, ON_GROUND = 0, 1, 3, 4, 5, 6, 7, 8


def parse_states(payload: dict, fresh_only: bool = False) -> list[dict]:
    """Reports with a position from a /states/all response; fresh_only drops ones not heard recently."""
    reports = []
    for state in payload.get("states") or []:
        if state[TIME_POSITION] is None or state[LONGITUDE] is None or state[LATITUDE] is None:
            continue
        if fresh_only and not is_fresh(payload["time"], state[LAST_CONTACT], state[TIME_POSITION]):
            continue
        reports.append({
            "icao24": state[ICAO24],
            "callsign": (state[CALLSIGN] or "").strip(),
            "time": state[TIME_POSITION],
            "lat": state[LATITUDE],
            "lon": state[LONGITUDE],
            "baro_m": state[BARO_ALTITUDE],
            "on_ground": state[ON_GROUND],
        })
    return reports


def fetch_states(box: Box) -> tuple[dict | None, int]:
    """One anonymous request for `box`: (payload, 0) or (None, seconds to wait) when rate-limited."""
    query = f"?lamin={box.lat_min}&lamax={box.lat_max}&lomin={box.lon_min}&lomax={box.lon_max}"
    try:
        with urllib.request.urlopen(STATES_URL + query, timeout=TIMEOUT_S) as response:
            return json.load(response), 0
    except urllib.error.HTTPError as error:
        if error.code == HTTP_TOO_MANY_REQUESTS:
            return None, int(error.headers.get("X-Rate-Limit-Retry-After-Seconds", DEFAULT_RETRY_S))
        raise


class Tracker:
    """Per-aircraft position history; reports each new impossible jump once."""

    def __init__(self) -> None:
        self.tracks: dict[str, dict[float, tuple[float, float]]] = {}
        self.reported: set[tuple[str, float]] = set()

    def update(self, reports: list[dict]) -> list[dict]:
        """Add new reports to each aircraft's history; return jumps not reported before."""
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
