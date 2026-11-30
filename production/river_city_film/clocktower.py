"""Survey camera paths around the South Bank Harbour Clock House. Distances are metres."""
from math import cos, radians, sin
from pathlib import Path
import sys


TAKES = ("quay_rise", "street", "dial", "roofline")
# Faces share a 5.44 m opal panel at 27.87 m above the district datum.
TOWER = (-92.7, -14.8)


def view(take, u):
    """Return eye, aim and horizontal-sensor focal length at normalized time u."""
    if take == "quay_rise":
        # A long, shallow crane from the water picks up the house and copper cap.
        eye = (-128+9*u, 90-22*u, 4.1+7.8*u)
        aim = (-93+1.1*u, -16.8, 19.9+7.6*u)
        return eye, aim, 40
    if take == "street":
        # A low trolley travelling past the tower's west corner looks up at the dial.
        eye = (-125+8*u, 21-5*u, 2.8+1.35*u)
        aim = (-91.8+1.1*u, -15.6, 23.8+1.5*u)
        return eye, aim, 26
    if take == "dial":
        # Keep the same face readable as a second face and the rear facade turn in parallax.
        a = radians(-35+15*u)
        r = 28.5-2*u
        eye = (TOWER[0]+sin(a)*r, TOWER[1]+cos(a)*r, 27.3+1.8*u)
        aim = (-91.65, -14.05, 28.5+.35*u)
        return eye, aim, 56
    if take == "roofline":
        # Turn from the western eaves into the business district. The low angle
        # keeps the undeveloped eastern shore below the photographed roofline.
        eye = (-129+4*u, 4+5*u, 17.2+2.3*u)
        aim = (-87.8, -17.5, 31.85+.90*u)
        return eye, aim, 34
    raise ValueError(f"Unknown clock-house take {take!r}. Choose one of {TAKES}.")


def proofs():
    import argparse
    import hashlib
    import json
    import bpy
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root/"production/v3"))
    from photography import activate
    from river_ward.cameras import place
    p = argparse.ArgumentParser()
    p.add_argument("--takes",default="quay_rise:0.05,quay_rise:0.9,dial:0.55,street:0.45,roofline:0.55")
    p.add_argument("--width",type=int,default=832)
    p.add_argument("--samples",type=int,default=16)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    folder=root/"proofs/river_city_film/clocktower"
    folder.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    # A shooting copy in memory leaves timeline bindings in the inherited scene alone.
    scene.frame_set(493)
    for marker in scene.timeline_markers:
        marker.camera=None
    camera=bpy.data.objects.new("Clock house / proof camera",bpy.data.cameras.new("Clock house / proof camera"))
    scene.collection.objects.link(camera)
    camera.data.clip_start,camera.data.clip_end=.00008,100.
    camera.data.sensor_fit="HORIZONTAL"
    camera.data.sensor_width=36
    scene.camera=camera
    scene.render.resolution_x=args.width
    scene.render.resolution_y=round(args.width*9/16)
    scene.render.resolution_percentage=100
    scene.render.use_motion_blur=False
    scene.cycles.samples=args.samples
    scene.cycles.adaptive_min_samples=max(1,args.samples//5)
    activate(scene)
    source=Path(bpy.data.filepath)
    with source.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    for token in args.takes.split(","):
        name,time=token.split(":")
        u=float(time)
        pose=view(name,u)
        place(camera,pose)
        bpy.context.view_layer.update()
        dest=folder/f"{name}-{round(100*u):03}.png"
        scene.render.filepath=str(dest)
        bpy.ops.render.render(write_still=True)
        dest.with_suffix(".json").write_text(json.dumps(dict(source=source.name,sha256=digest,
            take=name,u=u,eye=pose[0],aim=pose[1],lens=pose[2],width=args.width,samples=args.samples),indent=2))
        print("CLOCK PROOF",dest,flush=True)


if __name__=="__main__":
    proofs()
