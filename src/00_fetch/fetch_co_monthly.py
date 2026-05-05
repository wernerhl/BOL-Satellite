"""§3B — TROPOMI tropospheric CO monthly municipal means.

Mirror of fetch_no2.py (monthly composite) for the CO product. Joined with
NO₂ as the NO₂/CO ratio: high NO₂/low CO = diesel (labs); low NO₂/high CO
= mercury amalgamation or low-temp biomass.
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
    p = paths()
    cfg = p["mining"]
    no2_cfg = p["no2"]  # reuse start/end from NO₂

    ic = (
        ee.ImageCollection(cfg["co_collection"])
        .filterDate(no2_cfg["start"], no2_cfg["end"])
        .select(cfg["co_band"])
    )

    start = ee.Date(no2_cfg["start"])
    n = ee.Date(no2_cfg["end"]).difference(start, "month").toInt()
    months = ee.List.sequence(0, n.subtract(1))

    # Pre-build the masked stub for empty months. Two explicit bands so the
    # output schema is identical for empty and non-empty months — EE drops a
    # property if its first encounter is null and the type can't be inferred.
    empty_co = ee.Image.constant(0).rename("co").toFloat().updateMask(ee.Image.constant(0))
    empty_n = ee.Image.constant(0).rename("n_pixels").toFloat()
    empty_img = ee.Image.cat([empty_co, empty_n])

    def _comp(m):
        d0 = start.advance(m, "month")
        d1 = d0.advance(1, "month")
        sub = ic.filterDate(d0, d1)
        n = sub.size()
        full = ee.Image.cat([
            sub.mean().rename("co").toFloat(),
            sub.count().rename("n_pixels").toFloat(),
        ])
        img = ee.Image(ee.Algorithms.If(n.gt(0), full, empty_img))
        return img.set({
            "year": d0.get("year"),
            "month": d0.get("month"),
            "system:time_start": d0.millis(),
            "n_obs": n,
        })

    comps = ee.ImageCollection.fromImages(months.map(_comp))
    fc = municipios_fc()

    def _rr(img):
        # Spatial mean over each muni: 'co' → mean CO column density,
        # 'n_pixels' → mean per-pixel count (≈ source-image count for that month).
        feats = img.reduceRegions(
            collection=fc,
            reducer=ee.Reducer.mean(),
            scale=7000,  # CO native ~7 km
            tileScale=4,
        )
        return feats.map(lambda f: f.set({"year": img.get("year"), "month": img.get("month"), "n_obs": img.get("n_obs")}))

    feats = comps.map(_rr).flatten()
    # Force schema — without explicit selectors, EE drops `co` when the first
    # feature batch it processes happens to have all-null means.
    export_table_to_gcs(
        feats,
        "coca_co_monthly",
        "14_mining/co_product/co_monthly_municipal",
        selectors=["cod_mun", "mun_name", "department", "year", "month", "co", "n_pixels", "n_obs"],
    )


if __name__ == "__main__":
    main()
