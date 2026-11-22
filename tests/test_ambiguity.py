import pytest
from test_mlat import arrival_times

from surveillance_lab.integrity.kinematics import distance_m
from surveillance_lab.mlat.ambiguity import unambiguous_fix

RECEIVERS = [(43.05, -76.20, 150.0), (43.40, -76.10, 200.0), (43.10, -75.70, 120.0)]


def test_aircraft_inside_the_triangle_has_one_solution():
    truth = (43.20, -75.95, 9_000.0)
    fix = unambiguous_fix(RECEIVERS, arrival_times(truth, RECEIVERS), truth[2])
    assert distance_m(*fix, *truth[:2]) == pytest.approx(0, abs=1)


def test_aircraft_with_a_mirror_solution_gives_no_fix():
    # Found by search: from (42.6, -76.6) the same time differences also fit (42.933, -76.235), 48 km away.
    truth = (42.60, -76.60, 9_000.0)
    assert unambiguous_fix(RECEIVERS, arrival_times(truth, RECEIVERS), truth[2]) is None


def test_fewer_than_three_receivers_give_no_fix():
    truth = (43.20, -75.95, 9_000.0)
    assert unambiguous_fix(RECEIVERS[:2], arrival_times(truth, RECEIVERS[:2]), truth[2]) is None
