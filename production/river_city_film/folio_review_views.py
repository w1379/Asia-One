"""Small lateral movements about the four original South Bank folio cameras."""
from functools import lru_cache
from math import atan2, hypot, pi, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

V3=Path(__file__).resolve().parents[1]/'v3'
sys.path[:0]=[str(V3/'still_folio'),str(V3)]
from quay_edition import camera_for
from river_ward.common import HEIGHT, S0, X0

PRINTS = {
    'park':('park_entry', 2048/1280, 4.0),
    'market':('market_evening', 2048/1366, 3.4),
    'towers':('skybridge', 1536/2048, 2.0),
    'dusk':('luting_arch', 2048/1280, 2.6),
}


def survey(p):
    delta=(atan2(p.z,p.y)-S0/4+pi)%tau-pi
    return ((p.x-X0)*1000,4000*delta,(4-hypot(p.y,p.z))*1000-HEIGHT)


@lru_cache(maxsize=None)
def original(name):
    slug,aspect,travel=PRINTS[name]
    cam=camera_for(bpy.context.scene,slug)
    bpy.context.view_layer.update()
    matrix=cam.matrix_world.copy()
    eye=matrix.translation.copy()
    forward=matrix.to_quaternion()@Vector((0,0,-1))
    right=matrix.to_quaternion()@Vector((1,0,0))
    # Retain the vertical field of the original plate in a horizontal gate.
    # The portrait towers particularly need the headroom above the footbridge.
    lens=cam.data.lens*36/cam.data.sensor_width*aspect/(16/9)
    return eye,forward,right,lens,travel


def view(name,u):
    eye,forward,right,lens,travel=original(name)
    delta=(u-.5)*travel/1000
    # A partial pan keeps the point of interest in place while closer trees,
    # shop pillars and bridge rails reveal that these are moving cameras.
    interest_distance={'park':.095,'market':.062,'towers':.042,'dusk':.260}[name]
    origin=eye+right*delta+forward*(delta*.25)
    aim=eye+forward*interest_distance+right*(delta*.26)
    return survey(origin),survey(aim),lens
