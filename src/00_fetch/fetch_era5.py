"""§9c — ERA5-Land monthly aggregates: 2-m air temperature per municipality."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc

START = "2014-01-01"
END = "2025-12-31"


def main() -> None:
    init_ee()
    import ee
    p = paths()["auxiliary"]
    fc = municipios_fc()

    ic = (
        ee.ImageCollection(p["era5_collection"])
        .filterDate(START, END)
        .select("temperature_2m")
        .map(lambda img: img.subtract(273.15).rename("temp_c").copyProperties(img, ["system:time_start"]))
    )

    def _rr(img):
        d = ee.Date(img.get("system:time_start"))
        return img.reduceRegions(
            collection=fc, reducer=ee.Reducer.mean(), scale=11132, tileScale=4
        ).map(lambda f: f.set({"year": d.get("year"), "month": d.get("month")}))

    feats = ic.map(_rr).flatten().select(
        ["cod_mun", "mun_name", "department", "year", "month", "mean"],
        ["cod_mun", "mun_name", "department", "year", "month", "mean_temp_c"],
        retainGeometry=False,
    )
    export_table_to_gcs(feats, "coca_era5_monthly", "09_auxiliary/municipal_temp_monthly")


if __name__ == "__main__":
    main()
