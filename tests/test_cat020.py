import pytest

from surveillance_lab.asterix.cat020 import LSB_DEG, decode_block, encode_block

FIX = {"sac": 1, "sic": 2, "time_of_day": 36_000.5, "lat": 43.0, "lon": -76.0, "address": 0xA12B99}

# Worked by hand from EUROCONTROL ASTERIX Part 14 (CAT020) Ed. 1.11:
# 14            category 20
# 00 16         block length 22 octets
# f1 08         FSPEC: FRN 1-4 (010, 020, 140, 041) + FX, then FRN 12 (220) = bit 4 of octet 2
# 01 02         I020/010 SAC 1, SIC 2
# 40            I020/020 MS = Mode S 1090 MHz multilateration, no extension
# 46 50 40      I020/140 36,000.5 s * 128 = 4,608,064
# 00 7a 4f a5   I020/041 latitude 43.0 * 2^25 / 180 = 8,015,781
# ff 27 d2 7d   I020/041 longitude -76.0 * 2^25 / 180 = -14,166,403, two's complement
# a1 2b 99      I020/220 target address
WORKED = bytes.fromhex("14 00 16 f1 08 01 02 40 46 50 40 00 7a 4f a5 ff 27 d2 7d a1 2b 99")


def test_fix_encodes_to_the_bytes_worked_from_the_spec():
    assert encode_block([FIX]) == WORKED


def test_decoding_gives_the_fix_back_within_one_lsb():
    decoded = decode_block(WORKED)[0]
    assert (decoded["sac"], decoded["sic"], decoded["address"]) == (1, 2, 0xA12B99)
    assert decoded["time_of_day"] == 36_000.5
    assert decoded["lat"] == pytest.approx(43.0, abs=LSB_DEG)
    assert decoded["lon"] == pytest.approx(-76.0, abs=LSB_DEG)
    assert decoded["multilateration"] is True


def test_southern_and_western_positions_keep_their_sign():
    fix = dict(FIX, lat=-33.9, lon=151.2, sac=25, sic=201)
    decoded = decode_block(encode_block([fix]))[0]
    assert decoded["lat"] == pytest.approx(-33.9, abs=LSB_DEG)
    assert decoded["lon"] == pytest.approx(151.2, abs=LSB_DEG)
    assert (decoded["sac"], decoded["sic"]) == (25, 201)


def test_time_of_day_wraps_at_midnight():
    # The item counts seconds since midnight UTC in 24 bits and is reset each day.
    decoded = decode_block(encode_block([dict(FIX, time_of_day=86_400.0 + 12.25)]))[0]
    assert decoded["time_of_day"] == 12.25


def test_several_fixes_in_one_block():
    fixes = [dict(FIX, address=0x100000 + i, time_of_day=100.0 + i) for i in range(3)]
    decoded = decode_block(encode_block(fixes))
    assert [d["address"] for d in decoded] == [0x100000, 0x100001, 0x100002]


def test_wrong_category_length_or_unknown_item_is_refused():
    with pytest.raises(ValueError):
        decode_block(bytes([21]) + WORKED[1:])
    with pytest.raises(ValueError):
        decode_block(WORKED[:-1])
    unknown = bytearray(WORKED)
    unknown[4] |= 0x40  # also set FRN 9 (I020/202), whose length this decoder does not handle
    with pytest.raises(ValueError):
        decode_block(bytes(unknown))


def test_block_with_a_header_and_no_records_is_empty_not_an_error():
    assert decode_block(bytes([20, 0, 3])) == []


def test_block_cut_inside_the_fspec_is_refused_cleanly():
    # FSPEC octet with FX set and nothing after it.
    with pytest.raises(ValueError):
        decode_block(bytes([20, 0, 4, 0xF1]))
