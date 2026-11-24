import numpy as np
import pytest

from surveillance_lab.terrain import Dem, line_of_sight

STEP = 1 / 3600


def flat_dem(height=100.0, ridge_col=None, ridge_height=0.0):
    grid = np.full((400, 400), height, dtype=np.float32)
    if ridge_col is not None:
        grid[:, ridge_col] = ridge_height
    return Dem(grid, lat_top=43.2, lon_left=-76.2, step_deg=STEP)


def test_elevation_is_read_at_the_right_cell():
    dem = flat_dem()
    dem.grid[100, 50] = 250.0
    lat, lon = 43.2 - 100.5 * STEP, -76.2 + 50.5 * STEP
    assert dem.elevation(lat, lon) == 250.0


def test_flat_ground_does_not_block_a_short_path():
    dem = flat_dem()
    sensor = (43.15, -76.15, 10.0)
    target = (43.15, -76.12, 3.0)
    assert line_of_sight(dem, sensor, target) is True


def test_a_ridge_between_sensor_and_target_blocks_the_path():
    lon_ridge = -76.135
    col = round((lon_ridge + 76.2) / STEP)
    dem = flat_dem(ridge_col=col, ridge_height=160.0)
    sensor = (43.15, -76.15, 10.0)
    target = (43.15, -76.12, 3.0)
    assert line_of_sight(dem, sensor, target) is False


def test_a_tall_mast_sees_over_the_same_ridge():
    lon_ridge = -76.135
    col = round((lon_ridge + 76.2) / STEP)
    dem = flat_dem(ridge_col=col, ridge_height=160.0)
    sensor = (43.15, -76.15, 150.0)
    target = (43.15, -76.12, 3.0)
    assert line_of_sight(dem, sensor, target) is True


def wide_flat_dem(height=100.0):
    """Flat ground about 11 km north-south and 15 km east-west."""
    return Dem(np.full((360, 660), height, dtype=np.float32), lat_top=43.2, lon_left=-76.2, step_deg=STEP)


def test_earth_bulge_hides_low_antennas_10_km_apart():
    # With a 4/3 earth the ground at the middle of a 10 km path rises 5000^2 / (2 * 4/3 * 6,371 km)
    # = 1.47 m above the straight line between the two ends.
    dem = wide_flat_dem()
    west, east = (43.15, -76.18, 1.0), (43.15, -76.18 + 10_000 / 81_324, 1.0)
    assert line_of_sight(dem, west, east) is False
    assert line_of_sight(dem, (*west[:2], 2.0), (*east[:2], 2.0)) is True


def test_line_of_sight_is_the_same_in_both_directions():
    lon_ridge = -76.135
    col = round((lon_ridge + 76.2) / STEP)
    dem = flat_dem(ridge_col=col, ridge_height=160.0)
    mast = (43.15, -76.15, 150.0)
    low = (43.15, -76.12, 3.0)
    assert line_of_sight(dem, mast, low) is True
    assert line_of_sight(dem, low, mast) is True


def test_east_west_ridge_blocks_a_diagonal_path():
    dem = flat_dem()
    row = round((43.2 - 43.15) / STEP)
    dem.grid[row, :] = 300.0
    north = (43.17, -76.15, 10.0)
    south = (43.13, -76.12, 10.0)
    assert line_of_sight(dem, north, south) is False
    assert line_of_sight(dem, south, north) is False


def test_point_outside_the_dem_on_one_axis_is_an_error():
    dem = flat_dem()
    with pytest.raises(ValueError):
        dem.elevation(43.15, -76.3)
    with pytest.raises(ValueError):
        dem.elevation(43.3, -76.15)
