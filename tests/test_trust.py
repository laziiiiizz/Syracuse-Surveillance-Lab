import pytest

from surveillance_lab.integrity.trust import trust_score


def test_clean_aircraft_scores_100():
    assert trust_score(reports=100, jumps=0, outside_footprint=0, judged_footprint=80, altitude_outlier=False) == 100


def test_each_check_lowers_the_score_by_its_weight():
    jumps_only = trust_score(reports=100, jumps=10, outside_footprint=0, judged_footprint=80, altitude_outlier=False)
    altitude_only = trust_score(reports=100, jumps=0, outside_footprint=0, judged_footprint=80, altitude_outlier=True)
    footprint_only = trust_score(reports=100, jumps=0, outside_footprint=40, judged_footprint=80, altitude_outlier=False)
    assert jumps_only == pytest.approx(100 - 40)
    assert altitude_only == pytest.approx(100 - 30)
    assert footprint_only == pytest.approx(100 - 30 * 0.5)


def test_few_jumps_in_a_long_track_still_cost_points():
    # Real case: 5 planted 5.5 km jumps in an 807-report track scored 99.8 with a share-based penalty.
    score = trust_score(reports=807, jumps=5, outside_footprint=0, judged_footprint=452, altitude_outlier=False)
    assert score == pytest.approx(60)
    assert trust_score(reports=807, jumps=1, outside_footprint=0, judged_footprint=452, altitude_outlier=False) < 90


def test_footprint_needs_enough_judged_reports():
    # Real case: a45592, one box-edge report, scored 70.
    assert trust_score(reports=1, jumps=0, outside_footprint=1, judged_footprint=1, altitude_outlier=False) == 100


def test_score_never_goes_below_zero():
    assert trust_score(reports=10, jumps=10, outside_footprint=10, judged_footprint=10, altitude_outlier=True) == 0


def test_no_footprint_evidence_does_not_lower_the_score():
    assert trust_score(reports=50, jumps=0, outside_footprint=0, judged_footprint=0, altitude_outlier=False) == 100


def test_zero_reports_has_no_score():
    assert trust_score(reports=0, jumps=0, outside_footprint=0, judged_footprint=0, altitude_outlier=False) is None


def test_one_jump_costs_a_third_of_the_jump_weight():
    # 40 points spread over 3 jumps: one jump costs 13.33.
    assert trust_score(100, 1, 0, 0, False) == pytest.approx(100 - 40 / 3)
