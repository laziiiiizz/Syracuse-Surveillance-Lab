import pytest
from test_mlat import AIRCRAFT, RECEIVERS, arrival_times

from surveillance_lab.integrity.kinematics import moved
from surveillance_lab.mlat.verification import claim_fits_times, repair_whole_seconds


def test_true_position_fits_noisy_arrival_times():
    times = arrival_times(AIRCRAFT, RECEIVERS, noise_s=50e-9)
    assert claim_fits_times(AIRCRAFT[:2], RECEIVERS, times, AIRCRAFT[2]) is True


def test_position_moved_5_km_does_not_fit():
    times = arrival_times(AIRCRAFT, RECEIVERS, noise_s=50e-9)
    claimed = moved(AIRCRAFT[0], AIRCRAFT[1], 5_000, 30)
    assert claim_fits_times(claimed, RECEIVERS, times, AIRCRAFT[2]) is False


def test_fewer_than_three_receivers_give_no_verdict():
    times = arrival_times(AIRCRAFT, RECEIVERS[:2])
    assert claim_fits_times(AIRCRAFT[:2], RECEIVERS[:2], times, AIRCRAFT[2]) is None


def test_one_sensor_a_whole_second_off_does_not_blame_the_aircraft():
    # Real case: LocaRDS sensor 134 was exactly +1,000.000 ms off in tail claims.
    times = arrival_times(AIRCRAFT, RECEIVERS, noise_s=50e-9)
    times[2] += 1.0
    assert claim_fits_times(AIRCRAFT[:2], RECEIVERS, times, AIRCRAFT[2]) is True


def test_moved_claim_still_fails_when_one_sensor_is_dropped():
    times = arrival_times(AIRCRAFT, RECEIVERS, noise_s=50e-9)
    times[2] += 1.0
    claimed = moved(AIRCRAFT[0], AIRCRAFT[1], 5_000, 30)
    assert claim_fits_times(claimed, RECEIVERS, times, AIRCRAFT[2]) is False


def test_with_four_receivers_a_bad_sensor_is_not_excused():
    # Leaving one of four out keeps only three: on LocaRDS that let 5 km moves pass (found 96% -> 83%).
    times = arrival_times(AIRCRAFT, RECEIVERS[:4], noise_s=50e-9)
    times[2] += 1.0
    assert claim_fits_times(AIRCRAFT[:2], RECEIVERS[:4], times, AIRCRAFT[2]) is False


def test_whole_second_timestamp_error_is_repaired():
    # Real case: LocaRDS sensors 10 and 134, 49 single messages exactly whole seconds off.
    times = arrival_times(AIRCRAFT, RECEIVERS[:4], noise_s=50e-9)
    bad = list(times)
    bad[2] += 1.0
    repaired = repair_whole_seconds(AIRCRAFT[:2], RECEIVERS[:4], bad, AIRCRAFT[2])
    assert claim_fits_times(AIRCRAFT[:2], RECEIVERS[:4], repaired, AIRCRAFT[2]) is True


def test_repair_does_not_rescue_a_moved_claim():
    times = arrival_times(AIRCRAFT, RECEIVERS[:4], noise_s=50e-9)
    times[2] += 1.0
    claimed = moved(AIRCRAFT[0], AIRCRAFT[1], 5_000, 30)
    repaired = repair_whole_seconds(claimed, RECEIVERS[:4], times, AIRCRAFT[2])
    assert claim_fits_times(claimed, RECEIVERS[:4], repaired, AIRCRAFT[2]) is False


def test_fractional_error_is_left_alone():
    times = arrival_times(AIRCRAFT, RECEIVERS[:4], noise_s=50e-9)
    times[2] += 0.43
    assert repair_whole_seconds(AIRCRAFT[:2], RECEIVERS[:4], times, AIRCRAFT[2]) == times


# A message sent 57.25 s into the recording, as LocaRDS times are, instead of at time zero.
SENT_S = 57.25


def test_repair_works_when_the_message_was_not_sent_at_time_zero():
    clean = arrival_times(AIRCRAFT, RECEIVERS[:4], emitted_s=SENT_S)
    bad = list(clean)
    bad[2] += 1.0
    repaired = repair_whole_seconds(AIRCRAFT[:2], RECEIVERS[:4], bad, AIRCRAFT[2])
    assert repaired == pytest.approx(clean, abs=1e-9)


def test_error_just_inside_the_1_ms_tolerance_is_repaired():
    # Receiver 2 is about 3 km farther than the others, so its travel time must be taken off
    # before comparing; adding it instead would push 0.99 ms past the tolerance.
    clean = arrival_times(AIRCRAFT, RECEIVERS[:4], emitted_s=SENT_S)
    bad = list(clean)
    bad[2] += 1.00099
    repaired = repair_whole_seconds(AIRCRAFT[:2], RECEIVERS[:4], bad, AIRCRAFT[2])
    assert repaired[2] == pytest.approx(clean[2] + 0.00099, abs=1e-9)


def test_error_just_past_the_1_ms_tolerance_is_left_alone():
    clean = arrival_times(AIRCRAFT, RECEIVERS[:4], emitted_s=SENT_S)
    bad = list(clean)
    bad[2] += 1.00101
    assert repair_whole_seconds(AIRCRAFT[:2], RECEIVERS[:4], bad, AIRCRAFT[2]) == bad


def test_whole_seconds_plus_a_fraction_is_left_alone():
    clean = arrival_times(AIRCRAFT, RECEIVERS[:4], emitted_s=SENT_S)
    bad = list(clean)
    bad[2] += 1.43
    assert repair_whole_seconds(AIRCRAFT[:2], RECEIVERS[:4], bad, AIRCRAFT[2]) == bad


def test_three_receivers_are_enough_for_a_verdict():
    times = arrival_times(AIRCRAFT, RECEIVERS[:3], noise_s=50e-9, emitted_s=SENT_S)
    claimed = moved(AIRCRAFT[0], AIRCRAFT[1], 5_000, 30)
    assert claim_fits_times(AIRCRAFT[:2], RECEIVERS[:3], times, AIRCRAFT[2]) is True
    assert claim_fits_times(claimed, RECEIVERS[:3], times, AIRCRAFT[2]) is False
