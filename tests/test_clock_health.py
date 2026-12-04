from surveillance_lab.mlat.clock_health import bad_windows


def test_sensor_whose_clock_agrees_has_no_bad_window():
    samples = [(t, 1e-7) for t in range(60)]
    assert bad_windows(samples) == []


def test_sensor_a_whole_second_off_for_20_s_has_two_bad_windows():
    # Real case: LocaRDS sensor 134, implied emission time exactly +1,000.000 ms in tail claims.
    samples = [(t, 1e-7) for t in range(30)] + [(t, 1.0) for t in range(30, 50)] + [(t, 1e-7) for t in range(50, 80)]
    assert bad_windows(samples) == [(30, 1.0), (40, 1.0)]


def test_one_odd_sample_does_not_make_a_bad_window():
    samples = [(t, 1e-7) for t in range(20)] + [(5.5, 0.4)]
    assert bad_windows(samples) == []


def test_window_with_too_few_samples_is_not_judged():
    assert bad_windows([(0, 1.0), (1, 1.0)]) == []


def test_window_with_exactly_the_minimum_samples_is_judged():
    samples = [(1795200000.0 + t, 1.0) for t in range(3)]
    assert bad_windows(samples, min_samples=3) == [(1795200000.0, 1.0)]


def test_deviation_exactly_at_the_limit_is_not_a_fault():
    samples = [(1795200000.0 + t, 1e-3) for t in range(5)]
    assert bad_windows(samples, max_deviation_s=1e-3) == []
