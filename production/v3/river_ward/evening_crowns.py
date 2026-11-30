"""Roof-mounted projectors for the open wind frame and the stepped navigation beacon."""
from math import radians

import bpy
from mathutils import Vector

from river_ward.architecture import LOTS, TOWERS
from river_ward.common import Batch, mat, point, section


def roof_geometry(name):
    lot = next(lot for lot in LOTS if lot.name == name)
    x, y, width, depth, floors, _, _ = TOWERS[name]
    inset = min(2.2, width*.085)
    podium = 4.95 + lot.levels*3.67 + .12
    return x, y, width-2*inset, depth-2*inset, podium + floors*3.94 + 2.35


def bracket_height(tower, x, y, expected):
    """Find the metal coping or tier cap on the tower itself, even on the curved drum."""
    origin = point(x, y, expected+.22)
    end = point(x, y, expected-.25)
    inv = tower.matrix_world.inverted()
    a, b = inv @ origin, inv @ end
    ok, hit, normal, _ = tower.ray_cast(a, (b-a).normalized(), distance=(b-a).length)
    if not ok or (tower.matrix_world.to_3x3() @ normal).normalized().dot((origin-end).normalized()) < .93:
        raise ValueError(f'No upward support on {tower.name} at {(x,y,expected)}')
    h = expected+.22 - (tower.matrix_world@hit-origin).length*1000
    if abs(h-expected) > .075:
        raise ValueError(f'Wrong mounting face on {tower.name} at {(x,y,h)}')
    return h


def mount(b, tower, tag, foot, target, power, cone, colour, finishes):
    x, y, expected = foot
    z = bracket_height(tower, x, y, expected)
    lens = Vector((x, y, z+.36))
    aim = (Vector(target)-lens).normalized()
    housing, yoke, glass = finishes
    b.box((x,y,z+.019), (.33,.29,.042), yoke)
    pivot = lens-aim*.151
    b.beam((x,y,z+.038),pivot,.047,yoke,10)
    b.beam(lens-aim*.282,lens-aim*.013,.120,housing,16)
    b.beam(lens-aim*.014,lens,.099,glass,16)
    # Place the shadow origin outside the lens and keep it well inside the housing diameter.
    start = point(*(lens+aim*.036))
    data = bpy.data.lights.new(tag, 'SPOT')
    data.color, data.energy = colour, power*.000001
    data.spot_size, data.spot_blend = radians(cone), .74
    data.shadow_soft_size = .000028
    ob = bpy.data.objects.new(tag, data)
    section().objects.link(ob)
    ob.location = start
    ob.rotation_euler = (point(*target)-start).to_track_quat('-Z','Y').to_euler()
    ob.visible_volume_scatter = False


def eastbank(b, finishes):
    tower = bpy.data.objects['Eastbank Centre / tower']
    x, y, w, d, z = roof_geometry('Eastbank Centre')
    # Four independent narrow floods sit on the north and south perimeter cap.
    # Their beams run up the real sloping ribs, then clear the open-air plant.
    for a, side, fraction, power in ((-1,1,.73,12500), (1,1,.73,32500),
                                     (-1,-1,.72,5900), (1,-1,.72,10300)):
        low = Vector((x+a*w*.43, y+side*d*.43, z+.12))
        high = Vector((x+a*w*.32, y+side*d*.34, z+17.5+a*5.8+side*2.6))
        target = low.lerp(high,fraction)
        foot = (x+a*(w*.31), y+side*(d*.5+.36), z+1.71)
        mount(b,tower,f'Eastbank wind frame / {a:+d} {side:+d}',foot,target,
              power,34,(.79,.89,1.),finishes)
    # The transverse washer reaches the high brass joint across the ventilated crown.
    mount(b,tower,'Eastbank wind frame / cross brace',
          (x+w*.5+.36,y+d*.13,z+1.71),(x-w*.22,y+d*.34,z+16.3),
          13600,32,(.93,.86,.69),finishes)


def exchange(b, finishes):
    tower = bpy.data.objects['Navigation Exchange / tower']
    x, y, w, d, z = roof_geometry('Navigation Exchange')
    # A source at the outer parapet can reach the green third tier over the
    # projecting ledges. Two small lights on the highest tier skim the beacon staff.
    positions = (
        ((-.22*w, d*.5+.36,1.71), (-.034*w,.194*d,9.45), 7800,41),
        (( w*.5+.36,.16*d,1.71), (.190*w,.042*d,9.75), 4600,39),
        (( .063*w, .166*d,10.4), ( .023*w,.124*d,12.77), 490,56),
        (( .083*w, .097*d,13.0), (.36,1.43,14.62), 420,50),
        ((-.088*w, .079*d,13.0), (-.10,.34,16.60), 720,32),
    )
    for i, (source, target, power, cone) in enumerate(positions, 1):
        foot = (x+source[0],y+source[1],z+source[2])
        aim = (x+target[0],y+target[1],z+target[2])
        mount(b,tower,f'Exchange beacon ledge / {i:02}',foot,aim,power,cone,
              (1.,.72,.45),finishes)


def apply_evening_crowns():
    collection = section('塔冠维护照明 / Landmark roof lighting')
    if collection.get('installed projectors'):
        return
    finishes = (bpy.data.materials['South Bank / RW architecture / ink'],
                bpy.data.materials['South Bank / RW architecture / steel'],
                mat('Crown projector lens', (.44,.48,.41), .22, .22))
    for label, install in (('Eastbank',eastbank),('Navigation Exchange',exchange)):
        b = Batch()
        install(b,finishes)
        b.finish(label+' / roof-mounted projector housings')
    collection['installed projectors'] = sum(o.type=='LIGHT' for o in collection.objects)
