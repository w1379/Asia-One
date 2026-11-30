"""Alternate 216-frame opening takes. Apply to the assembled River Run set."""
from math import cos, pi, sin

import bpy
from mathutils import Matrix, Vector
from river_ward.common import basis, near, point
from cinematography import composition, poses, route, time_at, transform_key


def view(take,t,u):
    x,y = route(t)
    if take == 'waterline':
        # From the waterjet quarter the polished window band catches the quay.
        # Bow, tiered exchange and inhabited cylinder share the opening shot.
        arc = sin(u*pi/2)
        eye = (x+10+5*arc, y+18+11*arc, -4.5+2.7+3.5*u)
        aim = (x-1.3+2.6*u, y-2.4-4*u, -4.5+4.85+1.10*u)
        return eye,aim,25.5
    if take == 'east_pier':
        # Look out from beneath the new zinc canopy. The street and its waiting
        # passengers slip past, then the crane clears the parapet and picks up
        # the moving boat against the actual opposite embankment.
        quay = near(159.2)-8.5
        eye = (159.6-1.08*t, quay-5+3.95*t, 1.74+3.6*u)
        aim = (x-4.4, y+5, 5.4+1.3*u)
        return eye,aim,28
    if take == 'orbit':
        eye,aim = composition(1,t,u)
        return eye,aim,34
    raise ValueError(take)


def apply(scene,take='waterline'):
    marker=next(marker for marker in scene.timeline_markers if marker.frame==1 and marker.camera)
    cam=marker.camera
    cam.animation_data_clear()
    for f in poses(1,216,3):
        eye,aim,focal = view(take,time_at(f),(f-1)/215)
        origin=point(*eye)
        forward=(point(*aim)-origin).normalized()
        right=forward.cross(basis(*eye).to_3x3()@Vector((0,0,1))).normalized()
        orientation=Matrix((right,right.cross(forward),-forward)).transposed().to_quaternion()
        transform_key(cam,origin,orientation,f)
    cam.data.lens=focal
    scene['Opening take']=take
    scene.frame_set(1)
    return cam
