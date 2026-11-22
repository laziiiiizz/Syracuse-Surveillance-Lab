"""ASTERIX Category 021 (ADS-B target reports), a few data items, as in EUROCONTROL-SPEC-0149-12 Ed. 2.6.

Supported items (FRN in the standard UAP): I021/010 data source (1), I021/130 position in WGS-84
(6), I021/080 target address (11), I021/145 flight level (21). A record with any other item set is
refused rather than skipped, because the length of unknown items is not known here.
"""

CATEGORY = 21
LSB_DEG = 180 / 2**23
FL_LSB = 0.25

FRN_SOURCE = 1
FRN_POSITION = 6
FRN_ADDRESS = 11
FRN_FLIGHT_LEVEL = 21
SUPPORTED = (FRN_SOURCE, FRN_POSITION, FRN_ADDRESS, FRN_FLIGHT_LEVEL)


def _signed(value: int, bits: int) -> int:
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def _fspec(frns: list[int]) -> bytes:
    octets = [0] * ((max(frns) + 6) // 7)
    for frn in frns:
        octets[(frn - 1) // 7] |= 1 << (7 - (frn - 1) % 7)
    for i in range(len(octets) - 1):
        octets[i] |= 1
    return bytes(octets)


def encode_record(report: dict) -> bytes:
    """One record from a dict with sac, sic, address, lat, lon, flight_level."""
    lat = round(report["lat"] / LSB_DEG) & 0xFFFFFF
    lon = round(report["lon"] / LSB_DEG) & 0xFFFFFF
    level = round(report["flight_level"] / FL_LSB) & 0xFFFF
    return (
        _fspec(list(SUPPORTED))
        + bytes([report["sac"], report["sic"]])
        + lat.to_bytes(3, "big")
        + lon.to_bytes(3, "big")
        + report["address"].to_bytes(3, "big")
        + level.to_bytes(2, "big")
    )


def encode_block(reports: list[dict]) -> bytes:
    body = b"".join(encode_record(report) for report in reports)
    return bytes([CATEGORY]) + (3 + len(body)).to_bytes(2, "big") + body


def decode_block(block: bytes) -> list[dict]:
    """Reports from one CAT021 data block."""
    if len(block) < 3 or block[0] != CATEGORY:
        raise ValueError("not a CAT021 data block")
    if int.from_bytes(block[1:3], "big") != len(block):
        raise ValueError("data block length does not match LEN")
    reports, at = [], 3
    while at < len(block):
        frns, octet_index = [], 0
        while True:
            octet = block[at]
            at += 1
            frns += [octet_index * 7 + bit + 1 for bit in range(7) if octet & (1 << (7 - bit))]
            octet_index += 1
            if not octet & 1:
                break
        if any(frn not in SUPPORTED for frn in frns):
            raise ValueError(f"unsupported CAT021 items: FRN {sorted(set(frns) - set(SUPPORTED))}")
        report = {}
        for frn in sorted(frns):
            if frn == FRN_SOURCE:
                report["sac"], report["sic"] = block[at], block[at + 1]
                at += 2
            elif frn == FRN_POSITION:
                report["lat"] = _signed(int.from_bytes(block[at : at + 3], "big"), 24) * LSB_DEG
                report["lon"] = _signed(int.from_bytes(block[at + 3 : at + 6], "big"), 24) * LSB_DEG
                at += 6
            elif frn == FRN_ADDRESS:
                report["address"] = int.from_bytes(block[at : at + 3], "big")
                at += 3
            elif frn == FRN_FLIGHT_LEVEL:
                report["flight_level"] = _signed(int.from_bytes(block[at : at + 2], "big"), 16) * FL_LSB
                at += 2
        if at > len(block):
            raise ValueError("record runs past the end of the data block")
        reports.append(report)
    return reports
