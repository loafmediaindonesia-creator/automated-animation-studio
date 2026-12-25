from __future__ import annotations
import os, threading, uuid
from datetime import datetime, timezone
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

PROJECTS: dict[str, dict[str, Any]] = {}
JOBS: dict[str, dict[str, Any]] = {}
LOCK = threading.RLock()
app = FastAPI(title="Automated Animation Studio API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"])

class ProjectIn(BaseModel):
    title: str
    aps: dict[str, Any]

class RenderIn(BaseModel):
    quality: str = "preview"

def validate_aps(aps: dict[str, Any]) -> dict[str, Any]:
    errors = []
    if aps.get("schema_version") != "1.0": errors.append("schema_version must be 1.0")
    if not aps.get("project_id"): errors.append("project_id is required")
    output = aps.get("output") or {}
    for key in ("width", "height", "fps"):
        if not isinstance(output.get(key), (int, float)) or output[key] <= 0:
            errors.append(f"output.{key} must be positive")
    scenes = aps.get("scenes")
    if not isinstance(scenes, list) or not scenes: errors.append("scenes must be a non-empty array")
    else:
        for i, scene in enumerate(scenes):
            prefix = f"scenes[{i}]"
            if not scene.get("id"): errors.append(prefix + ".id is required")
            if not isinstance(scene.get("duration"), (int, float)) or scene["duration"] <= 0: errors.append(prefix + ".duration must be positive")
            if scene.get("renderer") not in ("html", "blender", "manim"): errors.append(prefix + ".renderer unsupported")
            camera = scene.get("camera") or {}
            if not camera.get("shot"): errors.append(prefix + ".camera.shot is required")
            if not camera.get("movement"): errors.append(prefix + ".camera.movement must be explicit (use static)")
    return {"valid": not errors, "errors": errors, "warnings": []}

@app.get("/health")
def health(): return {"status": "ok", "version": app.version}

@app.post("/api/validate")
def validate(payload: dict[str, Any]): return validate_aps(payload.get("aps", {}))

@app.get("/api/projects")
def list_projects():
    with LOCK: return {"items": list(PROJECTS.values())}

@app.post("/api/projects")
def create_project(data: ProjectIn):
    result = validate_aps(data.aps)
    if not result["valid"]: raise HTTPException(422, detail=result)
    pid = "prj_" + uuid.uuid4().hex[:12]
    item = {"id": pid, "title": data.title, "aps": data.aps, "created_at": datetime.now(timezone.utc).isoformat()}
    with LOCK: PROJECTS[pid] = item
    return item

@app.get("/api/projects/{pid}")
def get_project(pid: str):
    with LOCK: item = PROJECTS.get(pid)
    if not item: raise HTTPException(404, "Project not found")
    return item

@app.put("/api/projects/{pid}")
def update_project(pid: str, data: ProjectIn):
    result = validate_aps(data.aps)
    if not result["valid"]: raise HTTPException(422, detail=result)
    with LOCK:
        if pid not in PROJECTS: raise HTTPException(404, "Project not found")
        PROJECTS[pid].update(title=data.title, aps=data.aps)
        return PROJECTS[pid]

@app.post("/api/projects/{pid}/render")
def queue_render(pid: str, data: RenderIn):
    with LOCK:
        project = PROJECTS.get(pid)
        if not project: raise HTTPException(404, "Project not found")
        jid = "job_" + uuid.uuid4().hex[:12]
        job = {"id": jid, "project_id": pid, "project_title": project["title"], "status": "queued", "progress": 0, "quality": data.quality, "created_at": datetime.now(timezone.utc).isoformat(), "note": "Queue adapter not configured; starter placeholder."}
        JOBS[jid] = job
        return job

@app.get("/api/render-jobs")
def list_jobs():
    with LOCK: return {"items": list(JOBS.values())[::-1]}

@app.get("/api/render-jobs/{jid}")
def get_job(jid: str):
    with LOCK: job = JOBS.get(jid)
    if not job: raise HTTPException(404, "Job not found")
    return job
