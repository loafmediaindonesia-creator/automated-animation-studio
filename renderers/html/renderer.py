from __future__ import annotations
import subprocess, shutil
from pathlib import Path
from typing import Any
from playwright.sync_api import sync_playwright

def esc(v:Any)->str:
    return str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

def scene_html(scene:dict[str,Any],width:int,height:int)->str:
    parts=[]
    for el in scene.get("elements",[]):
        if el.get("type")=="background":
            parts.append(f'<div class="bg" style="background:{esc(el.get("color","#18212b"))}"></div>')
        elif el.get("type")=="text":
            content=esc(el.get("content","")).replace("\\n","<br>")
            style=el.get("style") or {}
            top=float(style.get("top",38)); left=float(style.get("left",9)); size=float(style.get("font_size",width*.075))
            color=esc(style.get("color","#f4eee3")); align=esc(style.get("align","left"))
            parts.append(f'<div class="copy" style="top:{top}%;left:{left}%;font-size:{size}px;color:{color};text-align:{align}">{content}</div>')
    if not parts: parts.append('<div class="copy">Empty scene</div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:#18212b;font-family:Arial,sans-serif}}
    .bg{{position:absolute;inset:0}}.copy{{position:absolute;width:82%;line-height:1.08;font-weight:800;opacity:0;transform:translateY(24px)}}
    </style></head><body>{''.join(parts)}<script>
    window.renderFrame=t=>document.querySelectorAll('.copy').forEach(e=>{{const p=Math.max(0,Math.min(1,t/.65));e.style.opacity=p;e.style.transform='translateY('+(24*(1-p))+'px')}});
    </script></body></html>"""

def render_project(aps:dict[str,Any],workdir:Path)->dict[str,Any]:
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("FFmpeg is missing")
    width=int(aps["output"]["width"]); height=int(aps["output"]["height"]); fps=int(aps["output"].get("fps",30))
    frames=workdir/"frames"; frames.mkdir(parents=True,exist_ok=True); index=0
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
        for scene in aps["scenes"]:
            if scene.get("renderer")!="html": raise ValueError("Only HTML scenes are supported by this renderer")
            count=max(1,round(float(scene["duration"])*fps))
            page.set_content(scene_html(scene,width,height),wait_until="load")
            for frame in range(count):
                page.evaluate("(t)=>window.renderFrame(t)",frame/fps)
                page.screenshot(path=str(frames/f"{index:08d}.png"),animations="disabled")
                index+=1
        browser.close()
    video=workdir/"render.mp4"
    cmd=[ffmpeg,"-hide_banner","-loglevel","error","-y","-framerate",str(fps),"-i",str(frames/"%08d.png"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(video)]
    subprocess.run(cmd,check=True,capture_output=True,text=True)
    return {"video":str(video),"frames":index,"fps":fps,"duration_seconds":index/fps}
