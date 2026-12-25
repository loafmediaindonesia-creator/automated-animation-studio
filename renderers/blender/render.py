"""Blender batch-render adapter starter."""
import argparse,json,sys
from pathlib import Path
import bpy
def main():
    p=argparse.ArgumentParser(); p.add_argument("--project",required=True); p.add_argument("--out",required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    spec=json.loads(Path(a.project).read_text()); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    cfg=spec["output"]; scene=bpy.context.scene
    scene.render.resolution_x=cfg["width"]; scene.render.resolution_y=cfg["height"]; scene.render.fps=cfg.get("fps",30)
    scene.render.image_settings.file_format="PNG"; scene.render.filepath=str(out/"frame_")
    scene.frame_start=1; scene.frame_end=max(1,int(sum(s["duration"] for s in spec["scenes"])*scene.render.fps))
    bpy.ops.render.render(animation=True)
if __name__=="__main__": main()
