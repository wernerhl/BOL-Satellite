"""§9b — OSM Bolivia road network → municipal road density.

Reads the lines layer of bolivia-latest.osm.pbf via GDAL's OSM driver
(included in geopandas/pyogrio). Filters to drivable highways only,
intersects with municipios, computes total length and density per muni.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, ensure_dir, paths

OSM_URL = "https://download.geofabrik.de/south-america/bolivia-latest.osm.pbf"
DRIVABLE = {
    "motorway", "motorway_link", "trunk", "trunk_link",
    "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "unclassified", "residential",
    "service", "track", "living_street",
}


def main() -> None:
    p = paths()
    pbf_path = abs_path(p["auxiliary"]["osm_pbf"])
    out_csv = abs_path(p["auxiliary"]["roads_csv"])
    ensure_dir(pbf_path.parent)

    if not pbf_path.exists():
        print(f"[osm] downloading {OSM_URL}")
        with requests.get(OSM_URL, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(pbf_path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        print(f"[osm] wrote {pbf_path} ({pbf_path.stat().st_size/1e6:.1f} MB)")

    # GDAL's OSM driver: layer 'lines' contains highways. We need the
    # 'highway' tag, exposed via OSM_USE_CUSTOM_INDEXING + other_tags string.
    print("[osm] reading 'lines' layer via pyogrio...")
    os.environ.setdefault("OSM_USE_CUSTOM_INDEXING", "NO")
    roads = gpd.read_file(pbf_path, layer="lines", engine="pyogrio")
    print(f"[osm] {len(roads)} line features")

    # GDAL OSM driver returns 'highway' as a column for known tags + 'other_tags' string.
    if "highway" not in roads.columns:
        raise RuntimeError(f"unexpected columns: {roads.columns.tolist()}")
    roads = roads[roads["highway"].isin(DRIVABLE)].copy()
    print(f"[osm] {len(roads)} drivable segments after highway filter")

    munis = gpd.read_file(abs_path(p["boundaries"]["municipios_gpkg"]), layer="municipios", engine="pyogrio")
    munis = munis.to_crs(p["crs"]["area"])
    roads = roads.set_crs(4326, allow_override=True).to_crs(p["crs"]["area"])

    print("[osm] overlaying with municipios...")
    inter = gpd.overlay(
        roads[["highway", "geometry"]],
        munis[["cod_mun", "mun_name", "department", "area_km2", "geometry"]],
        how="intersection",
        keep_geom_type=False,
    )
    inter["length_m"] = inter.geometry.length
    grouped = (
        inter.groupby(["cod_mun", "mun_name", "department"], dropna=False)
        .agg(road_length_km=("length_m", lambda s: s.sum() / 1000.0))
        .reset_index()
    )
    grouped = grouped.merge(munis[["cod_mun", "area_km2"]].drop_duplicates("cod_mun"), on="cod_mun", how="left")
    grouped["road_density_km_per_km2"] = grouped["road_length_km"] / grouped["area_km2"]

    grouped.to_csv(out_csv, index=False)
    print(f"[osm] wrote {out_csv} — {len(grouped)} rows")


if __name__ == "__main__":
    main()
