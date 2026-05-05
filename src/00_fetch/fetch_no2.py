"""§3 — TROPOMI tropospheric NO₂ monthly + seasonal zonal stats.

Two exports:
  1. coca/03_no2/municipal_no2_monthly.csv   — one row per muni × year × month
  2. coca/03_no2/municipal_no2_seasonal.csv  — one row per muni × year × season
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc

WET_MONTHS = [11, 12, 1, 2, 3, 4]
DRY_MONTHS = [5, 6, 7, 8, 9, 10]


def _monthly_composites(p):
    import ee
    ic = (
        ee.ImageCollection(p["collection"])
        .filterDate(p["start"], p["end"])
        .select(p["band"])
    )
    start = ee.Date(p["start"])
    n = ee.Date(p["end"]).difference(start, "month").toInt()
    months = ee.List.sequence(0, n.subtract(1))

    def _comp(m):
        d0 = start.advance(m, "month")
        d1 = d0.advance(1, "month")
        sub = ic.filterDate(d0, d1)
        img = sub.mean().rename("no2")
        return img.set({
            "year": d0.get("year"),
            "month": d0.get("month"),
            "system:time_start": d0.millis(),
            "n_obs": sub.size(),
        })

    return ee.ImageCollection.fromImages(months.map(_comp))


def _seasonal_composites(p):
    import ee
    ic = (
        ee.ImageCollection(p["collection"])
        .filterDate(p["start"], p["end"])
        .select(p["band"])
    )
    start_year = int(p["start"][:4])
    end_year = int(p["end"][:4])
    years = ee.List.sequence(start_year, end_year)

    def _season(y, months, label):
        return ee.Image.constant(0).where(
            True,
            ic.filter(ee.Filter.calendarRange(y, y, "year"))
              .filter(ee.Filter.calendarRange(months[0], months[-1], "month"))
              .mean()
              .rename("no2"),
        ).set({"year": y, "season": label, "system:time_start": ee.Date.fromYMD(y, months[0], 1).millis()})

    def _wet(y):
        # Wet season Nov–Apr spans calendar years; use Nov(y) – Apr(y+1).
        wet_y = ic.filter(
            ee.Filter.Or(
                ee.Filter.And(ee.Filter.calendarRange(y, y, "year"),
                              ee.Filter.calendarRange(11, 12, "month")),
                ee.Filter.And(ee.Filter.calendarRange(ee.Number(y).add(1), ee.Number(y).add(1), "year"),
                              ee.Filter.calendarRange(1, 4, "month")),
            )
        ).mean().rename("no2")
        return wet_y.set({"year": y, "season": "wet", "system:time_start": ee.Date.fromYMD(y, 11, 1).millis()})

    def _dry(y):
        dry_y = ic.filter(ee.Filter.calendarRange(y, y, "year")) \
                  .filter(ee.Filter.calendarRange(5, 10, "month")) \
                  .mean().rename("no2")
        return dry_y.set({"year": y, "season": "dry", "system:time_start": ee.Date.fromYMD(y, 5, 1).millis()})

    wet_imgs = years.map(_wet)
    dry_imgs = years.map(_dry)
    return ee.ImageCollection.fromImages(wet_imgs.cat(dry_imgs))


def _reduce(ic, fc, scale=1113, tag="monthly"):
    import ee
    reducer = ee.Reducer.mean().combine(ee.Reducer.median(), sharedInputs=True) \
                              .combine(ee.Reducer.count(), sharedInputs=True)

    def _rr(img):
        feats = img.reduceRegions(collection=fc, reducer=reducer, scale=scale, tileScale=4)
        if tag == "monthly":
            feats = feats.map(lambda f: f.set({"year": img.get("year"), "month": img.get("month")}))
        else:
            feats = feats.map(lambda f: f.set({"year": img.get("year"), "season": img.get("season")}))
        return feats

    return ic.map(_rr).flatten()


def main() -> None:
    init_ee()
    p = paths()["no2"]
    fc = municipios_fc()

    ic_m = _monthly_composites(p)
    feats_m = _reduce(ic_m, fc, scale=1113, tag="monthly").select(
        ["cod_mun", "mun_name", "department", "year", "month", "mean", "median", "count"],
        ["cod_mun", "mun_name", "department", "year", "month", "mean_no2", "median_no2", "valid_pixel_count"],
        retainGeometry=False,
    )
    export_table_to_gcs(feats_m, "coca_no2_monthly", "03_no2/municipal_no2_monthly")

    ic_s = _seasonal_composites(p)
    feats_s = _reduce(ic_s, fc, scale=1113, tag="seasonal").select(
        ["cod_mun", "mun_name", "department", "year", "season", "mean", "median", "count"],
        ["cod_mun", "mun_name", "department", "year", "season", "mean_no2", "median_no2", "valid_pixel_count"],
        retainGeometry=False,
    )
    export_table_to_gcs(feats_s, "coca_no2_seasonal", "03_no2/municipal_no2_seasonal")


if __name__ == "__main__":
    main()
