"""§2 — VIIRS DNB monthly avg_rad zonal stats per municipality.

Submits one Export.table.toCloudStorage task that emits
  cod_mun, mun_name, department, year, month, mean_radiance, median_radiance,
  sum_radiance, pixel_count
for every (municipality × month) from 2014-01 to today.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc, reduce_image_collection_monthly


def main() -> None:
    init_ee()
    import ee

    p = paths()["nightlights"]
    fc = municipios_fc()

    ic = (
        ee.ImageCollection(p["collection"])
        .filterDate(p["start"], p["end"])
        .select(p["band"])
    )

    reducer = (
        ee.Reducer.mean()
        .combine(ee.Reducer.median(), sharedInputs=True)
        .combine(ee.Reducer.sum(), sharedInputs=True)
        .combine(ee.Reducer.count(), sharedInputs=True)
    )
    flat = reduce_image_collection_monthly(ic, fc, reducer, scale=500, band_alias="avg_rad")

    flat = flat.select(
        ["cod_mun", "mun_name", "department", "year", "month", "mean", "median", "sum", "count"],
        ["cod_mun", "mun_name", "department", "year", "month",
         "mean_radiance", "median_radiance", "sum_radiance", "pixel_count"],
        retainGeometry=False,
    )

    export_table_to_gcs(
        flat,
        description="coca_viirs_monthly",
        file_prefix="02_nightlights/municipal_nightlights",
    )


if __name__ == "__main__":
    main()
