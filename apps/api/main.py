from __future__ import annotations
import json, os, sqlite3, threading, uuid, tempfile, shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DB_PATH=Path(os.getenv("STUDIO_DB_PATH","/tmp/studio/studio.db")); DB_PATH.parent.mkdir(parents=True,exist_ok=True)
OUTPUT_DIR=Path(os.getenv("STUDIO_OUTPUT_DIR","/tmp/studio/outputs")); OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
LOCK=threading.RLock()
app=FastAPI(title="Automated Animation Studio API",version="0.3.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","*").split(","),allow_methods=["GET","POST","PUT"],allow_headers=["*"])

def conn():
    c=sqlite3.connect(DB_PATH,timeout=30); c.row_factory=sqlite3.Row; return c
def init_db():
    with conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,title TEXT NOT NULL,aps TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,project_id TEXT NOT NULL,status TEXT NOT NULL,progress INTEGER NOT NULL,quality TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,result TEXT,note TEXT)")
init_db()
class ProjectIn(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    aps:dict[str,Any]
class RenderIn(BaseModel):
    quality:str="preview"
def validate_aps(a:dict[str,Any])->dict[str,Any]:
    e=[]; out=a.get("output") or {}; scenes=a.get("scenes")
    if a.get("schema_version")!="1.0": e.append("schema_version must be 1.0")
    if not a.get("project_id"): e.append("project_id is required")
    for k in ("width","height","fps"):
        v=out.get(k)
        if not isinstance(v,(int,float)) or isinstance(v,bool) or v<=0: e.append(f"output.{k} must be positive")
    if not isinstance(scenes,list) or not scenes: e.append("scenes must be a non-empty array")
    else:
        for i,s in enumerate(scenes):
            p=f"scenes[{i}]"; cam=s.get("camera") or {}
            if not s.get("id"): e.append(p+".id is required")
            if not isinstance(s.get("duration"),(int,float)) or s["duration"]<=0: e.append(p+".duration must be positive")
            if s.get("renderer") not in ("html","blender","manim"): e.append(p+".renderer unsupported")
            if not cam.get("shot"): e.append(p+".camera.shot is required")
            if not cam.get("movement"): e.append(p+".camera.movement must be explicit (static if no movement)")
            if cam.get("secondary_movement"): e.append(p+".camera allows exactly one independent movement")
    return {"valid":not e,"errors":e,"warnings":[]}
def project_dict(r):
    d=dict(r); d["aps"]=json.loads(d["aps"]); return d
def job_dict(r): return dict(r)
def token_ok(token:str|None)->bool:
    required=os.getenv("STUDIO_API_TOKEN")
    return not required or token==required
@app.get("/health")
def health(): return {"status":"ok","version":app.version,"database":"sqlite"}
@app.get("/api/status")
def status(): return {"api":"ok","database":"sqlite","queue":os.getenv("QUEUE_MODE","local"),"renderer":"html_ffmpeg"}
@app.post("/api/validate")
def validate(payload:dict[str,Any]): return validate_aps(payload.get("aps",{}))
@app.get("/api/projects")
def list_projects():
    with conn() as c: rows=c.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return {"items":[project_dict(r) for r in rows]}
@app.post("/api/projects")
def create_project(d:ProjectIn):
    v=validate_aps(d.aps)
    if not v["valid"]: raise HTTPException(422,detail=v)
    now=datetime.now(timezone.utc).isoformat(); pid="prj_"+uuid.uuid4().hex[:12]
    with conn() as c: c.execute("INSERT INTO projects VALUES(?,?,?,?,?)",(pid,d.title,json.dumps(d.aps),now,now))
    with conn() as c: r=c.execute("SELECT * FROM projects WHERE id=?",(pid,)).fetchone()
    return project_dict(r)
@app.get("/api/projects/{pid}")
def get_project(pid:str):
    with conn() as c: r=c.execute("SELECT * FROM projects WHERE id=?",(pid,)).fetchone()
    if not r: raise HTTPException(404,"Project not found")
    return project_dict(r)
@app.put("/api/projects/{pid}")
def update_project(pid:str,d:ProjectIn):
    v=validate_aps(d.aps)
    if not v["valid"]: raise HTTPException(422,detail=v)
    now=datetime.now(timezone.utc).isoformat()
    with conn() as c: cur=c.execute("UPDATE projects SET title=?,aps=?,updated_at=? WHERE id=?",(d.title,json.dumps(d.aps),now,pid))
    if not cur.rowcount: raise HTTPException(404,"Project not found")
    return get_project(pid)
@app.post("/api/projects/{pid}/render")
def queue_render(pid:str,d:RenderIn,x_studio_token:str|None=Header(default=None)):
    if not token_ok(x_studio_token): raise HTTPException(401,"Invalid studio token")
    if d.quality not in ("preview","final"): raise HTTPException(422,"quality must be preview or final")
    with conn() as c: p=c.execute("SELECT id,title,aps FROM projects WHERE id=?",(pid,)).fetchone()
    if not p: raise HTTPException(404,"Project not found")
    aps=json.loads(p["aps"])
    if any(s.get("renderer")!="html" for s in aps["scenes"]): raise HTTPException(422,"This local render endpoint currently supports HTML scenes only")
    jid="job_"+uuid.uuid4().hex[:12]; now=datetime.now(timezone.utc).isoformat()
    with conn() as c:
        c.execute("INSERT INTO jobs(id,project_id,status,progress,quality,created_at,updated_at,note) VALUES(?,?,?,?,?,?,?,?)",(jid,pid,"queued",0,d.quality,now,now,"queued"))
    if os.getenv("RENDER_ENABLED","false").lower()=="true":
        try:
            from renderers.html.renderer import render_project
            workdir=Path(tempfile.mkdtemp(prefix=jid+"-",dir=OUTPUT_DIR))
            with conn() as c: c.execute("UPDATE jobs SET status='rendering',progress=5,updated_at=? WHERE id=?",(datetime.now(timezone.utc).isoformat(),jid))
            result=render_project(aps,workdir)
            final=OUTPUT_DIR/(jid+".mp4"); shutil.copy2(result["path"],final)
            with conn() as c: c.execute("UPDATE jobs SET status='completed',progress=100,result=?,note=?,updated_at=? WHERE id=?",(json.dumps({"file":str(final),"frames":result["frames"],"duration_seconds":result["duration_seconds"]}),"Render completed",datetime.now(timezone.utc).isoformat(),jid))
        except Exception as exc:
            with conn() as c: c.execute("UPDATE jobs SET status='failed',note=?,updated_at=? WHERE id=?",(str(exc)[:1200],datetime.now(timezone.utc).isoformat(),jid))
    with conn() as c: j=c.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone()
    return job_dict(j)
@app.get("/api/render-jobs")
def list_jobs():
    with conn() as c: rows=c.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
    return {"items":[job_dict(r) for r in rows]}
@app.get("/api/render-jobs/{jid}")
def get_job(jid:str):
    with conn() as c: j=c.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone()
    if not j: raise HTTPException(404,"Job not found")
    return job_dict(j)
@app.get("/api/render-jobs/{jid}/download")
def download_job(jid:str,x_studio_token:str|None=Header(default=None)):
    if not token_ok(x_studio_token): raise HTTPException(401,"Invalid studio token")
    with conn() as c: j=c.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone()
    if not j: raise HTTPException(404,"Job not found")
    if j["status"]!="completed" or not j["result"]: raise HTTPException(409,"Render not completed")
    from fastapi.responses import FileResponse
    result=json.loads(j["result"]); path=Path(result["file"])
    if not path.exists(): raise HTTPException(404,"Render file is missing")
    return FileResponse(path,media_type="video/mp4",filename=jid+".mp4")
