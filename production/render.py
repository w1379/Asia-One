"""Render named plates or an ordered set of animated frames from the saved master."""
from pathlib import Path
import argparse
import sys
import time
import os
import bpy

base=Path(__file__).resolve().parent.parent
arg=argparse.ArgumentParser()
arg.add_argument('--width',type=int,default=1000)
arg.add_argument('--height',type=int)
arg.add_argument('--samples',type=int,default=12)
arg.add_argument('--shot',choices=list('ABCDEFP'))
arg.add_argument('--frames',default='480')
arg.add_argument('--name',default='proof')
arg.add_argument('--dest',default='proofs')
arg.add_argument('--still',action='store_true')
arg.add_argument('--deep',action='store_true')
arg.add_argument('--resume',action='store_true')
args=arg.parse_args(sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(base/'production'))
from cycles_device import activate
s=bpy.context.scene
activate(s)
s.cycles.samples=args.samples
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.026 if args.still else (.045 if args.deep else .068)
s.cycles.adaptive_min_samples=min(8,args.samples)
s.render.resolution_x=args.width
s.render.resolution_y=args.height or 2*round(args.width/2.15/2)
s.render.resolution_percentage=100
s.render.use_persistent_data=True
s.render.image_settings.color_depth='16' if (args.still or args.deep) else '8'
s.render.image_settings.compression=25
if args.shot:
    for marker in s.timeline_markers: marker.camera=None
dst=base/args.dest
dst.mkdir(exist_ok=True,parents=True)
def numbers(st):
    for interval in st.split(','):
        t=list(map(int,interval.split(':')))
        if len(t)==1: yield t[0]
        else: yield from range(t[0],t[1]+1,t[2] if len(t)==3 else 1)
for f in numbers(args.frames):
    start=time.perf_counter()
    s.frame_set(f)
    if args.shot:
        s.camera=next(c for c in bpy.data.objects if c.type=='CAMERA' and c.name.startswith(args.shot+' |'))
    ext=s.camera.name.startswith('E |')
    for coll in s.collection.children:
        family=coll.get('shot_family')
        if family=='EXTERIOR': coll.hide_render=not ext
        elif coll.name.startswith('07  |'): pass
        else: coll.hide_render=ext
    path=dst/(args.name+(f'_{f:04d}' if not args.still else '')+'.png')
    if args.resume and path.exists():
        if path.stat().st_size>100:
            with path.open('rb') as existing:
                existing.seek(-12,2)
                if existing.read()[4:8]==b'IEND':continue
    temp=path.with_name(path.stem+'.rendering.png')
    s.render.filepath=str(temp)
    bpy.ops.render.render(write_still=True)
    os.replace(temp,path)
    print('NEGATIVE',f,s.camera.name,path,round(time.perf_counter()-start,2),'s',flush=True)
