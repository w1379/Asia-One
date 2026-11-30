"""Render selected conventional cameras from an opened district or original set."""
from pathlib import Path
import sys

import bpy

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'production/v3'))
from river_ward import cameras
from photography import activate

if __name__ == '__main__':
    folder,width,samples,*numbers=sys.argv[sys.argv.index('--')+1:]
    scene=bpy.context.scene
    if not bpy.data.objects.get('South Bank / 01 Market Street'):
        cameras.configure(scene)
        cameras.lighting()
    activate(scene)
    scene.render.resolution_x=int(width)
    scene.render.resolution_y=round(int(width)*.625)
    scene.cycles.samples=int(samples)
    minimum=32 if scene.get('South Bank study')=='Civil twilight' else 12
    scene.cycles.adaptive_min_samples=min(minimum, max(1,int(samples)//3))
    out=ROOT/folder
    out.mkdir(parents=True,exist_ok=True)
    for name in cameras.VIEWS:
        number=name[:2]
        if numbers and number not in numbers:
            continue
        scene.camera=bpy.data.objects['South Bank / '+name]
        scene.render.filepath=str(out/(number+'.png'))
        bpy.ops.render.render(write_still=True)
        print('SURVEY FRAME',name,flush=True)
    if 'detail' in numbers:
        # A long-lens material check from above the quay. Leave the numbered
        # cameras in the saved survey untouched.
        study = scene.camera.copy()
        study.data = scene.camera.data.copy()
        scene.collection.objects.link(study)
        cameras.place(study, ((-134,58,18),(67,-115,74),105))
        scene.camera = study
        scene.render.filepath = str(out/'detail.png')
        bpy.ops.render.render(write_still=True)
        print('SURVEY FRAME evening offices / 105 mm',flush=True)
