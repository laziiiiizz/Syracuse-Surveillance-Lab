"""Offset by altitude for one aircraft vs everyone else in a cached hour.

    uv run python scripts/inspect_altitude.py data/altitude_ksyr_20261119T20.csv ab282b
"""

import sys

import pandas as pd

cache, target = sys.argv[1], sys.argv[2]
frame = pd.read_csv(cache)
air = frame[(frame["onground"] == False) & frame["baroaltitude"].notna() & frame["geoaltitude"].notna()]  # noqa: E712
air = air.assign(offset=air["geoaltitude"] - air["baroaltitude"], band=(air["baroaltitude"] // 500) * 500)

mine = air[air["icao24"] == target].groupby("band")["offset"].median().rename("target")
others = air[air["icao24"] != target].groupby("band")["offset"].agg(["median", "count"])
table = others.join(mine, how="inner")
table["difference"] = table["target"] - table["median"]
print(table.round(0).to_string())
