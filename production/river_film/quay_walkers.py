"""Articulate the retained municipal cast for the short dolly along the bank."""
from math import atan2, cos, pi, sin, tau

import bpy
import numpy as np

from river_ward.common import far, survey_matrix
from river_ward.panorama_quay import datum


def walk_cycle(obj, speed, phase, frequency):
    # Recover a neutral pose from the originally posed, tailored garment mesh.
    # Influence goes to zero at the hips and shoulders to keep all seams closed.
    mesh = obj.data
    xyz = np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',xyz)
    xyz = xyz.reshape((-1,3))
    _,side,z = xyz.T
    left = np.where(side>=0,1,-1)
    legs = np.clip((.87-z)/.72,0,1)**1.2
    arms = np.clip((1.385-z)/.48,0,1) * np.clip((abs(side)-.142)/.049,0,1) * (z>.86)
    variant = int(mesh['Original walk variant'])
    posed = .169*(-1 if variant%2 else 1)
    rest = xyz.copy()
    rest[:,0] += left*posed*(legs-.81*arms)
    mesh.vertices.foreach_set('co',rest.ravel())
    obj.shape_key_add(name='Tailored neutral')
    travel = speed/(tau*frequency)*1.26
    stride = obj.shape_key_add(name='Contralateral stride')
    coords = rest.copy()
    coords[:,0] += left*travel*(legs-.63*arms)
    stride.data.foreach_set('co',coords.ravel())
    stride.slider_min = -1
    for direction in (-1,1):
        key = obj.shape_key_add(name='Swing clearance '+ ('left' if direction==1 else 'right'))
        coords = rest.copy()
        swing = (left==direction)*legs
        coords[:,2] += .094*swing
        coords[:,0] -= .065*swing**2
        key.data.foreach_set('co',coords.ravel())
    for f in range(543,708,3):
        theta = tau * frequency * ((f-553)/30) + phase
        for key,value in zip(mesh.shape_keys.key_blocks[1:],
                             (sin(theta),max(0,cos(theta))**1.6,max(0,-cos(theta))**1.6)):
            key.value = value
            key.keyframe_insert(data_path='value',frame=f)


def stage(collection):
    historic_paving = next(o for o in bpy.context.scene.objects if o.name.startswith('Luyin / contoured reservoir'))
    available = sorted((m for m in bpy.data.meshes if m.name.startswith('Exchange residents / walk ')),
                       key=lambda m: m.name)
    # Two pairs and a third companion take opposing footways. The camera's
    # carriage occupies its own waterward strip at +7.5 m. Tree grates sit at
    # +16.25 m. These walking lines avoid both the grates and the tide table.
    groups = [
        ('Library pair / brick coat', -67.8,12.5,-1.13,1,.79,1.7,1.02),
        ('Library pair / pale coat', -66.9,11.4,-1.13,3,.84,-.5,.97),
        ('Trading office / green', -81.3,19.1,1.02,5,.85,2.1,1.01),
        ('Trading office / wine', -82.0,20.3,1.02,4,.77,.4,.95),
        ('Trading office / jacket', -82.5,18.0,1.02,8,.81,-1.0,1.04),
    ]
    for name,x0,offset,velocity,variant,frequency,phase,scale in groups:
        original = available[variant%len(available)]
        mesh = original.copy()
        mesh['Original walk variant'] = int(original.name.rsplit(' ',1)[1])
        mesh.name = 'Quayside gait / '+name
        obj = bpy.data.objects.new(name,mesh)
        collection.objects.link(obj)
        walk_cycle(obj,abs(velocity),phase,frequency)
        obj.rotation_mode = 'QUATERNION'
        for frame in range(543,708,3):
            t = (frame-553)/30
            x = x0+t*velocity
            tangent = atan2(far(x+.5)-far(x-.5),1)
            y = far(x)+offset
            z = datum(historic_paving,x,y) if offset<12.81 else -1.326
            matrix = survey_matrix(x,y,z,tangent+(pi if velocity<0 else 0))
            obj.location = matrix.translation
            obj.rotation_quaternion = matrix.to_quaternion()
            obj.scale = (.001*scale,)*3
            obj.keyframe_insert(data_path='location',frame=frame)
            obj.keyframe_insert(data_path='rotation_quaternion',frame=frame)
