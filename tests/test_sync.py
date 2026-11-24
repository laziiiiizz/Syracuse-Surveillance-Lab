from surveillance_lab.mlat.sync import cover_with_references


def test_one_transmitter_seen_by_every_sensor_is_enough():
    seen = {"tower": {"a", "b", "c"}, "hill": {"a"}}
    assert cover_with_references(["a", "b", "c"], seen) == ["tower"]


def test_sensors_hidden_from_the_best_site_get_a_second_transmitter():
    seen = {"tower": {"a", "b"}, "north": {"c"}, "east": {"b"}}
    assert cover_with_references(["a", "b", "c"], seen) == ["tower", "north"]


def test_each_sensor_can_be_required_to_see_two_transmitters():
    seen = {"tower": {"a", "b", "c"}, "north": {"a", "b"}, "east": {"c"}}
    assert cover_with_references(["a", "b", "c"], seen, each_sees=2) == ["tower", "north", "east"]


def test_sensor_no_site_can_see_is_reported_not_hidden():
    seen = {"tower": {"a"}}
    assert cover_with_references(["a", "b"], seen) is None


def test_site_seen_only_by_other_receivers_is_not_worth_anything():
    # "far" is seen by three receivers that are not part of this layout.
    seen = {"far": {"x", "y", "z"}, "tower": {"a", "b"}, "north": {"c"}}
    assert cover_with_references(["a", "b", "c"], seen) == ["tower", "north"]


def test_sensor_seen_by_two_chosen_sites_does_not_block_the_result():
    # b sees both sites; it needs one transmitter and must not be counted below zero.
    seen = {"tower": {"a", "b"}, "north": {"b", "c"}}
    assert cover_with_references(["a", "b", "c"], seen) == ["tower", "north"]
