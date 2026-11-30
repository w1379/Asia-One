"""Occupied rooms and door lanterns behind the actual glazing along Luyin's historic quay."""
from math import cos, pi
from random import Random

import bpy
from mathutils import Matrix

from river_ward.architecture import LOTS, rectangle, ring
from river_ward.common import Batch, mat, point, section


# The real dividing walls occur every two bays. Each tuple opens one contiguous
# two-bay room, counting from the left of the facade as seen from outside.
# Other rooms keep their original furniture, blinds and ambient window reflections.
TENANCIES = {
    'Tidal Studios': {
        2: ((0, 2), (0, 8), (0, 10), (1, 4), (1, 6), (2, 2), (2, 10)),
        3: ((0, 2), (1, 4), (2, 2)),
    },
    'Harbour Clock House': {
        2: ((0, 2), (1, 0), (2, 2)), 3: ((0, 2), (1, 4)),
    },
    'Tide Exchange': {
        2: ((0, 2), (0, 4), (1, 6), (2, 0), (2, 2), (3, 4)),
        3: ((0, 4), (1, 2), (3, 4)),
    },
    'River Reading Rooms': {
        2: ((0, 2), (0, 4), (0, 6), (1, 0), (1, 4)), 3: ((0, 2), (1, 4)),
    },
}

# Diffuser, woodwork, and colour temperature differ with the use of the room.
LIGHT_COLOURS = {
    'Tidal Studios': (.91, .86, .73),
    'Harbour Clock House': (1., .73, .49),
    'Tide Exchange': (.91, .82, .68),
    'River Reading Rooms': (1., .76, .49),
}
SECTION = '岸上夜间室内 / Quay evening interiors'


def finish_palette():
    names = ('wood', 'green', 'brass', 'steel', 'ink', 'paper', 'rose', 'blue', 'sill')
    p = {key: bpy.data.materials['South Bank / RW architecture / '+key] for key in names}
    p['opal'] = mat('Quay workrooms / lit opal diffuser', (1, .87, .63), .46, emission=2.1)
    p['linen'] = mat('Quay workrooms / undyed linen', (.57, .49, .37), .91, grain=.035)
    return p


def area(name, wall, source, target, watts, width, depth, colour):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'RECTANGLE'
    data.size, data.size_y = width * .001, depth * .001
    data.color, data.energy = colour, watts * .000001
    ob = bpy.data.objects.new(name, data)
    section().objects.link(ob)
    ob.location = point(*wall.at(*source))
    back = (ob.location-point(*wall.at(*target))).normalized()
    u, v, h = source
    along = point(*wall.at(u+1, v, h))-ob.location
    lateral = (along-back*along.dot(back)).normalized()
    # The long emitting aperture follows the suspension rail on each elevation.
    ob.rotation_euler = Matrix((lateral, back.cross(lateral), back)).transposed().to_euler()
    ob.visible_volume_scatter = False


def curtain(w, u, z, width, p):
    """A drawn-back linen curtain occupies the side of one window reveal."""
    rail = z + 3.46
    w.rod((u-width*.50, -.34, rail), (u+width*.50, -.34, rail), .023, p['brass'])
    for i in range(16):
        def fold(t, h):
            return w.at(u + width*(t-.5), -.35+.073*cos(8*pi*t), h)
        a, b = i/16, (i+1)/16
        w.b.face((fold(a, rail-.03), fold(b, rail-.03),
                  fold(b, z+.72), fold(a, z+.72)), p['linen'])


def shelves(w, u, z, width, p, rng):
    """Books and bound drawing folios sit between the 2.4 m core and original desks."""
    v = -2.15
    for end in (-1, 1):
        w.box(u+end*width*.5, v, z+1.24, .055, .34, 2.16, p['wood'])
    for row in range(4):
        bottom = z+.24+row*.54
        w.box(u, v, bottom, width, .34, .038, p['wood'])
        cursor = -width*.45
        stop = width*rng.uniform(.12, .44)
        while cursor < stop:
            thick = rng.uniform(.035, .117)
            high = rng.uniform(.235, .43)
            depth = rng.uniform(.19, .28)
            w.box(u+cursor+thick*.5, v-.12+depth*.5, bottom+.022+high*.5,
                  thick, depth, high, rng.choice((p['rose'], p['paper'], p['sill'], p['green'], p['ink'])))
            cursor += thick + rng.uniform(.002, .012)


def port_drawing(w, u, z, width, p, rng):
    """A glazed, matted architectural elevation pinned above the studio workbench."""
    h = width*.55
    w.box(u, -2.337, z, width, .065, h, p['wood'])
    w.box(u, -2.296, z, width-.076, .024, h-.076, p['paper'])
    w.box(u, -2.279, z, width*.76, .014, h*.58, p['blue'])
    for i in range(13):
        x = u+(i-6)*width*.050
        hh = h*(.13+.32*(1-(abs(i-6)/6)**2))
        w.box(x, -2.268, z-h*.13+hh*.5, .008 if i%4 else .016, .009, hh, p['paper'])
    for i in range(3):
        w.box(u, -2.267, z+h*(i*.06-.11), width*(.63-rng.uniform(0,.08)),
              .009, .010, p['paper'])


def studio_easel(w, u, z, p, formatted):
    """Turn a timber easel across the near reveal; the original workbench lies behind it."""
    for du in (-.33, .33):
        w.rod((u+du, -.43, z+.11), (u+du*.21, -.64, z+1.95), .025, p['wood'])
    w.rod((u+.10, -.95, z+.11), (u, -.65, z+1.82), .026, p['wood'])

    def paper(x, h, offset=.0):
        return w.at(u+x, -.49-.27*x-.085*(h-1)+offset, z+h)

    def patch(x, y, width, height, offset, material):
        w.b.face((paper(x,y,offset), paper(x+width,y,offset),
                  paper(x+width,y+height,offset), paper(x,y+height,offset)), material)

    patch(-.41,.96,.82,.87,0,p['wood'])
    patch(-.373,.99,.746,.82,.004,p['paper'])
    if formatted:
        patch(-.305,1.23,.61,.45,.008,p['blue'])
        for i in range(8):
            patch(-.25+i*.067,1.28,.012,.10+.15*(1-abs(i-3.5)/4),.012,p['paper'])
    else:
        patch(-.304,1.32,.59,.032,.008,p['rose'])
        patch(-.28,1.38,.42,.19,.008,p['green'])
    w.rod(paper(-.45,.95,.011), paper(.45,.95,.011), .029, p['wood'])


def desk_lamp(w, u, z, p, name):
    """A jointed brass reading lamp stands on the existing 83 cm writing table."""
    v, base = -1.30, z+.875
    w.rod((u, v, base), (u, v, base+.032), .123, p['brass'], 16)
    w.rod((u, v, base+.024), (u, v, base+.32), .019, p['brass'])
    w.rod((u, v, base+.32), (u-.16, v+.07, base+.53), .017, p['brass'])
    cu = u-.24
    w.box(cu, v+.084, base+.54, .41, .19, .081, p['green'])
    w.box(cu, v+.084, base+.494, .36, .15, .013, p['opal'])
    area(name+' / desk', w, (cu, v+.084, base+.484), (cu+.13, v-.02, base),
         8.0, .35, .14, (1., .66, .36))


def workroom(w, lot, floor, bay, pitch, count, p, rng):
    ground = 4.38 if lot.style == 'loft' else 4.95
    z = ground+3.67*floor
    center = -w.span*.5+(bay+1)*pitch
    name = f'Quay room / {lot.name} · {floor+1} · {round(w.nx)}{round(w.ny)} · {bay}'
    colour = LIGHT_COLOURS[lot.name]
    # The sculpted suspension fixture hangs from the existing slab in the
    # real room. Its direct and upward apertures throw separate pools of light.
    u = center+rng.uniform(-.22, .22)*pitch
    length = min(2.63, pitch*.74)
    v, h = -.98, z+3.12
    for off in (-.37, .37):
        w.rod((u+off*length, v, h+.035), (u+off*length, v, z+3.58), .008, p['steel'])
    w.box(u, v, h, length, .15, .060, p['brass' if lot.style=='civic' else 'steel'])
    w.box(u, v, h-.035, length-.05, .122, .014, p['opal'])
    watts = rng.uniform(36, 72) if lot.style=='loft' else rng.uniform(30, 58)
    area(name+' / worklight', w, (u,v,h-.047), (u+.11,-2.18,z+1.16),
         watts, length-.09, .15, colour)
    # A diffuse indirect aperture fills the white ceiling and the side of the
    # reveal only inside the occupied room; the surrounding bays keep their depth.
    area(name+' / ceiling return', w, (u,v,h+.041), (u,-1.41,z+3.56),
         watts*.62, length-.10, .11, colour)
    interior = [j for j in (bay, bay+1) if 0 < j < count-1]
    if not interior:
        return
    j = interior[0 if floor%2 else -1]
    cu = -w.span*.5+(j+.5)*pitch
    if lot.name == 'River Reading Rooms':
        shelves(w, cu, z, min(2.45, pitch*.61), p, rng)
    else:
        port_drawing(w, cu, z+2.05, min(1.85, pitch*.53), p, rng)
    if lot.name == 'Tidal Studios' and (floor+bay//2)%3 != 0:
        studio_easel(w, cu+pitch*.19, z, p, (floor+bay)%3 == 1)
    if lot.style == 'civic' and (floor+bay//2)%2 == 0:
        desk_lamp(w, cu+pitch*.18, z, p, name)
    if (floor+bay//2)%3 == 1:
        curtain(w, cu+pitch*.30, z, min(.747, pitch*.21), p)


def entry_lanterns(w, lot, p):
    ground = 4.38 if lot.style == 'loft' else 4.95
    count = max(3, round(w.span/5.6))
    pitch = w.span/count
    # One pendulum for a gate, not an uplight on every stone pier.
    chosen = (count//2,) if count < 6 else (1, count-2)
    for j in chosen:
        u, v = -w.span*.5+(j+.5)*pitch, -.84
        h = ground-.70
        w.rod((u, v, h+.12), (u, v, ground-.14), .017, p['brass'])
        w.rod((u, v, h+.09), (u, v, h+.13), .120, p['brass'], 16)
        w.rod((u, v, h-.09), (u, v, h+.09), .101, p['opal'], 16)
        w.rod((u, v, h-.108), (u, v, h-.093), .106, p['brass'], 16)
        area(f'Quay arcade / {lot.name} {j+1}', w, (u, v, h-.118),
             (u+.15, .50, 0), 46., .20, .20, (1., .69, .44))


def apply_evening_quay():
    collection = section(SECTION)
    if collection.get('workrooms complete'):
        return
    p = finish_palette()
    for i, lot in enumerate(LOTS):
        if lot.name not in TENANCIES:
            continue
        b = Batch()
        walls = ring(b, rectangle(lot.x, lot.y, lot.w, lot.d))
        for side, leases in TENANCIES[lot.name].items():
            w = walls[side]
            count = max(1, round(w.span/(3.45 if lot.style=='loft' else 4.65)))
            rng = Random(7800+i*13+side)
            for level, bay in leases:
                assert bay+1 < count and level < lot.levels
                workroom(w, lot, level, bay, w.span/count, count, p, rng)
        entry_lanterns(walls[2], lot, p)
        b.finish('Quay evening interior / '+lot.name)
    collection['workrooms complete'] = True
