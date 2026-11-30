"""Five photographed movements along the navigable opening of Luting Bridge.

Survey positions are metres in the retained South Bank coordinate system.
The editable boat root is a rigid world transform; child meshes use kilometres.
"""
from math import atan2, cos, pi, radians, sin

import bpy
from mathutils import Matrix, Vector

from river_ward.common import basis, far, point, survey_matrix
from river_ward.panorama_quay import datum
from river_ward.water_surface import WATER_OBJECT
from river_ward.waterfront import bridge_z
from seakeeping import hull_pose, route


CUTS = (
    (1, 216, '01  |  Swift on the water', 34),
    (217, 366, '02  |  Harbour clock', 36),
    (367, 552, '03  |  Beneath the bowstring', 36),
    (553, 696, '04  |  The merchant quay', 30),
    (697, 900, '05  |  Last crossing', 40),
)


def time_at(frame):
    return (frame - 1) / 30


def freeze_dusk(scene):
    """Retain the inherited film's civil twilight, including animated visibility."""
    scene.frame_set(948)
    blocks = [bpy.data.objects, bpy.data.lights, bpy.data.cameras, bpy.data.node_groups,
              bpy.data.worlds, bpy.data.materials, bpy.data.meshes, bpy.data.shape_keys]
    for group in blocks:
        for block in group:
            for owner in (block, getattr(block, 'node_tree', None)):
                if owner and owner.animation_data:
                    owner.animation_data_clear()
    for marker in list(scene.timeline_markers):
        scene.timeline_markers.remove(marker)


def poses(frame1, frame2, stride=6):
    return sorted({frame1 - 1, *range(frame1, frame2 + 1, stride), frame2, frame2 + 1})


def transform_key(obj, position, orientation, frame):
    orientation.make_compatible(obj.rotation_quaternion)
    obj.location = position
    obj.rotation_quaternion = orientation
    obj.keyframe_insert(data_path='location', frame=frame, group='Survey motion')
    obj.keyframe_insert(data_path='rotation_quaternion', frame=frame, group='Survey motion')


def launch(scene, collection):
    water = scene.objects[WATER_OBJECT]
    craft = bpy.data.objects.new('Launch / running centre at waterline', None)
    collection.objects.link(craft)
    craft.empty_display_type = 'ARROWS'
    craft.empty_display_size = .006
    craft.rotation_mode = 'QUATERNION'
    wake = bpy.data.objects.new('Launch / wake waterline', None)
    collection.objects.link(wake)
    wake.empty_display_size = .003
    wake.rotation_mode = 'QUATERNION'
    # Uniform handles through the first and last shutter prevent the hull
    # from accelerating into an already running shot.
    for f in range(-2,904):
        t = time_at(f)
        x, y = route(t)
        z = datum(water, x, y)
        heading = atan2(.78+.44*cos(t*.2), -10.5)
        matrix = basis(x, y, z)
        bearing = Matrix.Rotation(heading, 3, 'Z')
        transform_key(wake, matrix.translation, (matrix.to_3x3() @ bearing).to_quaternion(), f)
        heave,pitch,roll=hull_pose(t)
        running = bearing @ Matrix.Rotation(-pitch,3,'Y') @ Matrix.Rotation(roll,3,'X')
        transform_key(craft, point(x,y,z+heave), (matrix.to_3x3() @ running).to_quaternion(), f)
    craft['Speed through water (m/s)'] = 10.5
    return craft


def bridgeside_traffic(scene):
    # All three retained vehicles carry their own wheels. Offset their initial positions
    # to keep them on the road between its two crossings for the entire take.
    for number, x, first_y, speed in [(19,42.2,24,6.35),(20,37.9,239,-6.85),(21,42.2,95,5.82)]:
        obj = scene.objects[f'Traffic / {number}']
        obj.rotation_mode = 'QUATERNION'
        for f in poses(1, 900, 15):
            y = first_y + speed*time_at(f)
            slope = (bridge_z(y+.5)-bridge_z(y-.5)) * (1 if speed>0 else -1)
            matrix = survey_matrix(x,y,bridge_z(y),pi/2 if speed>0 else -pi/2)
            matrix = matrix @ Matrix.Rotation(-atan2(slope,1),4,'Y')
            transform_key(obj, matrix.translation, matrix.to_quaternion(), f)


def composition(shot, t, u):
    x,y = route(t)
    z = -4.5
    if shot == 1:
        # Arc round the stern, with the horizon rising into the shot as the eye descends.
        a = radians(129 - 64*u)
        d = 17 + 12*u
        eye = (x+d*cos(a), y+d*sin(a), z+15.5-8*u)
        target = (x-4.1*u, y-2.7*u, z+1.05+3.1*u)
    elif shot == 2:
        # Look across the approaching launch into the historic south-bank clock and exchange.
        eye = (127-11*u, 208+2*u, 4.5+1.5*u)
        target = (94-23*u, 84-9*u, 11+1.5*u)
    elif shot == 3:
        eye = (x+14.8, y+35.5+2*u, z+3.6)
        target = (x+1.5, y-10, z+3.0+.85*u)
    elif shot == 4:
        # Glide west outside the commercial frontage, looking into the lanterns and arcades.
        q = -52-11*u
        eye = (q, far(q)+7.5, .92)
        target = (q-43, far(q-43)+20, 4.4)
    else:
        # West of the bridge, the camera rises as the launch recedes across the business district.
        eye = (-165+u, 270+20*u, 5+5*u)
        target = (2-12*u, 18, 16+4*u)
    return eye,target


def camera_movement(scene, collection, shot, first, last, title, focal):
    lens = bpy.data.cameras.new(title)
    lens.sensor_fit = 'HORIZONTAL'
    lens.sensor_width, lens.lens = 36, focal
    lens.clip_start, lens.clip_end = .00008, 100
    camera = bpy.data.objects.new(title, lens)
    camera.rotation_mode = 'QUATERNION'
    collection.objects.link(camera)
    for f in poses(first, last):
        u = (f-first) / (last-first)
        eye, aim = composition(shot, time_at(f), u)
        origin = point(*eye)
        forward = (point(*aim)-origin).normalized()
        up = basis(*eye).to_3x3() @ Vector((0,0,1))
        right = forward.cross(up).normalized()
        orientation = Matrix((right, right.cross(forward), -forward)).transposed().to_quaternion()
        transform_key(camera, origin, orientation, f)
    scene.timeline_markers.new(title,frame=first).camera = camera
    return camera


def build(scene):
    freeze_dusk(scene)
    collection = bpy.data.collections.new('River film / cameras and navigation')
    scene.collection.children.link(collection)
    rig = launch(scene, collection)
    bridgeside_traffic(scene)
    from quay_walkers import stage
    stage(collection)
    cameras = [camera_movement(scene,collection,shot,*cut) for shot,cut in enumerate(CUTS,1)]
    scene.frame_start, scene.frame_end = 1,900
    scene.frame_set(1)
    scene.camera = cameras[0]
    return rig
