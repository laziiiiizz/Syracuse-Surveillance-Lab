"""Encode real reports as ASTERIX CAT021, decode them again, and measure what the format loses.

    uv run python scripts/asterix_roundtrip.py 2026-11-19T20 --wide

SAC/SIC 0/0 marks a local test source (real codes are allocated by EUROCONTROL).
"""

from run_footprint import HOURS, reports

from surveillance_lab.asterix.cat021 import decode_block, encode_block
from surveillance_lab.integrity.kinematics import distance_m

FEET_PER_METRE = 1 / 0.3048
RECORDS_PER_BLOCK = 100

frame = reports(HOURS[0])
originals = [
    {"sac": 0, "sic": 0, "address": int(icao, 16), "lat": lat, "lon": lon, "flight_level": alt * FEET_PER_METRE / 100}
    for icao, lat, lon, alt in zip(frame["icao24"], frame["lat"], frame["lon"], frame["baroaltitude"])
]
decoded, octets = [], 0
for start in range(0, len(originals), RECORDS_PER_BLOCK):
    block = encode_block(originals[start : start + RECORDS_PER_BLOCK])
    octets += len(block)
    decoded += decode_block(block)

position_error = max(distance_m(a["lat"], a["lon"], b["lat"], b["lon"]) for a, b in zip(originals, decoded))
level_error = max(abs(a["flight_level"] - b["flight_level"]) for a, b in zip(originals, decoded))
same_address = all(a["address"] == b["address"] for a, b in zip(originals, decoded))
print(f"reports {len(originals)}, octets {octets} ({octets / len(originals):.1f} per report)")
print(f"max position error {position_error:.2f} m, max flight level error {level_error:.3f} FL, addresses kept {same_address}")
