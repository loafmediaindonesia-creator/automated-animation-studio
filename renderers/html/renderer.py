from __future__ import annotations
import os, shutil, subprocess
from pathlib import Path
from typing import Any

def render_project(aps: dict[str, Any], workdir: Path) -> dict[str, Any]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install Playwright and Chromium before rendering") from exc
    ffmpeg = os.getenv("FFMPEG_BIN", "ffmpeg")
    if not shutil.which(ffmpeg): raise RuntimeError("FFmpeg binary not found")
    width, height = int(aps["output"]["width"]), int(aps["output"]["height"])
    fps = int(aps["output"].get("fps", 30))
    frames = workdir / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    index = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": width, "height": height})
        for scene in aps["scenes"]:
            page.set_content(scene_html(scene, width, height))
            count = max(1, round(float(scene["duration"]) * fps))
            for frame in range(count):
                page.evaluate("(t) => window.renderFrame(t)", frame / fps)
                page.screenshot(path=str(frames / f"{index:08d}.png"))
                index += 1
        browser.close()
    video = workdir / "video.mp4"
    cmd = [ffmpeg, "-y", "-framerate", str(fps), "-i", str(frames / "%08d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode: raise RuntimeError(proc.stderr[-2000:])
    return {"video": str(video), "frames": index, "fps": fps}

def scene_html(scene: dict[str, Any], width: int, height: int) -> str:
    parts = []
    for item in scene.get("elements", []):
        if item.get("type") == "background":
            parts.append(f'<div class="bg" style="background:{item.get("color", "#18212b")}"></div>')
        elif item.get("type") == "text":
            text = str(item.get("content", "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\\n", "<br>")
            parts.append(f'<div class="copy">{text}</div>')
    body = "".join(parts) or '<div class="copy">Empty scene</div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}html,body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;background:#18212b;font-family:Arial,sans-serif}}
    .bg{{position:absolute;inset:0}}.copy{{position:absolute;left:9%;top:34%;width:82%;font-size:{int(width*.075)}px;line-height:1.08;font-weight:800;color:#f4eee3;opacity:0;transform:translateY(28px)}}
    </style></head><body>{body}<script>window.renderFrame=t=>{{document.querySelectorAll('.copy').forEach(e=>{{let p=Math.max(0,Math.min(1,t/.7));e.style.opacity=p;e.style.transform='translateY('+(28*(1-p))+'px)'}})}};window.renderFrame(0)</script></body></html>"""
