"""Views made aloft within the cylinder. Eye and target coordinates are kilometres."""
from math import radians

import bpy
from mathutils import Vector, Quaternion

# Eye, target, focal length (mm), optical roll (degrees), gate (pixels), frame.
SHOTS = {
 'works': ((12.09,-.286,-.145),(12.5,-.110,-.077),46,-8,(3840,2560),1260),
 'crosswind': ((7.8,-2.68,-1.65),(17.5,.85,-.95),23,-14,(4320,2160),1230),
}


def pose(scene, key):
    eye, target, lens, roll, (w,h), time = SHOTS[key]
    scene.frame_set(time)
    for m in list(scene.timeline_markers):
        if m.camera: scene.timeline_markers.remove(m)
    for coll in scene.collection.children:
        if not coll.name.startswith('07  |'):
            coll.hide_render = coll.get('shot_family') == 'EXTERIOR'
    cam_data = bpy.data.cameras.new(key)
    cam_data.lens = lens
    cam_data.sensor_width = 36
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.clip_start=.00008
    cam_data.clip_end=160
    cam = bpy.data.objects.new(key,cam_data)
    scene.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=((Vector(target)-Vector(eye)).to_track_quat('-Z','Y') @ Quaternion((0,0,1),radians(roll))).to_euler()
    scene.camera=cam
    scene.render.resolution_x,scene.render.resolution_y=w,h
    return cam
