"""One-time: upload bolivia_municipios.gpkg as an Earth Engine table asset.

Path:
  1. Read 01_boundaries/bolivia_municipios.gpkg
  2. Export as zipped Shapefile (Shapefile required for ingestion)
  3. Upload to gs://$GCS_BUCKET/$GCS_PREFIX/assets/bolivia_municipios.zip
  4. Trigger ee.data.startTableIngestion → projects/<project>/assets/coca_bolivia_municipios
  5. Poll until COMPLETED.

Run once. Subsequent fetch scripts read the asset via _ee_helpers.municipios_fc().
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, init_ee, paths, require_env

ASSET_NAME = "coca_bolivia_municipios"


def _shapefile_zip(gpkg: Path, out_zip: Path) -> None:
    import geopandas as gpd
    gdf = gpd.read_file(gpkg, layer="municipios", engine="pyogrio").to_crs(4326)
    # Truncate field names to ESRI 10-char limit and shrink types.
    gdf = gdf[["cod_mun", "mun_name", "department", "area_km2", "geometry"]]
    gdf = gdf.rename(columns={"department": "dept"})
    with tempfile.TemporaryDirectory() as td:
        shp = Path(td) / "bolivia_municipios.shp"
        gdf.to_file(shp, driver="ESRI Shapefile", engine="pyogrio")
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for p in Path(td).iterdir():
                z.write(p, arcname=p.name)
    print(f"[upload] wrote {out_zip} ({out_zip.stat().st_size/1e6:.2f} MB)")


def _upload_gcs(local: Path, bucket: str, blob_name: str) -> str:
    from google.cloud import storage
    client = storage.Client(project=os.environ["GCP_PROJECT_ID"])
    bkt = client.bucket(bucket)
    blob = bkt.blob(blob_name)
    blob.upload_from_filename(str(local))
    uri = f"gs://{bucket}/{blob_name}"
    print(f"[upload] gcs -> {uri}")
    return uri


def _ingest_table(asset_id: str, gcs_uri: str) -> str:
    import ee
    request_id = ee.data.newTaskId()[0]
    params = {
        "name": asset_id,
        "sources": [{"uris": [gcs_uri]}],
    }
    op = ee.data.startTableIngestion(request_id, params, allow_overwrite=True)
    task_id = op.get("id") if isinstance(op, dict) else op
    print(f"[upload] ingestion task: {task_id}")
    return task_id


def _wait(task_id: str, timeout_s: int = 600) -> dict:
    import ee
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for t in ee.batch.Task.list():
            s = t.status()
            if s.get("id") == task_id or s.get("name", "").endswith(task_id):
                if s["state"] in ("COMPLETED", "FAILED", "CANCELLED"):
                    return s
                print(f"[upload] state={s['state']}")
                break
        time.sleep(5)
    return {"state": "TIMEOUT"}


def main() -> None:
    init_ee()
    project = require_env("GCP_PROJECT_ID")
    bucket = require_env("GCS_BUCKET")
    prefix = os.environ.get("GCS_PREFIX", "coca")

    p = paths()
    gpkg = abs_path(p["boundaries"]["municipios_gpkg"])
    if not gpkg.exists():
        sys.exit(f"missing {gpkg} — run `make boundaries` first")

    work = abs_path(Path(p["boundaries"]["dir"]) / "raw")
    work.mkdir(parents=True, exist_ok=True)
    zip_path = work / "bolivia_municipios.zip"
    _shapefile_zip(gpkg, zip_path)

    blob = f"{prefix}/assets/bolivia_municipios.zip"
    gcs_uri = _upload_gcs(zip_path, bucket, blob)

    asset_id = f"projects/{project}/assets/{ASSET_NAME}"
    task_id = _ingest_table(asset_id, gcs_uri)

    print(f"[upload] waiting on ingestion (asset_id={asset_id}) ...")
    s = _wait(task_id)
    print(f"[upload] final state: {s.get('state')}  detail: {s.get('error_message','')}")

    print()
    print("Asset ready. Set in .env:")
    print(f"  EE_MUNICIPIOS_ASSET={asset_id}")


if __name__ == "__main__":
    main()
