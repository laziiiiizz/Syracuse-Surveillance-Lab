from surveillance_lab.integrity.freshness import MAX_AGE_S, is_fresh


def test_row_heard_a_second_ago_is_fresh():
    assert is_fresh(row_time=1000, last_contact=999.4, last_position=999.0) is True


def test_row_repeating_an_old_message_is_stale():
    # Real case ab282b: values repeated for minutes after coverage was lost.
    assert is_fresh(row_time=1000, last_contact=1000 - MAX_AGE_S - 5, last_position=1000 - MAX_AGE_S - 5) is False


def test_recent_contact_with_an_old_position_is_stale():
    assert is_fresh(row_time=1000, last_contact=999.5, last_position=1000 - MAX_AGE_S - 1) is False


def test_missing_timestamps_are_stale():
    assert is_fresh(row_time=1000, last_contact=None, last_position=999.0) is False
    assert is_fresh(row_time=1000, last_contact=999.0, last_position=float("nan")) is False
