from surveillance_lab.integrity.tickets import (
    DATA_PATH,
    FALSE_TARGET,
    NUISANCE,
    REAL_EVENT,
    classify,
)


def finding(**overrides):
    base = {"kind": "jump", "common_mode": False, "stale": False, "near_hour_edge": False, "flags_on_aircraft": 1}
    return {**base, **overrides}


def test_feed_outage_is_a_data_path_ticket():
    assert classify(finding(kind="outage"))["category"] == DATA_PATH


def test_many_aircraft_at_once_is_blamed_on_the_data_path():
    assert classify(finding(common_mode=True))["category"] == DATA_PATH


def test_old_position_under_a_new_time_is_a_data_path_ticket():
    assert classify(finding(stale=True))["category"] == DATA_PATH


def test_flag_at_the_edge_of_the_hour_is_a_nuisance():
    assert classify(finding(near_hour_edge=True))["category"] == NUISANCE


def test_one_isolated_bad_report_is_a_false_target():
    ticket = classify(finding())
    assert ticket["category"] == FALSE_TARGET
    assert ticket["severity"] == "medium"


def test_repeated_unexplained_flags_on_one_aircraft_are_a_possible_real_event():
    ticket = classify(finding(flags_on_aircraft=3))
    assert ticket["category"] == REAL_EVENT
    assert ticket["severity"] == "high"


def test_data_path_label_wins_over_the_flag_count():
    # 14 aircraft jumping in one second is a feed problem, however many flags one of them got.
    assert classify(finding(common_mode=True, flags_on_aircraft=5))["category"] == DATA_PATH


def test_every_ticket_says_what_to_do():
    for overrides in ({}, {"kind": "outage"}, {"near_hour_edge": True}, {"flags_on_aircraft": 4}):
        assert classify(finding(**overrides))["action"]
