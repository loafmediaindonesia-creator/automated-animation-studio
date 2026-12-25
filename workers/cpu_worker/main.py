"""CPU worker HTTP entrypoint; connect Cloud Tasks and object storage before production."""
from fastapi import FastAPI, Header, HTTPException
import os
app=FastAPI(title="Animation CPU Worker")
@app.post("/tasks/render")
def render_task(payload:dict, x_cloudtasks_taskname:str|None=Header(default=None)):
    if os.getenv("REQUIRE_TASK_HEADER","false").lower()=="true" and not x_cloudtasks_taskname:
        raise HTTPException(401,"Cloud Tasks header required")
    return {"accepted":True,"task":x_cloudtasks_taskname,"status":"adapter_required","payload":payload}
