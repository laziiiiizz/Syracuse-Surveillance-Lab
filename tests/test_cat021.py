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
