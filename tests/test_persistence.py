from surveillance_lab.integrity.persistence import first_alarm


def test_alarm_comes_on_the_report_that_completes_the_run():
    times = [0, 1, 2, 3, 4, 5]
    misfits = [False, True, True, True, False, False]
    assert first_alarm(times, misfits, needed=3) == 3
    assert first_alarm(times, misfits, needed=1) == 1


def test_a_report_that_fits_starts_the_count_again():
    times = [0, 1, 2, 3, 4]
    misfits = [True, True, False, True, True]
    assert first_alarm(times, misfits, needed=3) is None


def test_reports_without_a_verdict_neither_count_nor_break_the_run():
    # Too few receivers says nothing about the claim, so it must not reset a run of misfits.
    times = [0, 1, 2, 3, 4]
    misfits = [True, None, True, None, True]
    assert first_alarm(times, misfits, needed=3) == 4


def test_no_misfits_no_alarm():
    assert first_alarm([0, 1, 2], [False, False, None], needed=1) is None
