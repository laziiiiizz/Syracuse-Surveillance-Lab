"""Safe query building for the OpenSky Trino database.

OpenSky rules (docs/OPENSKY-RULES.md): every query on a partitioned table must filter on the
`hour` column, and large jobs must be split into small chunks. build_query refuses anything
that breaks these rules, so a mistake fails here instead of on the OpenSky servers.
"""

import re
from dataclasses import dataclass
from datetime import datetime

# Longest time range one query may cover. Longer jobs are split into several queries.
MAX_HOURS = 6
SECONDS_PER_HOUR = 3600

# Tables partitioned by `hour`. flights_data4 is partitioned by `day` and is not allowed here.
HOUR_TABLES = {
    "state_vectors_data4",
    "position_data4",
    "velocity_data4",
    "identification_data4",
    "operational_status_data4",
    "rollcall_replies_data4",
    "allcall_replies_data4",
    "acas_data4",
}

IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True)
class Box:
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float


# About +-0.5 degrees around Syracuse Hancock International (KSYR, 43.111 N, 76.106 W).
KSYR_BOX = Box(lat_min=42.6, lat_max=43.6, lon_min=-76.6, lon_max=-75.6)

# About +-2 degrees around KSYR, wide enough for receiver footprints to end inside it.
KSYR_WIDE_BOX = Box(lat_min=41.1, lat_max=45.1, lon_min=-78.1, lon_max=-74.1)


def near_edge(lat: float, lon: float, box: Box, margin_deg: float) -> bool:
    """True within `margin_deg` of the box edge, where training data is cut off by the box."""
    return min(lat - box.lat_min, box.lat_max - lat, lon - box.lon_min, box.lon_max - lon) < margin_deg


def hour_of(moment: datetime) -> int:
    """Unix time of the start of the hour that contains `moment`."""
    seconds = int(moment.timestamp())
    return seconds - seconds % SECONDS_PER_HOUR


def build_query(
    table: str,
    columns: list[str],
    start: datetime,
    hours: int,
    box: Box | None = None,
    limit: int | None = None,
) -> str:
    """SQL for `hours` hours of `table` starting at `start`, optionally inside `box`."""
    if table not in HOUR_TABLES:
        raise ValueError(f"table {table!r} is not an hour-partitioned table this project allows")
    if not 1 <= hours <= MAX_HOURS:
        raise ValueError(f"hours must be between 1 and {MAX_HOURS}, got {hours}")
    if start.tzinfo is None:
        raise ValueError("start must have a timezone (use timezone.utc)")
    for column in columns:
        if not IDENTIFIER.match(column):
            raise ValueError(f"column {column!r} is not a plain column name")

    first_hour = hour_of(start)
    end_hour = first_hour + hours * SECONDS_PER_HOUR
    conditions = [f"hour >= {first_hour}", f"hour < {end_hour}"]
    if box is not None:
        conditions.append(f"lat BETWEEN {box.lat_min} AND {box.lat_max}")
        conditions.append(f"lon BETWEEN {box.lon_min} AND {box.lon_max}")

    sql = f"SELECT {', '.join(columns)}\nFROM {table}\nWHERE " + "\n  AND ".join(conditions)
    if limit is not None:
        sql += f"\nLIMIT {int(limit)}"
    return sql


def build_count_query(table: str, by: list[str], start: datetime, hours: int, box: Box | None = None) -> str:
    """Row counts per group, counted on the server: same rules as build_query, much smaller download."""
    plain = build_query(table, by, start, hours, box)
    columns = ", ".join(by)
    return plain.replace(f"SELECT {columns}", f"SELECT {columns}, count(*) AS n", 1) + f"\nGROUP BY {columns}"
