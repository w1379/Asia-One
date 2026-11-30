"""Commercial-district camera movements; coordinates use the South Bank metre survey.

view(take, u) returns eye, look-at and focal length in millimetres. u spans 0..1.
Run this file inside a reopened River Run stage to render the midpoint scouts.
"""
from pathlib import Path
import argparse
import sys


# Each camera passes an actual land-side threshold or surveyed street. Keeping
# end stations explicit makes adjustments to the dolly and eyeline independent.
MOVES = {
    'Market Lane': (
        (-63.0,-114.5,2.15),(-52.0,-114.15,2.55),
        (15,-107.5,12.8),(23,-107.8,15.2),26),
    'Research crossing': (
        (108,-118.5,12.9),(91.5,-117.7,16.7),
        (-28,-112,20.3),(-37,-113,27.4),30),
    'Tower court': (
        (33,-178,13.3),(35,-161,21.1),
        (46,-68,43),(48,-57,57),25),
    'Huiye avenue': (
        (-85.1,-42.65,2.2),(-72.4,-42.6,3.3),
        (4,-58,16.9),(13,-59,19.4),27),
    'Between office floors': (
        (22.5,-134.3,24.2),(31.0,-130.2,33.2),
        (82,-120.4,48),(94,-113.5,54),32),
}


def view(take,u):
    a,b,c,d,lens=MOVES[take]
    eye=tuple(x+(y-x)*u for x,y in zip(a,b))
    aim=tuple(x+(y-x)*u for x,y in zip(c,d))
    return eye,aim,lens


def scout():
    import bpy
    from mathutils import Matrix,Vector
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root/'production/v3'))
    from river_ward.common import point,basis
    from photography import activate
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--output',type=Path,default=root/'proofs/river_city_film/downtown')
    args.add_argument('--takes',nargs='+',choices=list(MOVES),default=list(MOVES))
    args.add_argument('--phase',type=float,default=.5)
    args.add_argument('--width',type=int,default=832)
    args.add_argument('--samples',type=int,default=16)
    opts=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene=bpy.context.scene
    scene.frame_set(406)
    for m in list(scene.timeline_markers):
        scene.timeline_markers.remove(m)
    cam=bpy.data.cameras.new('Tower blocks / scout')
    cam.sensor_fit='HORIZONTAL'
    cam.sensor_width=36
    cam.clip_start,cam.clip_end=.00008,120
    ob=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(ob)
    scene.camera=ob
    activate(scene)
    scene.render.use_motion_blur=False
    scene.render.use_sequencer=False
    scene.render.use_persistent_data=True
    scene.cycles.samples=opts.samples
    scene.cycles.adaptive_min_samples=4
    scene.render.resolution_x,scene.render.resolution_y=opts.width,round(opts.width*9/16)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_depth='8'
    scene.render.image_settings.color_mode='RGB'
    opts.output.mkdir(parents=True,exist_ok=True)
    for take in opts.takes:
        eye,aim,cam.lens=view(take,opts.phase)
        front=(point(*aim)-point(*eye)).normalized()
        up=basis(*eye).to_3x3()@Vector((0,0,1))
        right=front.cross(up).normalized()
        ob.matrix_world=Matrix((right,right.cross(front),-front)).transposed().to_4x4()
        ob.location=point(*eye)
        scene.render.filepath=str(opts.output/(take.lower().replace(' ','-')+'.png'))
        bpy.ops.render.render(write_still=True)
        print('SCOUT',take,'eye',eye,'aim',aim,'lens',cam.lens,flush=True)


if __name__=='__main__':
    scout()
