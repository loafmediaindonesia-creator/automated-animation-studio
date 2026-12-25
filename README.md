# Automated Animation Studio
Cloud-oriented hybrid animation workspace for Loaf Media using Animation Project Specification (APS).

## Starter features
- Browser APS editor and validator.
- FastAPI project API and APS validation.
- SQLite metadata adapter for single-instance testing.
- HTML renderer using Playwright deterministic frame capture and FFmpeg MP4 encoding.
- Blender batch-render starter adapter.
- Playwright/FFmpeg API container and GitHub Actions tests.

## Run API locally
```bash
pip install -r apps/api/requirements.txt
playwright install chromium
# Install FFmpeg separately if needed
uvicorn apps.api.main:app --host 0.0.0.0 --port 8080
```
Set `RENDER_ENABLED=true` only for short local tests. Long production jobs must use Cloud Tasks and isolated Cloud Run workers. Set `STUDIO_API_TOKEN` before exposing render/download routes.

## Endpoints
- `GET /health`, `GET /api/status`
- `POST /api/validate`
- `GET/POST /api/projects`
- `GET/PUT /api/projects/{id}`
- `POST /api/projects/{id}/render`
- `GET /api/render-jobs`, `GET /api/render-jobs/{id}`
- `GET /api/render-jobs/{id}/download`

## Production target
Vercel dashboard; Cloud Run API and dedicated CPU/GPU render workers; Cloud Tasks for async queue/retries; Supabase Postgres for durable metadata; private R2 or Vercel Blob for media. Use signed uploads/downloads, authentication, idempotency, quotas and monitoring.

## Limitations
SQLite and local outputs are single-instance test adapters. Cloud Run filesystem is ephemeral and not shared across instances. Before production use, migrate metadata to Postgres, persist files in object storage, wire the durable queue and isolate renderer workers. Do not run long video renders inside Vercel Functions.
