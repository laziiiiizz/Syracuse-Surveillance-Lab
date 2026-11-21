"""Step 1b probe: how many receivers and aircraft cover the Syracuse box in one hour,
and is there a table with receiver locations? Small, hour-filtered queries only."""

from datetime import datetime, timezone

import pandas as pd
from pyopensky.trino import Trino

pd.set_option("display.width", 200)
trino = Trino()

print("=== SHOW TABLES")
print(trino.query("SHOW TABLES", cached=False).to_string())

hour = int(datetime(2026, 11, 14, 15, tzinfo=timezone.utc).timestamp())
box = "lat BETWEEN 42.6 AND 43.6 AND lon BETWEEN -76.6 AND -75.6"

print("\n=== aircraft and receivers in the KSYR box, one hour")
print(trino.query(f"""
SELECT count(DISTINCT icao24) AS aircraft, count(*) AS state_rows
FROM state_vectors_data4 WHERE hour = {hour} AND {box}
""", cached=False).to_string())

print("\n=== receivers (serials) and how many rows each heard")
print(trino.query(f"""
SELECT s AS serial, count(*) AS rows_heard
FROM state_vectors_data4 CROSS JOIN UNNEST(serials) AS t(s)
WHERE hour = {hour} AND {box}
GROUP BY s ORDER BY rows_heard DESC LIMIT 25
""", cached=False).to_string())
