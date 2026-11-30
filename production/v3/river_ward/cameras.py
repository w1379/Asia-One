"""Perspective studies of street-to-river continuity, all in the same set."""
import bpy
from mathutils import Matrix, Vector
from river_ward.common import basis, far, near, point, section


VIEWS = {
    '01 Market Street': ((-60,-114,1.53), (13,-101,7.9), 23),
    '02 Exchange Avenue': ((-85.5,-41.45,1.66), (-1,-54.5,12.5), 25),
    '03 Embankment': ((-115,near(-115)-8,1.97), (35,56,13), 23),
    '04 Across the narrows': ((-52,far(-52)+8,.32), (2,-48,49), 34),
    '05 Bridge approach': ((31.8,94,4.47), (0,-51,21), 26),
    '06 Urban plan': ((197,260,235), (-9,-44,7), 38),
    '07 Trading floor': ((-25.1,-94.5,1.68), (0,-84,3.18), 29),
    '08 Bridge and business district': ((158,400,138),(-8,-31,59),31),
    '09 Bridge profile': ((105,far(105)+8,.32),(-18,15,63),29),
}

# At the old park entrance, the quay arcades and clock tower open onto the skyline.
TWILIGHT_08 = ((-165.5, 31.8, 1.87951), (-41, -34, 37), 28)


def place(obj, view):
    eye, target, lens = view
    front = (point(*target)-point(*eye)).normalized()
    vertical = basis(*eye).to_3x3() @ Vector((0,0,1))
    right = front.cross(vertical).normalized()
    obj.matrix_world = Matrix((right,right.cross(front),-front)).transposed().to_4x4()
    obj.location = point(*eye)
    obj.data.lens = lens


def make(scene):
    section('街区透视 / Survey cameras')
    for marker in scene.timeline_markers:
        marker.camera = None
    for name,view in VIEWS.items():
        d = bpy.data.cameras.new(name)
        d.clip_start, d.clip_end = .00008, 130
        obj = bpy.data.objects.new('South Bank / '+name,d)
        section().objects.link(obj)
        place(obj, view)
    scene.camera = bpy.data.objects['South Bank / 01 Market Street']


def configure(scene):
    from photography import activate, setup
    setup(scene)
    scene.frame_set(360)
    for c in scene.collection.children:
        if not c.name.startswith('07  |'):
            c.hide_render = c.get('shot_family') == 'EXTERIOR'
    scene.render.use_motion_blur = False
    scene.render.use_multiview = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.resolution_x,scene.render.resolution_y = 2048,1280
    scene.render.image_settings.color_depth = '8'
    scene.cycles.samples = 80
    activate(scene)
    scene.cycles.adaptive_min_samples = 16
    scene.render.filepath = '//../proofs/v3/river_ward/'
    make(scene)


def lighting():
    # Large local reflecting panels model diffuse cylinder daylight at street level.
    # Only their illumination is visible. The inherited fusion suns remain in the sky.
    section('街区照明 / Reflected daylight')
    for name,loc,target,power,size,color in [
        ('Reservoir daylight',(-175,225,315),(-4,-50,0),2.10,123,(1,.864,.71)),
        ('Clerestory skylight',(110,-4,225),(-30,-90,0),.62,193,(.72,.84,1)),
    ]:
        d=bpy.data.lights.new(name,'AREA')
        d.energy=power
        d.shape='DISK'
        d.size=size/1000
        d.color=color
        o=bpy.data.objects.new(name,d)
        section().objects.link(o)
        o.location=point(*loc)
        o.rotation_euler=(point(*target)-o.location).to_track_quat('-Z','Y').to_euler()
        o.visible_volume_scatter=False
