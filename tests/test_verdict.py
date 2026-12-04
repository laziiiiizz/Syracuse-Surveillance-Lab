from surveillance_lab.integrity.verdict import (
    INVALID,
    UNKNOWN,
    VALID,
    report_verdict,
    track_grade,
)


def test_fresh_report_heard_twice_and_passing_every_check_is_valid():
    assert report_verdict(fresh=True, receivers=2, failed=[]) == VALID


def test_failed_check_makes_the_report_invalid():
    assert report_verdict(fresh=True, receivers=5, failed=["jump"]) == INVALID


def test_stale_report_is_unknown_even_if_a_check_failed():
    # A repeated old position makes the jump check fire on its own; that says nothing about the aircraft.
    assert report_verdict(fresh=False, receivers=5, failed=["jump"]) == UNKNOWN


def test_report_heard_by_one_receiver_only_is_unknown():
    assert report_verdict(fresh=True, receivers=1, failed=[]) == UNKNOWN


def test_grade_counts_independent_confirmations():
    assert track_grade(median_receivers=3, altitude_agrees=True, motion_consistent=True) == 3
    assert track_grade(median_receivers=1, altitude_agrees=True, motion_consistent=True) == 2
    assert track_grade(median_receivers=3, altitude_agrees=False, motion_consistent=False) == 1


def test_altitude_that_could_not_be_judged_does_not_count_as_confirmation():
    assert track_grade(median_receivers=3, altitude_agrees=None, motion_consistent=True) == 2


def test_track_heard_by_exactly_two_receivers_counts_as_confirmed():
    assert track_grade(median_receivers=2.0, altitude_agrees=None, motion_consistent=False) == 1
