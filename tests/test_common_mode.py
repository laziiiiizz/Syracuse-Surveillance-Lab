from surveillance_lab.integrity.common_mode import split_common_mode


def test_lone_flag_stays_with_the_aircraft():
    flags = [("a1", 100.0), ("a2", 900.0)]
    assert split_common_mode(flags) == (flags, [])


def test_many_aircraft_flagged_at_the_same_moment_is_a_data_path_event():
    # Real case: wide box 2026-11-19 20Z, 14 aircraft flagged within one second after a 2.5 s data gap.
    crowd = [(f"c{i}", 151.8 + i * 0.01) for i in range(14)]
    lone = [("a1", 900.0)]
    aircraft, common = split_common_mode(crowd + lone)
    assert aircraft == lone
    assert sorted(common) == sorted(crowd)


def test_one_aircraft_with_many_flags_is_not_common_mode():
    flags = [("a1", 100.0 + i * 0.1) for i in range(10)]
    assert split_common_mode(flags) == (flags, [])
