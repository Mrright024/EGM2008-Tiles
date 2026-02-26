# EGM2008-Tiles

FastAPI backend + web UI for province-level clipping of the `EGM2008 1'` geoid model (`egm2008-1.pgm`) using GeographicLib data.

## What It Does

1. On startup, backend checks `egm2008-1.pgm`.
2. If missing, backend runs `geographiclib-get-geoids` to download the source model.
3. Backend pre-clips and stores a China tile (including Hong Kong, Macao, Taiwan).
4. User opens web UI, selects a province, clicks download.
5. Backend generates (or reuses cached) province tile and returns a `.pgm` file with province suffix.

## Project Layout

```text
app/
  main.py
  config.py
  models.py
  provinces.py
  services/
    pgm_geoid.py
    tile_service.py
frontend/
  index.html
  app.js
  styles.css
scripts/
  install_geographiclib_egm2008_1.sh
```

## Quick Start

1. Install Python dependencies:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. Copy environment file and adjust if needed:

```bash
cp .env.example .env
```

3. Start backend:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

4. Open:

- `http://127.0.0.1:8000/ui` (web frontend)
- `http://127.0.0.1:8000/docs` (OpenAPI / Swagger)

## Environment Variables

Prefix: `EGMT_`

- `EGMT_GEOID_MODEL`: source model name, default `egm2008-1`
- `EGMT_GEOID_DATA_PARENT_DIR`: GeographicLib data parent directory
- `EGMT_GEOID_DATA_SUBDIR`: default `geoids`
- `EGMT_GEOID_DOWNLOAD_BIN`: default `geographiclib-get-geoids`
- `EGMT_GEOID_DOWNLOAD_ENABLED`: default `true`
- `EGMT_TILES_DIR`: output tile directory, default `./data/tiles`
- `EGMT_CHINA_LAT_MIN/LAT_MAX/LON_MIN/LON_MAX`: China clipping bounds
- `EGMT_CORS_ALLOW_ORIGINS`: comma-separated origins

## API

- `GET /health`
- `GET /api/v1/provinces`
- `GET /api/v1/tiles/china/download`
- `GET /api/v1/tiles/provinces/{province_code}/download`

## Notes

- Province clipping uses approximate latitude/longitude boxes, not strict administrative polygons.
- Generated province files are regional PGM tiles. They are intended for download/storage and custom processing workflows.
- The original GeographicLib `Geoid` class is designed around world-wide grids; if you need direct `GeoidEval -n <model>` behavior, keep the original global model file.

