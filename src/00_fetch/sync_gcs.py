"""Mirror gs://$GCS_BUCKET/$GCS_PREFIX/* into census_cannot_see/.

Uses google-cloud-storage (already installed via earthengine-api).
Skips files whose local size matches the remote size.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, init_ee, paths, require_env


def main() -> None:
    init_ee()  # populates env from .env
    from google.cloud import storage

    bucket_name = require_env("GCS_BUCKET")
    prefix = os.environ.get("GCS_PREFIX", "coca")
    data_root = abs_path(paths()["data_root"])

    client = storage.Client(project=os.environ["GCP_PROJECT_ID"])
    blobs = list(client.list_blobs(bucket_name, prefix=f"{prefix}/"))
    print(f"[sync] {len(blobs)} blobs under gs://{bucket_name}/{prefix}/")

    n_dl = 0
    for blob in blobs:
        rel = blob.name[len(prefix) + 1:]
        if not rel or rel.endswith("/"):
            continue
        # Skip the asset-staging shapefile zip — irrelevant for the panel.
        if rel.startswith("assets/"):
            continue
        local = data_root / rel
        local.parent.mkdir(parents=True, exist_ok=True)
        if local.exists() and local.stat().st_size == blob.size:
            continue
        print(f"[sync] {blob.name}  ({blob.size/1e6:.2f} MB) -> {local}")
        blob.download_to_filename(str(local))
        n_dl += 1
    print(f"[sync] downloaded {n_dl} new/changed file(s)")


if __name__ == "__main__":
    main()
