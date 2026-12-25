from __future__ import annotations
import subprocess, shutil
from pathlib import Path
from typing import Any
from playwright.sync_api import sync_playwright

def _esc(v: Any) -> str:
    return str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

def _scene_html(scene: dict[str,Any], w:int,h:int)->str:
    els=[]
    for el in scene.get("elements",[]):
        typ=el.get("type")
        if typ=="background": els.append(f'<div class="bg" style="background:{_esc(el.get("color","#18212b"))}"></div>')
        elif typ=="text":
            content=_esc(el.get("content","")).replace("\\n","<br>")
            style=el.get("style") or {}
            top=float(style.get("top",40)); left=float(style.get("left",9)); size=float(style.get("font_size",w*.075))
            color=_esc(style.get("color","#f4eee3")); align=_esc(style.get("align","left"))
            els.append(f'<div class="copy" style="top:{top}%;left:{left}%;font-size:{size}px;color:{color};text-align:{align}">{content}</div>')
    if not els: els.append('<div class="copy">Empty scene</div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}html,body{{margin:0;width:{w}px;height:{h}px;overflow:hidden;background:#18212b;font-family:Arial,sans-serif}}
    .bg{{position:absolute;inset:0}}.copy{{position:absolute;width:82%;line-height:1.08;font-weight:800;opacity:0;transform:translateY(24px);white-space:normal}}
    </style></head><body>{''.join(els)}<script>
    window.renderFrame=t=>document.querySelectorAll('.copy').forEach(e=>{{const p=Math.max(0,Math.min(1,t/0.65));e.style.opacity=p;e.style.transform='translateY('+(24*(1-p))+'px)'}});
    </script></body></html>"""

def render_project(aps:dict[str,Any],workdir:Path)->dict[str,Any]:
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("FFmpeg is missing")
    out=aps["output"]; w=int(out["width"]); h=int(out["height"]); fps=int(out.get("fps",30))
    frames=workdir/"frames"; frames.mkdir(parents=True,exist_ok=True); frame_idx=0
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
        for scene in aps["scenes"]:
            if scene.get("renderer")!="html": raise ValueError("HTML renderer only accepts scenes with renderer='html'")
            duration=float(scene["duration"]); count=max(1,round(duration*fps))
            page.set_content(_scene_html(scene,w,h),wait_until="load")
            for i in range(count):
                t=i/fps
                page.evaluate("(t)=>window.renderFrame(t)",t)
                page.screenshot(path=str(frames/f"{frame_idx:08d}.png"),animations="disabled")
                frame_idx+=1
        browser.close()
    target=workdir/"render.mp4"
    cmd=[ffmpeg,"-hide_banner","-loglevel","error","-y","-framerate",str(fps),"-i",str(frames/"%08d.png"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    subprocess.run(cmd,check=True,capture_output=True,text=True)
    return {"path":str(target),"frames":frame_idx,"fps":fps,"duration_seconds":frame_idx/fps}
