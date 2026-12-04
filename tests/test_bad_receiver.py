from test_mlat import AIRCRAFT, RECEIVERS, arrival_times

from surveillance_lab.mlat.bad_receiver import find_bad_receiver

START = (43.2, -76.0)


def test_clean_times_name_no_receiver():
    times = arrival_times(AIRCRAFT, RECEIVERS, noise_s=20e-9)
    assert find_bad_receiver(RECEIVERS, times, AIRCRAFT[2], START) is None


def test_receiver_with_a_late_timestamp_is_named():
    # 3 microseconds late is about 900 m of range: enough to spoil the fix.
    times = arrival_times(AIRCRAFT, RECEIVERS, noise_s=20e-9)
    times[3] += 3e-6
    assert find_bad_receiver(RECEIVERS, times, AIRCRAFT[2], START) == 3


def test_four_receivers_are_too_few_to_blame_one():
    # Leaving one of four out keeps three, which always fit exactly, so every receiver looks guilty.
    times = arrival_times(AIRCRAFT, RECEIVERS[:4], noise_s=20e-9)
    times[1] += 3e-6
    assert find_bad_receiver(RECEIVERS[:4], times, AIRCRAFT[2], START) is None


def test_two_bad_receivers_are_not_blamed_on_one():
    six = [*RECEIVERS, (43.25, -76.35, 250.0)]
    times = arrival_times(AIRCRAFT, six, noise_s=20e-9)
    times[1] += 3e-6
    times[4] -= 4e-6
    assert find_bad_receiver(six, times, AIRCRAFT[2], START) is None


def test_exact_times_name_no_receiver():
    times = arrival_times(AIRCRAFT, RECEIVERS)
    assert find_bad_receiver(RECEIVERS, times, AIRCRAFT[2], start=(43.2, -76.0)) is None


def test_small_timing_error_that_keeps_the_fix_good_is_not_blamed():
    # 100 ns is about 30 m of range: the fix stays under the 100 m residual limit, so no one is named.
    times = arrival_times(AIRCRAFT, RECEIVERS)
    times[3] += 100e-9
    assert find_bad_receiver(RECEIVERS, times, AIRCRAFT[2], START) is None
