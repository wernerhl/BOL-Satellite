"""Merge all source CSVs into census_cannot_see/municipal_panel.csv.

Skips sources that haven't landed yet — prints which ones are missing.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, paths


def _read(path: Path, label: str) -> pd.DataFrame | None:
    if not path.exists():
        print(f"[panel] MISS {label}: {path}")
        return None
    df = pd.read_csv(path)
    print(f"[panel] OK   {label}: {path.name} — {len(df)} rows, {len(df.columns)} cols")
    return df


def main() -> None:
    p = paths()
    nl = _read(abs_path(p["nightlights"]["panel_csv"]), "viirs")
    no2_m = _read(abs_path(p["no2"]["monthly_csv"]), "no2_monthly")
    no2_s = _read(abs_path(p["no2"]["seasonal_csv"]), "no2_seasonal")
    bld = _read(abs_path(p["buildings"]["panel_csv"]), "buildings")
    s2 = _read(abs_path(p["sentinel2"]["panel_csv"]), "sentinel2")
    coca = _read(abs_path(p["coca"]["panel_csv"]), "coca")
    felcn = _read(abs_path(p["felcn"]["annual_csv"]), "felcn")
    elev = _read(abs_path(p["auxiliary"]["elevation_csv"]), "elevation")
    precip = _read(abs_path(p["auxiliary"]["dir"]) / "municipal_precip_monthly.csv", "precip")
    temp = _read(abs_path(p["auxiliary"]["dir"]) / "municipal_temp_monthly.csv", "temp")
    pop = _read(abs_path(p["auxiliary"]["worldpop_csv"]), "worldpop")
    roads = _read(abs_path(p["auxiliary"]["roads_csv"]), "roads")
    borders = _read(abs_path(p["auxiliary"]["borders_csv"]), "borders")
    # v2 sources
    co = _read(abs_path(p["mining"]["co_monthly_csv"]), "co_monthly")
    no2_dow = _read(abs_path(p["chutos"]["weekly_decomp_csv"]), "no2_weekly_decomp")
    fire_mun = _read(abs_path(p["firms_v2"]["monthly_csv"]), "firms_municipal")
    mining_ndvi = _read(abs_path(p["mining"]["ndvi_corridors_csv"]), "mining_ndvi")

    # Backbone: VIIRS gives muni × year × month. NO2 monthly merges on the same key.
    if nl is None:
        print("[panel] no VIIRS yet — cannot build monthly backbone")
        return

    panel = nl.copy()
    if no2_m is not None:
        panel = panel.merge(
            no2_m[["cod_mun", "year", "month", "mean_no2", "median_no2", "valid_pixel_count"]],
            on=["cod_mun", "year", "month"], how="left",
        )
    if precip is not None:
        panel = panel.merge(
            precip[["cod_mun", "year", "month", "mean_precip_mm"]],
            on=["cod_mun", "year", "month"], how="left",
        )
    if temp is not None:
        panel = panel.merge(
            temp[["cod_mun", "year", "month", "mean_temp_c"]],
            on=["cod_mun", "year", "month"], how="left",
        )

    # Annual joins — broadcast across months in panel
    if s2 is not None:
        s2 = s2.rename(columns={
            "ndvi": "mean_ndvi",
            "ndbi": "mean_ndbi",
            "swir_ratio": "swir_zinc_index",
            "builtup": "builtup_fraction",
        })
        s2_keep = ["cod_mun", "year", "mean_ndvi", "mean_ndbi", "swir_zinc_index", "builtup_fraction"]
        s2_keep = [c for c in s2_keep if c in s2.columns]
        panel = panel.merge(s2[s2_keep], on=["cod_mun", "year"], how="left")
    if coca is not None:
        # coca panel is region-level; leave as a separate sidecar
        pass
    if pop is not None:
        panel = panel.merge(pop[["cod_mun", "year", "population_total"]],
                             on=["cod_mun", "year"], how="left")

    # Time-invariant joins
    if bld is not None:
        panel = panel.merge(
            bld[["cod_mun", "building_count", "total_footprint_m2", "mean_building_area_m2"]],
            on="cod_mun", how="left",
        )
    if elev is not None:
        panel = panel.merge(
            elev[["cod_mun", "mean_elevation_m", "mean_slope_deg"]],
            on="cod_mun", how="left",
        )
    if roads is not None:
        panel = panel.merge(
            roads[["cod_mun", "road_length_km", "road_density_km_per_km2", "area_km2"]],
            on="cod_mun", how="left",
        )
    if borders is not None:
        bcols = [c for c in borders.columns if c.startswith("dist_")]
        panel = panel.merge(borders[["cod_mun"] + bcols], on="cod_mun", how="left")

    # ---------- v2 addendum joins ----------
    if co is not None:
        co_keep = co[["cod_mun", "year", "month", "co", "n_pixels"]].rename(
            columns={"co": "mean_co", "n_pixels": "co_n_pixels"}
        )
        panel = panel.merge(co_keep, on=["cod_mun", "year", "month"], how="left")
        # NO₂/CO ratio — high → diesel/labs, low → biomass or mercury (per addendum)
        if "mean_no2" in panel.columns:
            panel["no2_co_ratio"] = panel["mean_no2"] / panel["mean_co"]

    if fire_mun is not None:
        fire_keep = fire_mun[[
            "cod_mun", "year", "month", "fire_count", "fire_count_viirs",
            "fire_count_modis", "total_frp", "mean_frp", "season",
        ]]
        panel = panel.merge(fire_keep, on=["cod_mun", "year", "month"], how="left")
        # No-fire-month rows: fill counts with 0; FRP stays NaN.
        for c in ["fire_count", "fire_count_viirs", "fire_count_modis", "total_frp"]:
            if c in panel.columns:
                panel[c] = panel[c].fillna(0)

    if no2_dow is not None:
        dow_keep = no2_dow[["cod_mun", "year", "weekday_no2", "weekend_no2", "weekly_excess"]]
        panel = panel.merge(dow_keep, on=["cod_mun", "year"], how="left")

    if mining_ndvi is not None:
        # 8 munis × ~10 yr × 4 rivers — collapse over rivers per muni-year.
        m = (
            mining_ndvi.groupby(["cod_mun", "year"], as_index=False)
            .agg(
                mining_disturbed_ha=("disturbed_ha_sum", "sum"),
                mining_ndvi_change=("ndvi_change_sum", "sum"),
                mining_ndvi_sum=("ndvi_sum", "sum"),
            )
        )
        panel = panel.merge(m, on=["cod_mun", "year"], how="left")

    out = abs_path(p["panel"]["out_csv"])
    out.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out, index=False)
    print(f"[panel] wrote {out} — {len(panel)} rows, {len(panel.columns)} cols")


if __name__ == "__main__":
    main()
