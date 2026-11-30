"""Render the same perspective and tangent-space positions as the surface checks."""
from math import radians, atan, tan
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'production/v3'))
from river_ward.common import basis
from photography import activate

scene=bpy.context.scene
activate(scene)
base=basis(0,0,0)
out=ROOT/'proofs/v3/river_walk/repair'
out.mkdir(parents=True,exist_ok=True)
# World coordinates shared with check_surfaces, in metres and WebGL Y-up.
poses={'crossing':((32.1,4.16,-69),(33,11,-290)),
       'car':((34,4.55,-74),(42.2,3.6,-72.9)),
       'frontage':((-99,1.87,42),(-91,13,77))}
camera=bpy.data.cameras.new('Walk validation camera')
eye=bpy.data.objects.new(camera.name,camera)
scene.collection.objects.link(eye)
scene.camera=eye
camera.clip_start=.000065
camera.clip_end=130
camera.sensor_fit='HORIZONTAL'
camera.angle=2*atan(tan(radians(66)/2)*1720/720)
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=1720,720,100
scene.render.use_multiview=scene.render.use_motion_blur=scene.render.use_compositing=False
scene.render.image_settings.media_type='IMAGE'
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=93
scene.cycles.samples,scene.cycles.adaptive_min_samples=16,4
def world(p):
    return base@(Vector((p[0],-p[2],p[1]))*.001)
for name,(pos,target) in poses.items():
    front=(world(target)-world(pos)).normalized()
    up=base.to_3x3()@Vector((0,0,1))
    right=front.cross(up).normalized()
    eye.matrix_world=Matrix((right,right.cross(front),-front)).transposed().to_4x4()
    eye.location=world(pos)
    scene.render.filepath=str(out/(name+'-cycles.jpg'))
    bpy.ops.render.render(write_still=True)
