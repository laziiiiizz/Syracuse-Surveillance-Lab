"""ASTERIX Category 020 (multilateration target reports), the items an MLAT fix needs, as in
EUROCONTROL ASTERIX Part 14 Ed. 1.11 (2 July 2025).

Supported items (FRN in the standard UAP): I020/010 data source (1), I020/020 target report
descriptor, first octet only (2), I020/140 time of day (3), I020/041 position in WGS-84 (4) and
I020/220 target address (12). A record with any other item set is refused rather than skipped,
because the length of unknown items is not known here.
"""

from surveillance_lab.asterix.octets import fspec, read_fspec, signed

CATEGORY = 20
LSB_DEG = 180 / 2**25
TIME_LSB_S = 1 / 128
DAY_S = 86_400

FRN_SOURCE = 1
FRN_DESCRIPTOR = 2
FRN_TIME = 3
FRN_POSITION = 4
FRN_ADDRESS = 12
SUPPORTED = (FRN_SOURCE, FRN_DESCRIPTOR, FRN_TIME, FRN_POSITION, FRN_ADDRESS)

# I020/020 first octet: bit 7 (MS) marks a Mode S 1090 MHz multilateration fix; bit 1 is FX.
MODE_S_MLAT = 0x40


def encode_record(fix: dict) -> bytes:
    """One record from a dict with sac, sic, time_of_day (s after midnight UTC), lat, lon, address."""
    time = round((fix["time_of_day"] % DAY_S) / TIME_LSB_S)
    lat = round(fix["lat"] / LSB_DEG) & 0xFFFFFFFF
    lon = round(fix["lon"] / LSB_DEG) & 0xFFFFFFFF
    return (
        fspec(list(SUPPORTED))
        + bytes([fix["sac"], fix["sic"], MODE_S_MLAT])
        + time.to_bytes(3, "big")
        + lat.to_bytes(4, "big")
        + lon.to_bytes(4, "big")
        + fix["address"].to_bytes(3, "big")
    )


def encode_block(fixes: list[dict]) -> bytes:
    """One CAT020 data block: category, 2-octet length (header included), then the records."""
    body = b"".join(encode_record(fix) for fix in fixes)
    return bytes([CATEGORY]) + (3 + len(body)).to_bytes(2, "big") + body


def decode_block(block: bytes) -> list[dict]:
    """Fixes from one CAT020 data block."""
    if len(block) < 3 or block[0] != CATEGORY:
        raise ValueError("not a CAT020 data block")
    if int.from_bytes(block[1:3], "big") != len(block):
        raise ValueError("data block length does not match LEN")
    fixes, at = [], 3
    while at < len(block):
        frns, at = read_fspec(block, at)
        unknown = sorted(set(frns) - set(SUPPORTED))
        if unknown:
            raise ValueError(f"unsupported CAT020 items: FRN {unknown}")
        fix = {}
        for frn in sorted(frns):
            if frn == FRN_SOURCE:
                fix["sac"], fix["sic"] = block[at], block[at + 1]
                at += 2
            elif frn == FRN_DESCRIPTOR:
                if block[at] & 1:
                    raise ValueError("extended I020/020 is not supported")
                fix["multilateration"] = bool(block[at] & MODE_S_MLAT)
                at += 1
            elif frn == FRN_TIME:
                fix["time_of_day"] = int.from_bytes(block[at : at + 3], "big") * TIME_LSB_S
                at += 3
            elif frn == FRN_POSITION:
                fix["lat"] = signed(int.from_bytes(block[at : at + 4], "big"), 32) * LSB_DEG
                fix["lon"] = signed(int.from_bytes(block[at + 4 : at + 8], "big"), 32) * LSB_DEG
                at += 8
            elif frn == FRN_ADDRESS:
                fix["address"] = int.from_bytes(block[at : at + 3], "big")
                at += 3
        if at > len(block):
            raise ValueError("record runs past the end of the data block")
        fixes.append(fix)
    return fixes
