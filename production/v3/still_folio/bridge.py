"""New still camera on the physical Liangtan bridge. Survey coordinates in metres."""
import math

import bpy
from mathutils import Matrix, Vector


def route(x):
    x=x*.001
    return 1000*(15.6-.24*x+.43*math.sin(.63*x+1.9)+.17*math.sin(1.15*x-1.9))

def point(x,offset,h):
    angle=(route(x)+offset)/4000
    r=4-h/1000
    return Vector((x/1000,r*math.cos(angle),r*math.sin(angle)))

def piling(scene):
    plate = 'piling'
    eye = (7570,-19,4.4)
    target = (7664,-6,38)
    fl, frame = 29, 740
    scene.frame_set(frame)
    for col in scene.collection.children:
        if not col.name.startswith('07  |'):
            col.hide_render=col.get('shot_family')=='EXTERIOR'
    camdata=bpy.data.cameras.new('Liangtan portrait / '+plate)
    camdata.lens=fl
    camdata.clip_start=.00012
    camdata.clip_end=140
    camdata.sensor_fit='VERTICAL'
    camdata.sensor_height=36
    obj=bpy.data.objects.new(camdata.name,camdata)
    scene.collection.objects.link(obj)
    eye=point(*eye)
    forward=(point(*target)-eye).normalized()
    up=Vector((0,-eye.y,-eye.z)).normalized()
    right=forward.cross(up).normalized()
    basis=Matrix((right,right.cross(forward),-forward)).transposed().to_4x4()
    basis.translation=eye
    obj.matrix_world=basis
    scene.camera=obj
    # Blender reapplies bound cameras when it evaluates a frame for rendering.
    marker=max((m for m in scene.timeline_markers if m.frame<=frame and m.camera),key=lambda m:m.frame)
    marker.camera=obj
    return obj
