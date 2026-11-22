import numpy as np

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
