"""Two customers for the Market Street and indoor trading-floor takes."""
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"v3"))
from river_ward.common import basis, point, survey_matrix


# Paths run through the public aisles; the second ends at the front of bay seven.
# The source speed corresponds to the travel used to build the copied stride.
CAST = (
    ("Market Street / returning shopper", "market_street", 376, 465,
     (-40.35,-112.45), (-43.56,-112.05), "Trading office / green", 1.02, .82, .35, 1.015),
    ("Covered market / at the vegetable counter", "market_counter", 466, 552,
     (-14.97,-90.12), (-16.06,-87.65), "Library pair / brick coat", 1.13, .83, 2.20, .985),
)


def path(cast, frame):
    name,take,first,last,start,end,source,source_speed,frequency,phase,scale=cast
    t=min(max((frame-first)/30,0),(last-first)/30)
    duration=(last-first)/30
    # Enter the cut already walking. At the counter the last 0.56 s are spent
    # looking down at the display, after 0.62 s of braking.
    velocity=1.
    distance=t
    travel_time=duration
    if take=="market_counter":
        brake=.62
        cruise=duration-.56-brake
        q=min(max((t-cruise)/brake,0),1)
        velocity=1.-q
        distance=min(t,cruise)+brake*(q-.5*q*q)
        travel_time=cruise+.5*brake
    dx,dy=end[0]-start[0],end[1]-start[1]
    fraction=distance/travel_time
    theta=tau*frequency*distance+phase
    return ((start[0]+dx*fraction,start[1]+dy*fraction),atan2(dy,dx),theta,
            velocity,hypot(dx,dy)/travel_time)


def ground(scene,graph,x,y):
    upward=basis(x,y,0).to_3x3()@Vector((0,0,1))
    hit,location,normal,face,obj,matrix=scene.ray_cast(graph,point(x,y,.34),-upward,distance=.00095)
    if not hit or normal.dot(upward)<.85:
        raise ValueError(f"Missing walking surface at {(x,y)}")
    return 1000*(location-point(x,y,0)).dot(upward)


def apply(scene):
    """Create both J-cast customers on this independent edit. Return their objects."""
    group=bpy.data.collections.get("City film / market customers")
    if group and group.name in scene.collection.children:
        return list(group.objects)
    group=bpy.data.collections.new("City film / market customers")
    scene.collection.children.link(group)
    graph=bpy.context.evaluated_depsgraph_get()
    actors=[]
    for cast in CAST:
        name,take,first,last,start,end,source,source_speed,frequency,phase,scale=cast
        # Copy the fitted clothes and the existing articulated stride as a unit.
        source_mesh=bpy.data.meshes["Quayside gait / "+source]
        mesh=source_mesh.copy()
        mesh.name="South market gait / "+name
        if mesh.shape_keys==source_mesh.shape_keys:
            raise RuntimeError("Market actors must own independent shape keys")
        mesh.shape_keys.animation_data_clear()
        obj=bpy.data.objects.new(name,mesh)
        obj["City film customer"]=take
        obj.rotation_mode="QUATERNION"
        obj.scale=(scale*.001,)*3
        keys=mesh.shape_keys.key_blocks
        stance=keys[0]
        coords=np.empty(len(stance.data)*3,dtype=np.float32)
        stance.data.foreach_get("co",coords)
        coords=coords.reshape((-1,3))
        sole=float(coords[:,2].min())*scale
        lean=None
        if take=="market_counter":
            lean=obj.shape_key_add(name="Looking down at the produce",from_mix=False)
            xyz=coords.copy()
            weight=np.clip((xyz[:,2]-.90)/.59,0,1)**2
            xyz[:,0]+=.057*weight
            xyz[:,2]-=.016*weight
            lean.data.foreach_set("co",xyz.ravel())
        samples=sorted({first-1,last+1,*range(first,last+1,2),last})
        for f in samples:
            (x,y),heading,theta,velocity,cruise=path(cast,f)
            z=ground(scene,graph,x,y)-sole+.003
            actor_basis=survey_matrix(x,y,z,heading)
            obj.location=actor_basis.translation
            obj.rotation_quaternion=actor_basis.to_quaternion()
            obj.keyframe_insert(data_path="location",frame=f)
            obj.keyframe_insert(data_path="rotation_quaternion",frame=f)
            for key,value in ((keys["Contralateral stride"],sin(theta)*velocity*cruise/source_speed),
                              (keys["Swing clearance left"],max(0,cos(theta))**1.6*velocity),
                              (keys["Swing clearance right"],max(0,-cos(theta))**1.6*velocity)):
                key.value=value
                key.keyframe_insert(data_path="value",frame=f)
            if lean is not None:
                lean.value=(1-velocity)**2
                lean.keyframe_insert(data_path="value",frame=f)
        # Link after the floor samples so the new feet cannot intercept the rays.
        group.objects.link(obj)
        actors.append(obj)
    return actors
