"""ASTERIX Category 021 (ADS-B target reports), a few data items, as in EUROCONTROL-SPEC-0149-12 Ed. 2.6.

Supported items (FRN in the standard UAP): I021/010 data source (1), I021/040 target report
descriptor (2), I021/130 position in WGS-84 (6), I021/080 target address (11), I021/145 flight
level (21). A record with any other item set is refused rather than skipped, because the length of
unknown items is not known here.

I021/040 is written only for a report that carries a verdict. Its first extension holds the
Confidence Level (0 report valid, 1 report suspect, 2 no information), which is where Valid,
Invalid and Unknown go. Its second extension holds the reasons a report is suspect; bit 6 (IPC) is
set when "the position reported by the target was validated by an independent means and a
discrepancy was detected", which here means the receive-time check failed. The physics checks use
the target's own reports, so they make a report suspect without setting IPC.
"""

from surveillance_lab.asterix.octets import fspec, read_fspec, signed

CATEGORY = 21
LSB_DEG = 180 / 2**23
FL_LSB = 0.25

FRN_SOURCE = 1
FRN_DESCRIPTOR = 2
FRN_POSITION = 6
FRN_ADDRESS = 11
FRN_FLIGHT_LEVEL = 21
SUPPORTED = (FRN_SOURCE, FRN_DESCRIPTOR, FRN_POSITION, FRN_ADDRESS, FRN_FLIGHT_LEVEL)

# I021/040 primary octet: ATP 0 (24-bit ICAO address), ARC 2 (altitude reporting capability unknown),
# RC 0, RAB 0, FX 1 into the first extension.
DESCRIPTOR_PRIMARY = 0b000_10_0_0_1
CONFIDENCE = {"Valid": 0, "Invalid": 1, "Unknown": 2}
CONFIDENCE_NAMES = {0: "valid", 1: "suspect", 2: "no information", 3: "reserved"}
IPC = 0x20


def descriptor(report: dict) -> bytes:
    """I021/040 for a report with a verdict: primary octet and both extensions."""
    first = (CONFIDENCE[report["verdict"]] << 1) | 1
    second = IPC if report.get("independent_check_failed") else 0
    return bytes([DESCRIPTOR_PRIMARY, first, second])


def encode_record(report: dict) -> bytes:
    """One record from a dict with sac, sic, address, lat, lon, flight_level and optionally verdict
    (Valid / Invalid / Unknown) and independent_check_failed."""
    lat = round(report["lat"] / LSB_DEG) & 0xFFFFFF
    lon = round(report["lon"] / LSB_DEG) & 0xFFFFFF
    level = round(report["flight_level"] / FL_LSB) & 0xFFFF
    has_verdict = "verdict" in report
    frns = [frn for frn in SUPPORTED if frn != FRN_DESCRIPTOR or has_verdict]
    return (
        fspec(frns)
        + bytes([report["sac"], report["sic"]])
        + (descriptor(report) if has_verdict else b"")
        + lat.to_bytes(3, "big")
        + lon.to_bytes(3, "big")
        + report["address"].to_bytes(3, "big")
        + level.to_bytes(2, "big")
    )


def encode_block(reports: list[dict]) -> bytes:
    """One CAT021 data block: category, 2-octet length (header included), then the records."""
    body = b"".join(encode_record(report) for report in reports)
    return bytes([CATEGORY]) + (3 + len(body)).to_bytes(2, "big") + body


def decode_descriptor(block: bytes, at: int, report: dict) -> int:
    """Read I021/040 at `at` into `report`; returns the position after it."""
    octets = []
    while True:
        if at >= len(block):
            raise ValueError("I021/040 runs past the end of the data block")
        octets.append(block[at])
        at += 1
        if not octets[-1] & 1:
            break
    if len(octets) > 1:
        report["confidence"] = CONFIDENCE_NAMES[(octets[1] >> 1) & 0b11]
    report["independent_check_failed"] = len(octets) > 2 and bool(octets[2] & IPC)
    return at


def decode_block(block: bytes) -> list[dict]:
    """Reports from one CAT021 data block."""
    if len(block) < 3 or block[0] != CATEGORY:
        raise ValueError("not a CAT021 data block")
    if int.from_bytes(block[1:3], "big") != len(block):
        raise ValueError("data block length does not match LEN")
    reports, at = [], 3
    while at < len(block):
        frns, at = read_fspec(block, at)
        if any(frn not in SUPPORTED for frn in frns):
            raise ValueError(f"unsupported CAT021 items: FRN {sorted(set(frns) - set(SUPPORTED))}")
        report = {}
        for frn in sorted(frns):
            if frn == FRN_SOURCE:
                report["sac"], report["sic"] = block[at], block[at + 1]
                at += 2
            elif frn == FRN_DESCRIPTOR:
                at = decode_descriptor(block, at, report)
            elif frn == FRN_POSITION:
                report["lat"] = signed(int.from_bytes(block[at : at + 3], "big"), 24) * LSB_DEG
                report["lon"] = signed(int.from_bytes(block[at + 3 : at + 6], "big"), 24) * LSB_DEG
                at += 6
            elif frn == FRN_ADDRESS:
                report["address"] = int.from_bytes(block[at : at + 3], "big")
                at += 3
            elif frn == FRN_FLIGHT_LEVEL:
                report["flight_level"] = signed(int.from_bytes(block[at : at + 2], "big"), 16) * FL_LSB
                at += 2
        if at > len(block):
            raise ValueError("record runs past the end of the data block")
        reports.append(report)
    return reports
