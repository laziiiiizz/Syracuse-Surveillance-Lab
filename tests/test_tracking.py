from surveillance_lab.mlat.tracking import reachable


def test_fix_one_second_and_300_m_after_the_last_one_is_reachable():
    assert reachable((43.0027, -76.0), previous=(43.0, -76.0), dt_s=1.0) is True


def test_mirror_fix_tens_of_km_away_is_not_reachable():
    # Real case: LocaRDS 3-receiver fixes, accepted p90 54 km (mirror solutions inside the horizon).
    assert reachable((43.3, -76.0), previous=(43.0, -76.0), dt_s=5.0) is False


def test_no_previous_fix_or_stale_one_gives_no_verdict():
    assert reachable((43.0, -76.0), previous=None, dt_s=1.0) is None
    assert reachable((43.0, -76.0), previous=(43.0, -76.0), dt_s=120.0) is None
