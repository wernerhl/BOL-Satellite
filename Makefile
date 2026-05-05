# whl.Coca — "What the Census Cannot See" data acquisition pipeline.
# Reuses whl.BoliviaSatellite venv + Haiti GCP service-account key.
#
# `make all` runs every fetch step in order. Most steps queue GEE exports
# to GCS (gs://$(GCS_BUCKET)/$(GCS_PREFIX)/) and return immediately —
# poll with `make ee-status`. Manual steps (coca PDFs, INE census, FELCN)
# print instructions.

SHELL := /bin/bash
PY    := /Users/whl/Documents/whl.BoliviaSatellite/.venv/bin/python

.PHONY: all boundaries viirs no2 buildings s2 osm firms aux manual panel \
        ee-status ee-queue sync borders help fetch \
        v2 v2-no2-daily v2-co v2-mining-ndvi v2-manual ee-queue-v2 panel-v2

help:
	@echo "Targets:"
	@echo "  boundaries     §1 GADM Bolivia level-3 municipios → 01_boundaries/"
	@echo "  viirs          §2 VIIRS monthly avg_rad → GEE export to GCS + zonal stats"
	@echo "  no2            §3 TROPOMI NO₂ monthly + seasonal → GEE export to GCS"
	@echo "  buildings      §4 Google Open Buildings v3 zonal counts via GEE"
	@echo "  s2             §5 Sentinel-2 annual NDVI/NDBI/SWIR zonal means via GEE"
	@echo "  osm            §9b OSM Bolivia roads → municipal road density"
	@echo "  firms          §9d NASA FIRMS active fires Bolivia 2014–present"
	@echo "  aux            §9a §9c §9f SRTM + CHIRPS + ERA5 + WorldPop via GEE"
	@echo "  manual         §6 §7 §8 print manual-acquisition instructions"
	@echo "  ee-status      poll active GEE export tasks"
	@echo "  ee-queue       queue every GEE export at once (viirs+no2+buildings+s2+aux)"
	@echo "  sync           pull completed GEE outputs from gs://haiti-sae-2026/coca/"
	@echo "  borders        §9e centroid distance to neighbour countries"
	@echo "  panel          merge all sources into census_cannot_see/municipal_panel.csv"
	@echo "  fetch          boundaries + osm + firms + borders + ee-queue + sync"
	@echo "  all            fetch then panel"
	@echo
	@echo "  --- v2 addendum ---"
	@echo "  v2-no2-daily   §2A daily TROPOMI NO₂ with day-of-week tagging"
	@echo "  v2-co          §3B TROPOMI CO monthly municipal means"
	@echo "  v2-mining-ndvi §3A NDVI disturbance along mining-corridor rivers"
	@echo "  ee-queue-v2    queue all v2 GEE exports at once"
	@echo "  v2-manual      print v2 manual-source playbook (§1B/C/D/E §2B/C §3C/D §4A/B)"
	@echo "  panel-v2       merge v2 sources into census_cannot_see/municipal_panel_v2.csv"

boundaries:
	$(PY) src/00_fetch/fetch_boundaries.py

viirs:
	$(PY) src/00_fetch/fetch_viirs.py

no2:
	$(PY) src/00_fetch/fetch_no2.py

buildings:
	$(PY) src/00_fetch/fetch_buildings.py

s2:
	$(PY) src/00_fetch/fetch_sentinel2.py

osm:
	$(PY) src/00_fetch/fetch_osm.py

firms:
	$(PY) src/00_fetch/fetch_firms.py

aux:
	$(PY) src/00_fetch/fetch_dem.py
	$(PY) src/00_fetch/fetch_chirps.py
	$(PY) src/00_fetch/fetch_era5.py
	$(PY) src/00_fetch/fetch_worldpop.py
	$(PY) src/00_fetch/fetch_borders.py

manual:
	$(PY) src/00_fetch/manual_instructions.py

ee-status:
	$(PY) src/00_fetch/ee_status.py

ee-queue:
	$(PY) src/00_fetch/queue_all_gee.py

sync:
	$(PY) src/00_fetch/sync_gcs.py

borders:
	$(PY) src/00_fetch/fetch_borders.py

panel: sync
	$(PY) src/02_panel/build_panel.py

fetch: boundaries osm firms borders ee-queue sync

all: fetch panel

# ---------- v2 addendum ----------
v2-no2-daily:
	$(PY) src/00_fetch/fetch_no2_daily_dow.py

v2-co:
	$(PY) src/00_fetch/fetch_co_monthly.py

v2-mining-ndvi:
	$(PY) src/00_fetch/fetch_mining_ndvi.py

ee-queue-v2:
	$(PY) src/00_fetch/queue_all_gee.py --only-v2

v2-manual:
	$(PY) src/00_fetch/manual_instructions_v2.py

panel-v2: sync
	@echo "(panel-v2 builder — extend src/02_panel/build_panel.py once v2 sources land)"
