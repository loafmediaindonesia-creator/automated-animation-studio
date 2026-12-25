# Automated Animation Studio

Cloud-oriented hybrid animation workspace for Loaf Media. The project uses a shared Animation Project Specification (APS) so scenes can be routed to different renderers.

## Current repository

- `index.html`: lightweight browser APS editor and local structural validator.
- `apps/api`: FastAPI starter for projects, APS validation, and render-job records.
- `core/aps.schema.json`: JSON Schema for APS v1.0.
- `renderers/html`: deterministic Playwright frame capture and FFmpeg encoding starter.
- `renderers/blender`: Blender background-render adapter starter.
- `workers`: CPU, GPU, and encoding worker entrypoints (integration stubs).
- `tests`: API validation tests and GitHub Actions workflow.
- `Dockerfile.*`: container starting points for API and render workers.

## Local API

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r apps/api/requirements.txt
uvicorn apps.api.main:app --reload --port 8000
```

Health: `GET /health`

API routes:
- `POST /api/validate`
- `GET/POST /api/projects`
- `GET/PUT /api/projects/{id}`
- `POST /api/projects/{id}/render`
- `GET /api/render-jobs`
- `GET /api/render-jobs/{id}`

## APS baseline

- Output: 1080x1920 (9:16), 30 fps for final vertical content.
- Preview can be configured at 720p.
- Each scene declares a renderer, duration, story beat, emotion, camera shot, and explicit camera movement (use `static` when there is no move).
- Keep one independent camera move per clip; choose lens, aperture, angle, and lighting to support the story beat.

## Deployment architecture target

- Vercel: dashboard.
- Google Cloud Run: FastAPI API and CPU/GPU workers.
- Cloud Tasks: asynchronous render dispatch and retries.
- Supabase: project/job metadata.
- Cloudflare R2: source assets and render outputs.
- FFmpeg: compositing, audio, subtitles, and final encoding.

## Important implementation status

This is a starter implementation, not yet a production render service. The browser dashboard currently validates APS locally. The API stores projects and job records in process memory; the render endpoint creates a queued placeholder. Cloud Tasks, persistent database/storage adapters, authenticated task dispatch, real worker execution, audio/subtitle compositing, caching, and production monitoring still need implementation and configuration. Do not expose the API publicly without adding authentication and durable storage.

## Tests

```bash
pip install -r apps/api/requirements.txt pytest
pytest -q
```
