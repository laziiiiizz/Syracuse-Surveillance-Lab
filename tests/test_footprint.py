from surveillance_lab.integrity.footprint import (
    cell_of,
    learn_footprints,
    outside_footprint,
)


def training(serial: int, lat: float, lon: float, alt: float, copies: int = 60) -> list:
    return [(lat + i * 0.001, lon, alt, [serial]) for i in range(copies)]


def test_cells_group_nearby_reports_at_similar_altitude():
    assert cell_of(43.11, -76.11, 9_500) == cell_of(43.14, -76.13, 9_900)
    assert cell_of(43.11, -76.11, 9_500) != cell_of(43.11, -76.11, 3_000)


def test_report_inside_a_receivers_footprint_is_not_flagged():
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000))
    assert outside_footprint((43.01, -76.0, 10_000, [1]), footprints) is False


def test_report_heard_only_where_its_receivers_never_heard_anything_is_flagged():
    footprints = learn_footprints(
        training(1, 43.0, -76.0, 10_000) + training(2, 43.0, -76.0, 10_000) + training(3, 43.5, -75.7, 10_000)
    )
    assert outside_footprint((43.5, -75.7, 10_000, [1, 2]), footprints) is True


def test_cell_no_receiver_ever_covered_gives_no_verdict():
    # Real case: KSYR 2026-11-12 03Z, all 1,178 first flags were cells with no training traffic.
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000) + training(2, 43.0, -76.0, 10_000))
    assert outside_footprint((43.5, -75.7, 10_000, [1, 2]), footprints) is None


def test_one_receiver_with_the_cell_is_enough():
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000) + training(2, 43.5, -75.7, 10_000))
    assert outside_footprint((43.5, -75.7, 10_000, [1, 2]), footprints) is False


def test_cell_with_too_few_training_reports_gives_no_verdict():
    # Real case a45592, KSYR 2026-11-19 20Z: a box-corner cell with thin training data was flagged.
    thin = training(3, 43.5, -75.7, 10_000, copies=2)
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000) + training(2, 43.0, -76.0, 10_000) + thin)
    assert outside_footprint((43.5, -75.7, 10_000, [1, 2]), footprints) is None


def test_single_receiver_gives_no_verdict_when_two_are_required():
    # Real case, wide KSYR box 2026-11-19 20Z: 20 of 66 flags were heard by one receiver only.
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000) + training(3, 43.5, -75.7, 10_000))
    assert outside_footprint((43.5, -75.7, 10_000, [1]), footprints) is True
    assert outside_footprint((43.5, -75.7, 10_000, [1]), footprints, min_receivers=2) is None


def test_no_verdict_when_no_receiver_has_enough_history():
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000, copies=3))
    assert outside_footprint((43.5, -75.7, 10_000, [1]), footprints) is None


def test_margin_accepts_a_report_just_past_a_receivers_known_range():
    # Real case: wide box 2026-11-19 20Z, 50 of 53 flags were 1-3 cells past known cells, smooth tracks.
    footprints = learn_footprints(
        training(1, 43.0, -76.0, 10_000) + training(2, 43.0, -76.0, 10_000) + training(3, 43.25, -76.0, 10_000)
    )
    report = (43.25, -76.0, 10_000, [1, 2])
    assert outside_footprint(report, footprints, margin_cells=2) is False
    assert outside_footprint(report, footprints, margin_cells=1) is True
    assert outside_footprint(report, footprints) is True


def test_margin_only_counts_cells_in_the_same_altitude_band():
    footprints = learn_footprints(
        training(1, 43.0, -76.0, 3_000) + training(2, 43.0, -76.0, 3_000) + training(3, 43.0, -76.0, 10_000)
    )
    assert outside_footprint((43.0, -76.0, 10_000, [1, 2]), footprints, margin_cells=3) is True


def test_cells_far_apart_in_longitude_are_different():
    assert cell_of(43.11, -76.11, 9_500) != cell_of(43.11, -76.61, 9_500)
    assert cell_of(43.11, -76.11, 9_500) == (431, -762, 4)


def test_receiver_never_seen_in_training_is_ignored_not_an_error():
    footprints = learn_footprints(training(1, 43.0, -76.0, 10_000))
    assert outside_footprint((43.01, -76.0, 10_000, [99, 1]), footprints) is False
