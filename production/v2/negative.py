"""Render a review shot at 30 distinct samples of world time per second.

Each cached JPEG is an actual Cycles exposure. This script can resume individual
shots without blending frames at the cuts. It also renders 16-bit release stills.
"""
from pathlib import Path
import argparse
import os
import sys
import time
import bpy


ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'production'))
from cycles_device import activate
CUT={'E':(0,135),'B':(135,330),'G':(330,465),'C':(465,630),'A':(630,900)}


def activate_gpu(scene):
    activate(scene)
    scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu=scene.cycles.device=='GPU'


def cutaway(scene,key):
    for c in scene.collection.children:
        if c.name.startswith('07  |'):continue
        c.hide_render=(c.get('shot_family')=='EXTERIOR')!=(key=='E')


def complete(p,still):
    if not p.exists() or p.stat().st_size<200:return False
    with p.open('rb') as stream:
        stream.seek(-12 if still else -2,2)
        tail=stream.read()
    return tail[4:8]==b'IEND' if still else tail==bytes((255,217))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['review','still'])
    ap.add_argument('--shots',default='EBGCA')
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--height',type=int)
    ap.add_argument('--samples',type=int,default=10)
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--stop',type=int,default=900)
    ap.add_argument('--frame',type=int,default=634)
    ap.add_argument('--folder',default='cache/v2/review30')
    ap.add_argument('--name',default='plate')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    s=bpy.context.scene;activate_gpu(s)
    still=args.mode=='still'
    s.cycles.samples=args.samples;s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_min_samples=min(8 if still else 4,args.samples)
    s.cycles.adaptive_threshold=.024 if still else .09
    s.cycles.volume_step_rate=.95 if still else 1.65
    s.render.resolution_x=args.width
    s.render.resolution_y=args.height or 2*round(args.width/2.15/2)
    s.render.resolution_percentage=100
    s.render.use_persistent_data=True;s.render.use_sequencer=False
    s.render.image_settings.file_format='PNG' if still else 'JPEG'
    s.render.image_settings.color_depth='16' if still else '8'
    s.render.image_settings.color_mode='RGB';s.render.image_settings.quality=97
    s.render.image_settings.compression=25
    dst=ROOT/args.folder;dst.mkdir(parents=True,exist_ok=True)
    for marker in s.timeline_markers:marker.camera=None
    for key in args.shots:
        camera=next(c for c in bpy.data.objects if c.type=='CAMERA' and c.name.startswith(key+' |'))
        frames=[args.frame] if still else range(max(CUT[key][0],args.start),min(CUT[key][1],args.stop))
        for i in frames:
            path=dst/(args.name+'.png' if still else '%04d.jpg'%i)
            if complete(path,still):continue
            ts=time.perf_counter()
            # Integral numerator avoids floating point drift on every fifth sample.
            integral,frac=divmod(i*4,5)
            s.frame_set(i if still else 1+integral,subframe=0. if still else frac/5)
            s.camera=camera
            cutaway(s,key)
            temp=path.with_name(path.stem+'.partial'+path.suffix)
            s.render.filepath=str(temp);bpy.ops.render.render(write_still=True)
            os.replace(temp,path)
            print(f'{key}  {i:04d}   {time.perf_counter()-ts:.2f} sec  {path.name}',flush=True)

if __name__=='__main__':main()
