"""Aggregate raw FIRMS point detections to municipality-month panel.

Reads firms_fires_bolivia.csv (11M rows), spatial-joins to municipios, and
emits the schema spelled out in data_acquisition_addendum_v2.md §1A:
  cod_mun, year, month, season, fire_count_viirs, fire_count_modis,
  total_frp, mean_frp
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, paths

WET_MONTHS = {11, 12, 1, 2, 3, 4}
CHUNK = 1_000_000


def main() -> None:
    p = paths()
    src = abs_path(p["auxiliary"]["firms_csv"])
    out = abs_path(p["firms_v2"]["monthly_csv"])
    out.parent.mkdir(parents=True, exist_ok=True)

    munis = gpd.read_file(abs_path(p["boundaries"]["municipios_gpkg"]),
                          layer="municipios", engine="pyogrio")[["cod_mun", "geometry"]]
    munis = munis.to_crs(4326)
    print(f"[firms-agg] munis: {len(munis)}")
    print(f"[firms-agg] reading {src.name} in {CHUNK:,}-row chunks")

    parts: list[pd.DataFrame] = []
    n_total = 0
    for i, chunk in enumerate(pd.read_csv(
        src,
        chunksize=CHUNK,
        usecols=["latitude", "longitude", "acq_date", "instrument", "frp", "source"],
        dtype={"instrument": "category", "source": "category"},
    )):
        n_total += len(chunk)
        gdf = gpd.GeoDataFrame(
            chunk,
            geometry=gpd.points_from_xy(chunk["longitude"], chunk["latitude"]),
            crs=4326,
        )
        joined = gpd.sjoin(gdf[["acq_date", "instrument", "frp", "geometry"]],
                            munis, how="inner", predicate="within")
        if joined.empty:
            continue
        joined["acq_date"] = pd.to_datetime(joined["acq_date"], errors="coerce")
        joined = joined.dropna(subset=["acq_date"])
        joined["year"] = joined["acq_date"].dt.year.astype("int16")
        joined["month"] = joined["acq_date"].dt.month.astype("int8")
        agg = (
            joined.assign(is_viirs=(joined["instrument"] == "VIIRS").astype("int32"),
                          is_modis=(joined["instrument"] == "MODIS").astype("int32"))
                  .groupby(["cod_mun", "year", "month"], observed=True)
                  .agg(fire_count=("frp", "size"),
                       fire_count_viirs=("is_viirs", "sum"),
                       fire_count_modis=("is_modis", "sum"),
                       total_frp=("frp", "sum"),
                       mean_frp=("frp", "mean"))
                  .reset_index()
        )
        parts.append(agg)
        print(f"[firms-agg]   chunk {i+1}: {len(chunk):,} pts -> {len(joined):,} in-Bolivia -> {len(agg):,} muni-mo", flush=True)

    if not parts:
        print("[firms-agg] no rows — abort")
        return

    panel = (
        pd.concat(parts, ignore_index=True)
        .groupby(["cod_mun", "year", "month"], as_index=False)
        .agg(
            fire_count=("fire_count", "sum"),
            fire_count_viirs=("fire_count_viirs", "sum"),
            fire_count_modis=("fire_count_modis", "sum"),
            total_frp=("total_frp", "sum"),
            mean_frp_weighted=("total_frp", "sum"),  # recompute below
        )
    )
    panel["mean_frp"] = panel["total_frp"] / panel["fire_count"].replace(0, pd.NA)
    panel = panel.drop(columns=["mean_frp_weighted"])
    panel["season"] = panel["month"].apply(lambda m: "wet" if m in WET_MONTHS else "dry")
    panel.to_csv(out, index=False)
    print(f"[firms-agg] read {n_total:,} fire detections")
    print(f"[firms-agg] wrote {out} — {len(panel):,} muni-mo rows")


if __name__ == "__main__":
    main()
