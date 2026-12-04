import pytest

from surveillance_lab.asterix.cat021 import LSB_DEG, decode_block, encode_block

REPORT = {"sac": 1, "sic": 2, "address": 0xA12B99, "lat": 43.0, "lon": -76.0, "flight_level": 350.0}

# Worked by hand from EUROCONTROL-SPEC-0149-12 Ed. 2.6: CAT 21, LEN 19, FSPEC 85 11 02
# (FRN 1, 6 | 11 | 21), then I021/010, I021/130, I021/080, I021/145 in FRN order.
EXPECTED = bytes.fromhex("15 0013 851102 0102 1e93e9 c9f49f a12b99 0578")


def test_report_encodes_to_the_bytes_worked_from_the_spec():
    assert encode_block([REPORT]) == EXPECTED


def test_decoding_gives_the_report_back_within_one_lsb():
    (decoded,) = decode_block(EXPECTED)
    assert decoded["sac"] == 1 and decoded["sic"] == 2 and decoded["address"] == 0xA12B99
    assert decoded["lat"] == pytest.approx(43.0, abs=LSB_DEG)
    assert decoded["lon"] == pytest.approx(-76.0, abs=LSB_DEG)
    assert decoded["flight_level"] == 350.0


def test_several_records_in_one_block():
    second = dict(REPORT, address=0xABCDEF, lat=-12.5, flight_level=-10.25)
    decoded = decode_block(encode_block([REPORT, second]))
    assert [r["address"] for r in decoded] == [0xA12B99, 0xABCDEF]
    assert decoded[1]["flight_level"] == -10.25


def test_wrong_category_or_length_is_refused():
    with pytest.raises(ValueError):
        decode_block(b"\x30" + EXPECTED[1:])
    with pytest.raises(ValueError):
        decode_block(EXPECTED[:-1])


def test_source_codes_are_read_from_their_own_octets():
    report = dict(REPORT, sac=25, sic=201)
    decoded = decode_block(encode_block([report]))[0]
    assert (decoded["sac"], decoded["sic"]) == (25, 201)


# Same report with a verdict. I021/040 (FRN 2) appears, so the FSPEC becomes c5 11 02 and LEN 22.
# Primary 11: ATP 0 (24-bit ICAO), ARC 2 (unknown), RC 0, RAB 0, FX 1.
# First extension 03: CL 1 (report suspect) in bits 3-2, FX 1.
# Second extension 20: IPC (bit 6) independent position check failed, FX 0.
SUSPECT = bytes.fromhex("15 0016 c51102 0102 110320 1e93e9 c9f49f a12b99 0578")


def test_receive_time_failure_is_sent_as_suspect_with_ipc():
    report = dict(REPORT, verdict="Invalid", independent_check_failed=True)
    assert encode_block([report]) == SUSPECT
    decoded = decode_block(SUSPECT)[0]
    assert decoded["confidence"] == "suspect"
    assert decoded["independent_check_failed"] is True


def test_physics_failure_is_suspect_without_ipc():
    decoded = decode_block(encode_block([dict(REPORT, verdict="Invalid")]))[0]
    assert (decoded["confidence"], decoded["independent_check_failed"]) == ("suspect", False)


def test_valid_and_unknown_map_to_their_confidence_levels():
    for verdict, level in (("Valid", "valid"), ("Unknown", "no information")):
        decoded = decode_block(encode_block([dict(REPORT, verdict=verdict)]))[0]
        assert decoded["confidence"] == level


def test_report_without_a_verdict_keeps_the_old_bytes():
    assert encode_block([REPORT]) == EXPECTED


def test_block_with_only_a_header_holds_no_reports():
    assert decode_block(bytes([21, 0, 3])) == []


def test_unsupported_item_is_named_in_the_error():
    # FSPEC 0x20 sets FRN 3 (I021/161 track number), which this decoder does not read.
    with pytest.raises(ValueError, match=r"FRN \[3\]"):
        decode_block(bytes([21, 0, 4, 0x20]))
