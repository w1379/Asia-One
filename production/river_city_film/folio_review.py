"""Render moving camera proofs for the 30-second folio edit, on the River Run set."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'cache/river_city_film/folio-review'
TAKES = {'park':(52,162,5), 'market':(163,264,5), 'towers':(265,369,5),
         'dusk':(370,429,5), 'crossing':(430,552,3)}


def indices(name):
    first,last,step = TAKES[name]
    return sorted(set(range(first,last+1,step)) | {last})


def camera_pose(take, frame):
    if take == 'crossing':
        # Surveyed shore position of skyline-0509.png.
        p = .5 + (frame - 509) / 240
        return (100-8*p, 244+2.7*p, 3.5+2*p), (-13-4*p, -32, 55+2*p), 30
    from folio_review_views import view
    first, last, _ = TAKES[take]
    return view(take, (frame-first)/(last-first))


def render():
    import bpy
    sys.path[:0] = [str(Path(__file__).parent),str(ROOT/'production/v3')]
    from river_ward.cameras import place
    from photography import activate
    parser=argparse.ArgumentParser()
    parser.add_argument('takes',nargs='+',choices=tuple(TAKES))
    opt=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene=bpy.context.scene
    if Path(bpy.data.filepath).name!='Asia One - River Run.blend':
        raise ValueError('Use the preserved boat and two-bank set')
    for marker in scene.timeline_markers:
        marker.camera=None
    camera=bpy.data.objects.new('Folio review / dolly',bpy.data.cameras.new('Folio review / lens'))
    scene.collection.objects.link(camera)
    camera.data.sensor_fit,camera.data.sensor_width='HORIZONTAL',36
    camera.data.clip_start,camera.data.clip_end=.00008,120
    scene.camera=camera
    activate(scene)
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=768,432,100
    scene.cycles.samples,scene.cycles.adaptive_min_samples=16,4
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.compression=15
    folder=OUT/'exposures'
    folder.mkdir(parents=True,exist_ok=True)
    for take in opt.takes:
        first,last,step=TAKES[take]
        for f in indices(take):
            dest=folder/f'{f:04}.png'
            if dest.is_file():
                continue
            pose=camera_pose(take,f)
            scene.frame_set(f)
            scene.camera=camera
            place(camera,pose)
            scene.render.motion_blur_position='START' if f==first else 'CENTER'
            tmp=dest.with_suffix('.partial.png')
            scene.render.filepath=str(tmp)
            bpy.ops.render.render(write_still=True)
            tmp.replace(dest)
            print(take,f,flush=True)


if __name__=='__main__':
    render()
