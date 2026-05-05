"""§2A — TROPOMI tropospheric NO₂ at daily resolution with day-of-week tagging.

For each (municipality × year × day-of-week) computes mean NO₂. Used for the
chutos identification: weekday excess (Mon–Fri) vs weekend (Sat–Sun) reveals
the unmeasured vehicle fleet.

Heavy: ~2,500 daily images × 344 munis. EE batch export, several hours.
"""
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
    p = paths()["chutos"]
    fc = municipios_fc()

    ic = (
        ee.ImageCollection(p["collection"])
        .filterDate(p["start"], p["end"])
        .select(p["band"])
    )

    # Day of week: 0=Sun ... 6=Sat. Weekday=1..5, weekend in {0,6}.
    def _tag(img):
        d = ee.Date(img.get("system:time_start"))
        return img.set({
            "year": d.get("year"),
            "dow": d.getRelative("day", "week"),
            "is_weekday": d.getRelative("day", "week").gte(1).And(d.getRelative("day", "week").lte(5)),
        })
    ic = ic.map(_tag)

    # Build (year × dow) composites: 8 yr × 7 dow = 56 images, then reduceRegions.
    years = list(range(int(p["start"][:4]), int(p["end"][:4]) + 1))
    dows = list(range(7))

    def _comp(y, d):
        sub = ic.filter(ee.Filter.eq("year", y)).filter(ee.Filter.eq("dow", d))
        return sub.mean().rename("no2").set({"year": y, "dow": d, "n_obs": sub.size()})

    imgs = []
    for y in years:
        for d in dows:
            imgs.append(_comp(y, d))
    comps = ee.ImageCollection.fromImages(imgs)

    def _rr(img):
        feats = img.reduceRegions(
            collection=fc,
            reducer=ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True),
            scale=1113,
            tileScale=4,
        )
        return feats.map(lambda f: f.set({"year": img.get("year"), "dow": img.get("dow"), "n_obs": img.get("n_obs")}))

    feats = comps.map(_rr).flatten()
    export_table_to_gcs(feats, "coca_no2_daily_dow", "13_chutos/daily_no2/no2_daily_dow")


if __name__ == "__main__":
    main()
