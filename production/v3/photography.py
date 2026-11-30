"""Native 60 Hz shot negatives. Atomic PNGs can be recovered independently."""
from pathlib import Path
import argparse
import os
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'production'))
from cycles_device import activate
# Half-open camera cuts indexed in presentation frames. No optical interpolation.
SHOTS=((0,'E',88,24,.030,.47),(270,'B',104,28,.029,.50),
       (510,'J',112,32,.028,.48),(660,'G',112,32,.028,.54),
       (930,'C',112,32,.029,.54),(1260,'A',128,36,.026,.46))

def setup(s):
    s.render.engine='CYCLES'
    s.cycles.samples=128;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_min_samples=36
    s.cycles.adaptive_threshold=.026;s.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    s.cycles.filter_width=1.68;s.cycles.seed=67;s.cycles.use_animated_seed=False
    s.cycles.volume_step_rate=.85;s.cycles.blur_glossy=1.15
    s.cycles.sample_clamp_indirect=4.0;s.cycles.sample_clamp_direct=16.
    s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_prefilter='ACCURATE';s.cycles.denoising_quality='HIGH'
    s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    s.render.use_motion_blur=True;s.render.motion_blur_shutter=.5
    s.render.resolution_x=3440;s.render.resolution_y=1440;s.render.resolution_percentage=100
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
    s.render.use_border=False;s.render.use_sequencer=False;s.render.use_persistent_data=True
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='16';s.render.image_settings.compression=22
    s.render.dither_intensity=0
    s.render.filepath='//../cache/v3/native/'
    s['Delivery format']='3440 x 1440 square pixels / 60 native exposures each second / AgX / 16-bit RGB negative'

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--start',type=int,default=0);ap.add_argument('--stop',type=int,default=1800)
    ap.add_argument('--stride',type=int,default=1,help='Lab sampling interval in true presentation frames')
    ap.add_argument('--indices',help='Comma-separated singleton or inclusive a:b ranges for lab use')
    ap.add_argument('--folder',required=True);ap.add_argument('--width',type=int,default=3440)
    ap.add_argument('--crop',help='Native-pixel x,y,w,h measured from the top left, for 1:1 tracking tests')
    ap.add_argument('--samples',type=int,help='Lab override only')
    ap.add_argument('--control',action='store_true',help='Second-edition sampling, same new camera and full-size gate for A/B comparison')
    ap.add_argument('--no-blur',action='store_true',help='Lab control')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    s=bpy.context.scene
    if s.render.fps!=60 or s.frame_end!=1800:raise ValueError('Wrong camera negative')
    setup(s);activate(s)
    s.render.resolution_x=args.width;s.render.resolution_y=2*round(args.width*1440/3440/2)
    if args.crop:
        x,y,w,h=map(int,args.crop.split(','))
        W,H=s.render.resolution_x,s.render.resolution_y
        if not (0<=x<x+w<=W and 0<=y<y+h<=H):raise ValueError(args.crop)
        s.render.use_border=True;s.render.use_crop_to_border=True
        s.render.border_min_x=x/W;s.render.border_max_x=(x+w)/W
        s.render.border_min_y=(H-y-h)/H;s.render.border_max_y=(H-y)/H
    folder=ROOT/args.folder;folder.mkdir(exist_ok=True,parents=True)
    indices=range(args.start,args.stop,args.stride)
    if args.indices:
        indices=[]
        for token in args.indices.split(','):
            bounds=list(map(int,token.split(':')));indices.extend(range(bounds[0],bounds[-1]+1))
    for i in indices:
        if not 0<=i<1800:raise ValueError(i)
        path=folder/f'{i:05d}.png'
        if path.is_file():
            # A frame's CRC and exact header are checked by the independent supervisor.
            with path.open('rb') as f:f.seek(-12,2);tail=f.read()
            if tail==bytes.fromhex('0000000049454e44ae426082'):continue
        start=time.monotonic()
        cut,code,budget,minimum,threshold,shutter=next(k for k in reversed(SHOTS) if i>=k[0])
        s.cycles.samples=args.samples or budget
        s.cycles.adaptive_min_samples=min(minimum,s.cycles.samples)
        s.cycles.adaptive_threshold=threshold
        s.render.motion_blur_shutter=shutter
        # A shot change opens its own shutter. Only the exterior/interior switch
        # changes the physical set; boundary frames need a one-sided shutter.
        s.render.motion_blur_position='START' if i==cut else 'CENTER'
        s.render.use_motion_blur=not args.no_blur
        if args.control:
            s.cycles.samples=10;s.cycles.adaptive_min_samples=4;s.cycles.adaptive_threshold=.09
            s.cycles.filter_width=1.5;s.cycles.seed=0;s.cycles.sample_clamp_indirect=10.;s.cycles.sample_clamp_direct=0.
            s.cycles.volume_step_rate=1.65;s.render.use_motion_blur=False
        s.frame_set(i+1)
        if not s.camera.name.startswith(code+' |'):raise RuntimeError((i,s.camera.name,code))
        for c in s.collection.children:
            if not c.name.startswith('07  |'):c.hide_render=(c.get('shot_family')=='EXTERIOR')!=(code=='E')
        temp=path.with_name(path.stem+'.partial.png');s.render.filepath=str(temp)
        bpy.ops.render.render(write_still=True);os.replace(temp,path)
        print(f'FRAME {i:05d} {code} {time.monotonic()-start:.3f}s {path.stat().st_size} bytes',flush=True)

if __name__=='__main__':main()
