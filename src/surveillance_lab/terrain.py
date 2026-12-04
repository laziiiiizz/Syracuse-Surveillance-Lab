"""Terrain line of sight from a USGS 3DEP 1 arc-second DEM (public domain, docs/REFERENCES.md).

Heights of sensors and targets are given above ground; the DEM adds the ground. The path is
sampled every STEP_M metres and lifted by the earth bulge for a 4/3 effective earth radius, the
same radio model as coverage.radio_horizon_km.
"""

from dataclasses import dataclass

import numpy as np

from surveillance_lab.integrity.kinematics import EARTH_RADIUS_M, distance_m

EFFECTIVE_EARTH_FACTOR = 4 / 3
STEP_M = 30.0


@dataclass
class Dem:
    grid: np.ndarray
    lat_top: float
    lon_left: float
    step_deg: float

    def elevation(self, lat: float, lon: float) -> float:
        """Ground height in metres of the grid cell that holds (lat, lon)."""
        row = int((self.lat_top - lat) / self.step_deg)
        col = int((lon - self.lon_left) / self.step_deg)
        if not (0 <= row < self.grid.shape[0] and 0 <= col < self.grid.shape[1]):
            raise ValueError(f"({lat:.4f}, {lon:.4f}) is outside the DEM")
        return float(self.grid[row, col])


def load_dem(path) -> Dem:
    """A 3DEP GeoTIFF tile; the corner and pixel size come from its GeoTIFF tags."""
    import tifffile

    with tifffile.TiffFile(path) as tiff:
        page = tiff.pages[0]
        scale = page.tags["ModelPixelScaleTag"].value
        tiepoint = page.tags["ModelTiepointTag"].value
        grid = page.asarray()
    return Dem(grid, lat_top=tiepoint[4], lon_left=tiepoint[3], step_deg=scale[0])


def line_of_sight(dem: Dem, sensor: tuple[float, float, float], target: tuple[float, float, float]) -> bool:
    """True if no terrain rises above the straight radio path from sensor to target."""
    (lat1, lon1, above1), (lat2, lon2, above2) = sensor, target
    start = dem.elevation(lat1, lon1) + above1
    end = dem.elevation(lat2, lon2) + above2
    length = distance_m(lat1, lon1, lat2, lon2)
    steps = max(2, int(length / STEP_M))
    radius = EFFECTIVE_EARTH_FACTOR * EARTH_RADIUS_M
    for i in range(1, steps):
        f = i / steps
        ray = start + f * (end - start)
        bulge = (f * length) * ((1 - f) * length) / (2 * radius)
        ground = dem.elevation(lat1 + f * (lat2 - lat1), lon1 + f * (lon2 - lon1))
        if ground + bulge > ray:
            return False
    return True
