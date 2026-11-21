"""Step 1 probe: which columns can this OpenSky account see, and does a tiny query work?

Follows the OpenSky Trino rules: every query on a partitioned table filters on `hour`,
and the test query covers ONE hour around Syracuse (KSYR) with a LIMIT.
Login comes from pyopensky's settings.conf (outside this repo); nothing secret is printed.
"""

from datetime import datetime, timezone

import pandas as pd
from pyopensky.trino import Trino

pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 80)

trino = Trino()

for table in ("state_vectors_data4", "position_data4"):
    print(f"\n=== DESCRIBE {table}")
    print(trino.query(f"DESCRIBE {table}", cached=False).to_string())

# One hour, a box of about +-0.5 degrees around KSYR (43.111 N, -76.106 W).
hour = int(datetime(2026, 11, 14, 15, tzinfo=timezone.utc).timestamp())
sql = f"""
SELECT time, icao24, callsign, lat, lon, baroaltitude, onground, serials
FROM state_vectors_data4
WHERE hour = {hour}
  AND lat BETWEEN 42.6 AND 43.6
  AND lon BETWEEN -76.6 AND -75.6
LIMIT 20
"""
print(f"\n=== test query: hour {hour} ({datetime.fromtimestamp(hour, timezone.utc)}), KSYR box")
print(trino.query(sql, cached=False).to_string())
