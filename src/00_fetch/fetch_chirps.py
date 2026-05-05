"""§9c — CHIRPS daily precipitation aggregated to monthly municipal means."""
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

    daily = ee.ImageCollection(p["chirps_collection"]).filterDate(START, END).select("precipitation")

    start = ee.Date(START)
    n_months = ee.Date(END).difference(start, "month").toInt()
    months = ee.List.sequence(0, n_months.subtract(1))

    def _comp(m):
        d0 = start.advance(m, "month")
        d1 = d0.advance(1, "month")
        img = daily.filterDate(d0, d1).sum().rename("precip_mm")
        return img.set({
            "year": d0.get("year"),
            "month": d0.get("month"),
            "system:time_start": d0.millis(),
        })

    ic = ee.ImageCollection.fromImages(months.map(_comp))

    def _rr(img):
        return img.reduceRegions(
            collection=fc, reducer=ee.Reducer.mean(), scale=5566, tileScale=4
        ).map(lambda f: f.set({"year": img.get("year"), "month": img.get("month")}))

    feats = ic.map(_rr).flatten().select(
        ["cod_mun", "mun_name", "department", "year", "month", "mean"],
        ["cod_mun", "mun_name", "department", "year", "month", "mean_precip_mm"],
        retainGeometry=False,
    )
    export_table_to_gcs(feats, "coca_chirps_monthly", "09_auxiliary/municipal_precip_monthly")


if __name__ == "__main__":
    main()
