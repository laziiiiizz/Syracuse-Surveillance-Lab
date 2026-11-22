import math

from surveillance_lab.mlat.geometry import greedy_placement, hdop, placement_score

TARGET = (43.111, -76.106, 130.0)
SQUARE = [(43.13, -76.13, 130.0), (43.13, -76.08, 130.0), (43.09, -76.08, 130.0), (43.09, -76.13, 130.0)]


def test_receivers_around_the_target_give_a_small_hdop():
    assert hdop(TARGET, SQUARE) < 2.0


def test_receivers_all_on_one_line_give_a_poor_hdop():
    line = [(43.111, -76.20 + i * 0.01, 130.0) for i in range(4)]
    assert hdop((43.20, -76.10, 130.0), line) > 5 * hdop(TARGET, SQUARE)


def test_target_far_outside_the_receivers_is_worse_than_inside():
    assert hdop((43.40, -76.106, 130.0), SQUARE) > hdop(TARGET, SQUARE)


def test_fewer_than_three_receivers_has_no_hdop():
    assert math.isinf(hdop(TARGET, SQUARE[:2]))


def test_greedy_placement_picks_sites_that_surround_the_targets():
    candidates = SQUARE + [(43.115, -76.105, 130.0), (43.116, -76.104, 130.0)]
    chosen = greedy_placement(candidates, [TARGET], count=4)
    assert sorted(chosen) == sorted(SQUARE)


def test_a_target_no_site_can_see_counts_as_uncovered():
    def sees(site, target):
        return site != SQUARE[0]

    uncovered, _ = placement_score(SQUARE, [TARGET], sees)
    assert uncovered == 0
    blind = lambda site, target: False  # noqa: E731
    uncovered, mean = placement_score(SQUARE, [TARGET], blind)
    assert uncovered == 1 and math.isinf(mean)


def test_placement_avoids_a_site_hidden_by_terrain():
    # Real case: three KSYR candidate sites at 6 km see 0, 0 and 1 of 25 surface targets.
    hidden = SQUARE[0]
    replacement = (43.13, -76.105, 130.0)
    candidates = SQUARE + [replacement]

    def sees(site, target):
        return site != hidden

    chosen = greedy_placement(candidates, [TARGET], count=4, sees=sees)
    assert hidden not in chosen and replacement in chosen
