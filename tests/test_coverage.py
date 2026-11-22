import pytest

from surveillance_lab.coverage import radio_horizon_km, redundancy_by_band, serial_list


def test_serials_read_from_a_list_or_its_text_form():
    assert serial_list([5, -7]) == [5, -7]
    assert serial_list("[5, -7]") == [5, -7]
    assert serial_list("[5 -7]") == [5, -7]
    assert serial_list(None) == []
    assert serial_list(float("nan")) == []


def test_radio_horizon_receiver_10_m_aircraft_10_km():
    assert radio_horizon_km(10, 10_000) == pytest.approx(4.12 * (10**0.5 + 100), rel=1e-6)


def test_redundancy_counts_share_of_reports_per_altitude_band():
    reports = [(500, 1), (600, 2), (700, 4), (800, 5), (5_200, 0), (5_300, 4)]
    bands = redundancy_by_band(reports, band_m=1_000)
    assert bands[0] == {"band_m": 0, "reports": 4, "heard": 1.0, "two_plus": 0.75, "four_plus": 0.5}
    assert bands[5] == {"band_m": 5_000, "reports": 2, "heard": 0.5, "two_plus": 0.5, "four_plus": 0.5}


def test_reports_without_altitude_are_skipped():
    assert redundancy_by_band([(None, 3), (float("nan"), 2)], band_m=1_000) == {}


def test_missing_altitude_from_a_fresh_download_is_skipped():
    pandas = pytest.importorskip("pandas")
    assert redundancy_by_band([(pandas.NA, 3)], band_m=1_000) == {}
