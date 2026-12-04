from surveillance_lab.mlat.resilience import depth, losing_one, place_for_depth

TARGETS = ["runway", "taxiway"]
# Which sites see which targets (a stand-in for terrain line of sight).
VIEW = {
    "a": {"runway", "taxiway"},
    "b": {"runway", "taxiway"},
    "c": {"runway"},
    "d": {"taxiway"},
    "e": {"runway", "taxiway"},
}


def sees(site, target):
    return target in VIEW[site]


def test_depth_is_the_fewest_sensors_on_any_target():
    assert depth(["a", "c", "d"], TARGETS, sees) == 2
    assert depth(["c"], TARGETS, sees) == 0


def test_losing_one_reports_the_worst_single_loss():
    # Without "a", the taxiway is seen only by "d".
    worst_depth, worst_site = losing_one(["a", "c", "d"], TARGETS, sees)
    assert worst_depth == 1
    assert worst_site == "a"


def test_place_for_depth_prefers_sites_that_see_both_targets():
    chosen = place_for_depth(list(VIEW), TARGETS, count=3, sees=sees, depth_goal=3)
    assert sorted(chosen) == ["a", "b", "e"]
    assert depth(chosen, TARGETS, sees) == 3
