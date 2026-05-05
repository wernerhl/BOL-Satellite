"""Shared utilities for the whl.Coca pipeline.

Mirrors whl.BoliviaSatellite/src/_common.py. GEE auth uses the Haiti
service-account key; GCS exports live under `gs://$GCS_BUCKET/$GCS_PREFIX/`.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv


def project_root() -> Path:
    env_root = os.environ.get("PROJECT_ROOT")
    if env_root:
        return Path(env_root)
    return Path(__file__).resolve().parents[1]


def load_env() -> None:
    load_dotenv(project_root() / ".env")


def load_yaml(relpath: str) -> dict:
    with open(project_root() / relpath) as f:
        return yaml.safe_load(f)


def paths() -> dict:
    return load_yaml("config/paths.yaml")


def zones() -> dict:
    return load_yaml("config/zones.yaml")


def ensure_dir(p: str | Path) -> Path:
    q = project_root() / p if not Path(p).is_absolute() else Path(p)
    q.mkdir(parents=True, exist_ok=True)
    return q


def abs_path(relpath: str) -> Path:
    p = Path(relpath)
    return p if p.is_absolute() else project_root() / p


def require_env(var: str) -> str:
    load_env()
    v = os.environ.get(var)
    if not v:
        raise RuntimeError(f"Missing required env var: {var} — see .env")
    return v


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def init_ee() -> None:
    """Initialize Earth Engine with the shared Haiti service-account key."""
    import ee
    load_env()
    project = require_env("GCP_PROJECT_ID")
    key_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if key_path and Path(key_path).exists():
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_file(
            key_path,
            scopes=[
                "https://www.googleapis.com/auth/earthengine",
                "https://www.googleapis.com/auth/cloud-platform",
            ],
        )
        ee.Initialize(credentials=creds, project=project)
    else:
        ee.Initialize(project=project)
