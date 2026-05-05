"""§9a — SRTM 30m elevation + slope zonal stats per municipality."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc


def main() -> None:
    init_ee()
    import ee
    p = paths()["auxiliary"]
    fc = municipios_fc()

    dem = ee.Image(p["dem_collection"])
    slope = ee.Terrain.slope(dem).rename("slope")
    img = ee.Image.cat([dem.rename("elevation"), slope])

    reducer = ee.Reducer.mean() \
        .combine(ee.Reducer.minMax(), sharedInputs=True)

    feats = img.reduceRegions(collection=fc, reducer=reducer, scale=30, tileScale=4) \
        .select(
            ["cod_mun", "mun_name", "department",
             "elevation_mean", "elevation_min", "elevation_max",
             "slope_mean", "slope_min", "slope_max"],
            ["cod_mun", "mun_name", "department",
             "mean_elevation_m", "min_elevation_m", "max_elevation_m",
             "mean_slope_deg", "min_slope_deg", "max_slope_deg"],
            retainGeometry=False,
        )

    export_table_to_gcs(feats, "coca_srtm_dem", "09_auxiliary/municipal_elevation")


if __name__ == "__main__":
    main()
