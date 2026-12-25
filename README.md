# Automated Animation Studio
Cloud-oriented hybrid animation workspace for Loaf Media, driven by Animation Project Specification (APS).

## Current modules
- `index.html`: mobile-friendly browser APS editor and validator.
- `apps/api`: FastAPI with APS validation, SQLite-backed project/job metadata and REST endpoints.
- `core/aps.schema.json`: APS v1 JSON Schema.
- `renderers/html`: Playwright frame capture and FFmpeg MP4 encode starter.
- `renderers/blender`: Blender background render adapter.
- `workers`: CPU/GPU/encoder worker entrypoints.
- `Dockerfile.api`: deployable container for API.
- `.github/workflows/tests.yml`: validation test workflow.

## Run locally
```bash
pip install -r apps/api/requirements.txt
uvicorn apps.api.main:app --host 0.0.0.0 --port 8080
```
Health: `GET /health`; API status: `GET /api/status`.

## Endpoints
- `POST /api/validate`
- `GET/POST /api/projects`
- `GET/PUT /api/projects/{id}`
- `POST /api/projects/{id}/render`
- `GET /api/render-jobs` and `GET /api/render-jobs/{id}`

## Deployment design
Vercel dashboard; Cloud Run API and isolated render workers; Cloud Tasks for async queue/retries; Supabase Postgres for durable metadata; Cloudflare R2 for project assets and MP4s. Keep API authentication, signed object URLs, task authentication and quotas enabled before public production.

## Important status
SQLite is a starter persistent adapter suitable for a single container filesystem, not horizontal Cloud Run production (ephemeral filesystem and instance concurrency). For Cloud Run production, migrate metadata to Supabase/Postgres. Render job records are currently queued only: Cloud Tasks, real worker execution, output upload, retries, cancellation, billing and observability adapters still require cloud credentials and deployment configuration. HTML capture needs Playwright Chromium and FFmpeg installed in the worker image.
