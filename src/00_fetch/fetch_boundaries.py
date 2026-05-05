"""§1 — Bolivia municipality boundaries (GADM level 3, 339 municipios).

Pulls gadm41_BOL.gpkg.zip directly, extracts ADM_3 layer, normalizes the
schema (`cod_mun`, `mun_name`, `province`, `department`), reprojects to
EPSG:4326 if needed, computes area in EPSG:32720, and writes
census_cannot_see/01_boundaries/bolivia_municipios.gpkg.
"""
from __future__ import annotations

import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, ensure_dir, paths

GADM_URL = "https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_BOL.gpkg"


def main() -> None:
    p = paths()
    raw_dir = ensure_dir(Path(p["boundaries"]["dir"]) / "raw")
    gpkg_path = abs_path(p["boundaries"]["gadm_gpkg"])
    out_path = abs_path(p["boundaries"]["municipios_gpkg"])

    if not gpkg_path.exists():
        print(f"[boundaries] downloading {GADM_URL}")
        with requests.get(GADM_URL, stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(gpkg_path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        print(f"[boundaries] wrote {gpkg_path} ({gpkg_path.stat().st_size/1e6:.1f} MB)")

    import geopandas as gpd
    import pyogrio

    layers = [str(row[0]) for row in pyogrio.list_layers(str(gpkg_path))]
    print(f"[boundaries] layers: {layers}")
    adm3 = next(l for l in layers if l.lower().endswith("adm_3") or l.lower().endswith("adm3"))
    gdf = gpd.read_file(gpkg_path, layer=adm3, engine="pyogrio")
    print(f"[boundaries] {adm3}: {len(gdf)} rows, crs={gdf.crs}")

    if gdf.crs is None or gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(4326)

    rename = {}
    for src, dst in [
        ("GID_3", "gid_3"),
        ("GID_2", "gid_2"),
        ("GID_1", "gid_1"),
        ("NAME_3", "mun_name"),
        ("NAME_2", "province"),
        ("NAME_1", "department"),
        ("HASC_3", "hasc_3"),
    ]:
        if src in gdf.columns:
            rename[src] = dst
    gdf = gdf.rename(columns=rename)
    gdf["cod_mun"] = gdf["gid_3"]

    area_m2 = gdf.to_crs(p["crs"]["area"]).geometry.area
    gdf["area_km2"] = area_m2 / 1e6

    keep = ["cod_mun", "mun_name", "province", "department", "gid_3", "gid_2", "gid_1", "area_km2", "geometry"]
    keep = [c for c in keep if c in gdf.columns]
    gdf = gdf[keep]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()
    gdf.to_file(out_path, driver="GPKG", layer="municipios")
    print(f"[boundaries] wrote {out_path} — {len(gdf)} municipios")
    print(f"[boundaries] departments: {sorted(gdf['department'].unique())}")


if __name__ == "__main__":
    main()
