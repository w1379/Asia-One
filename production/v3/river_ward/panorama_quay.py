"""Occupied public edges of the Luyin reservoir, in the existing metre survey.

The north walk, water datum and two street sightlines are retained. The survey
is also used for the shore-side thresholds, boat draft and museum approach.
"""
from math import atan2, ceil, cos, hypot, pi, sin, tau
from random import Random

import bpy
from mathutils import Matrix, Vector

from river_ward.common import Batch, HEIGHT, S0, X0, far, label, mat, near, point, section, survey_matrix
from river_ward.waterfront import bench, metal_beam, palette, prism


class ShoreFrame(Batch):
    """A local work plane, aligned to a boat shed, gangway or shore tangent."""

    def __init__(self, x, y, z, angle=0):
        super().__init__()
        self.origin = (x, y, z)
        self.angle = angle

    def vector(self, xyz):
        x, y, z = xyz
        c, s = cos(self.angle), sin(self.angle)
        return c*x-s*y, s*x+c*y, z

    def world(self, xyz):
        return tuple(a+b for a, b in zip(self.origin, self.vector(xyz)))

    def finish(self, name):
        self.vertices = [self.world(v) for v in self.vertices]
        return super().finish('Reservoir life / ' + name)

    def caption(self, name, title, position, size, normal, material):
        return label('Reservoir life / '+name, title, self.world(position), size,
                     self.vector(normal), material)

    def person(self, title, pose, variant, position, heading, scale=1):
        template = bpy.data.meshes.get(f'Exchange residents / {pose} {variant:02d}')
        if template is None:
            options = sorted((m for m in bpy.data.meshes if
                              m.name.startswith('Exchange residents / '+pose+' ')),
                             key=lambda m: m.name)
            template = options[variant % len(options)]
        person = bpy.data.objects.new('Reservoir life / '+title, template)
        section().objects.link(person)
        person.matrix_world = (survey_matrix(*self.world(position), self.angle + heading*pi/180)
                               @ Matrix.Scale(scale, 4))
        return person

    def light(self, title, position, width, depth, power, color):
        data = bpy.data.lights.new('Reservoir life / '+title, 'AREA')
        data.shape = 'RECTANGLE'
        data.size, data.size_y = width*.001, depth*.001
        data.energy, data.color = power, color
        obj = bpy.data.objects.new(data.name, data)
        section().objects.link(obj)
        obj.location = point(*self.world(position))
        obj.rotation_euler = survey_matrix(*self.world(position), self.angle).to_quaternion().to_euler()
        obj.visible_volume_scatter = False


def datum(obj, x, y):
    """Read the original retained triangle, including its cylindrical chord."""
    inv = obj.matrix_world.inverted()
    start = inv @ point(x, y, 1)
    axis = inv @ point(x, y, -15) - start
    hit, pos, _, _ = obj.ray_cast(start, axis.normalized(), distance=axis.length)
    if not hit:
        raise ValueError(f'Missing surveyed ground at {(x,y)} in {obj.name}')
    p = obj.matrix_world @ pos
    return 4000 - HEIGHT - 1000*hypot(p.y, p.z)


def tangent(bank, x):
    return atan2(bank(x+1)-bank(x-1), 2)


def finishes():
    p = palette()
    p.update({
        'frame': mat('Boating club / red umber primer', (.198,.061,.041), .55, .35, .083),
        'green': mat('Boating club / green painted tongue and groove', (.055,.137,.111), .67, .08, .04),
        'linen': mat('Boating club / chalk eaves', (.631,.597,.446), .76, .01, .06),
        'zinc': mat('Boating club / blue-grey standing seam zinc', (.175,.223,.228), .50, .62, .069),
        'cedar': mat('Boating club / oiled cedar', (.391,.203,.086), .62, 0, .061),
        'cream': mat('Boating club / cream marine enamel', (.77,.70,.50), .31, .12),
        'red': mat('Boating club / hull red', (.52,.105,.052), .39, .13),
        'hull': mat('Boating club / spruce planking', (.465,.254,.108), .36, .06, .05),
        'keel': mat('Boating club / graphite waterline', (.046,.087,.088), .35, .25),
        'ink': mat('Boating club / wayfinding enamel', (.054,.134,.129), .45, .29),
        'lamp': mat('Boating club / shielded warm diffuser', (1,.754,.415), .54, 0, emission=1.8),
        'granite': mat('North steps / sawn grey-green curb', (.294,.325,.292), .75, .01, grain=.043),
        'gravel': mat('North steps / compacted warm grit', (.321,.284,.211), .90, 0, grain=.013),
    })
    return p


def rescue_ring(b, x, y, z, p):
    """Four canvas lashings divide the painted cork sectors."""
    for j in range(48):
        a, d = tau*j/48, tau*(j+1)/48
        rings = [[(x+(.321+.067*cos(t))*cos(k), y+.067*sin(t),
                   z+(.321+.067*cos(t))*sin(k)) for t in (i*tau/10 for i in range(10))]
                 for k in (a,d)]
        material = p['cream'] if j%12 in (0,1,2) else p['red']
        for i in range(10):
            ii = (i+1)%10
            b.face((rings[0][i],rings[0][ii],rings[1][ii],rings[1][i]), material)
    for j in range(4):
        a = tau*(j+.19)/4
        b.beam((x+.312*cos(a), y, z+.312*sin(a)),
               (x+.435*cos(a), y, z+.435*sin(a)), .014, p['cream'])


def clinker_boat(b, x, y, z, length, width, hull, p):
    """Open double-ender, keel to gunwale with thwarts, ribs and trim."""
    def ring(t):
        xx = x + (t-.5)*length
        fullness = max(.016, sin(pi*t)**.72)
        sheer = .12 * (2*t-1)**4
        d = width*.5*fullness
        return [(xx, y+d*f, z+sheer+width*h) for f,h in
                ((-.96,.276),(-1,.24),(-.89,.164),(-.64,.078),
                 (-.30,.025),(0,0),(.30,.025),(.64,.078),(.89,.164),(1,.24),(.96,.276))]
    rows = [ring(j/28) for j in range(29)]
    for i,(a,c) in enumerate(zip(rows,rows[1:])):
        for j in range(len(a)-1):
            b.face((a[j],a[j+1],c[j+1],c[j]), hull if j not in (0,9) else p['cream'])
        for j in (0,10):
            b.beam(a[j], c[j], .024, p['cedar'])
        b.beam(a[5], c[5], .022, p['keel'])
        if i%3==1 and 2<i<26:
            for j in range(10):
                b.beam(a[j], a[j+1], .012, p['cedar'], 6)
    for t in (.19,.36,.54,.73,.86):
        row = ring(t)
        span = row[-1][1]-row[0][1]
        b.box((x+(t-.5)*length,y,z+width*.224),(.21,span*.96,.044),p['cedar'])
    for t in (.06,.94):
        pts = ring(t)
        b.face((pts[0],pts[-1],(x+(.5 if t>.5 else -.5)*length,y,z+.12+width*.276)),p['hull'])


def boathouse(p, ground):
    x, y = -205, near(-205)-9.8
    z = datum(ground,x,y)+.022
    b = ShoreFrame(x,y,z,tangent(near,x))
    # A level club apron sits inside the 24 m historic high quay; both long
    # public walking strips remain open. Waterward side is the working front.
    b.box((0,0,-.065),(18.8,6.02,.13),p['granite'])
    for xx in (-8,-4,0,4,8):
        for yy in (-2.47,2.47):
            b.box((xx,yy,.10),(.41,.41,.20),p['basalt'])
            b.box((xx,yy,1.81),(.161,.161,3.34),p['frame'])
            for side in (-1,1):
                if xx in (-8,8) and side*xx>0: continue
                metal_beam(b,(xx,yy,2.54),(xx+side*.96,yy,3.34),.099,.123,p['cedar'])
        for yy in (-3.1,3.1):
            metal_beam(b,(xx,yy,3.48),(xx,0,4.91),.119,.182,p['frame'])
        metal_beam(b,(xx,-2.62,3.32),(xx,2.62,3.32),.14,.16,p['frame'])
        b.beam((xx,0,3.32),(xx,0,4.77),.048,p['steel'])
    for s in (-1,1):
        b.box((0,s*2.48,3.38),(17.85,.19,.22),p['cedar'])
        prism(b,[(-9.12,s*3.25,3.52),(9.12,s*3.25,3.52),
                 (9.12,0,5.01),(-9.12,0,5.01)][::-s],.106,p['zinc'],p['linen'])
        for j in range(36):
            xx = -9+j*.512
            metal_beam(b,(xx,s*3.23,3.54),(xx,0,5.03),.034,.030,p['zinc'])
        for yy in (.4,1.35,2.30):
            b.box((0,s*yy,4.83-yy*.458),(18,.092,.111),p['cedar'])
        # Ventilated gables: white barge boards, green vertical end boards and
        # an opening between the lighter boards and rafters.
        end = s*8.14
        for j in range(24):
            yy = (j-11.5)*.22
            h = 4.72-.46*abs(yy)-3.52
            if h>0:
                b.box((end,yy,3.52+h/2),(.083,.207,h),p['green'])
        for k in (-1,1):
            metal_beam(b,(s*9.13,k*3.32,3.49),(s*9.13,0,5.03),.133,.181,p['linen'])
    # Lockers close just the western bay; doors and a high band of translucent
    # panes face east into the open boat storage and preparation space.
    for j in range(41):
        yy = -2.45+.12*j
        for xx in (-7.9,-4.12):
            b.box((xx,yy,1.19),(.093,.112,2.38),p['green'])
    for yy in (-2.40,2.40):
        for j in range(30):
            b.box((-7.84+j*.124,yy,1.15),(.116,.089,2.30),p['green'])
        b.box((-5.98,yy,2.36),(3.87,.135,.13),p['linen'])
        for j in range(6):
            b.box((-7.59+j*.641,yy,2.73),(.568,.055,.55),p['glass'])
    for rack in (-1.74,1.22):
        for xx in (-1.51,4.48):
            b.box((xx,rack,1.27),(.097,.105,2.54),p['steel'])
            for h in (.39,1.2,2.04):
                b.box((xx,rack,h),(.096,1.43,.087),p['frame'])
        for i,h in enumerate((.44,1.25,2.09)):
            clinker_boat(b,1.55,rack,h,9.1-i*.49,.94,[p['hull'],p['red'],p['cream']][i],p)
    rescue_ring(b,7.96,2.51,1.33,p)
    b.box((8.19,0,3.82),(.137,3.12,.71),p['ink'])
    b.caption('club gable','南 埠 艇 社',(8.267,0,3.88),.36,(1,0,0),p['cream'])
    b.caption('club gable / small','LUYIN ROWING CLUB',(8.267,0,3.64),.13,(1,0,0),p['cream'])
    for xx in (-2.2,5.65):
        b.box((xx,0,3.25),(.75,.31,.090),p['frame'])
        b.box((xx,0,3.194),(.64,.23,.025),p['lamp'])
        b.light('shed work light',(xx,0,3.16),.63,.23,.00013,(1,.67,.39))
    b.person('boatshed keeper','wait',8,(6.8,.03,.002),10)
    b.person('club members','walk',1,(11.2,.63,-.020),183)
    b.person('club members','carry',5,(12.55,1.63,-.021),199,.98)
    b.finish('rowing club, lapstrake shells and zinc gables')


def landing(p, ground, water):
    # The jetty occupies a gap between the planted shoals. The gangway enters
    # beside the old high walk, dropping to pontoon freeboard over 36 metres.
    x0,y0 = -86, far(-86)+4.5
    x1,y1 = -67, far(-67)-24
    high,low = datum(ground,x0,y0)+.031,datum(water,x1,y1)+.40
    length = hypot(x1-x0,y1-y0)
    b = ShoreFrame(x0,y0,high,atan2(y1-y0,x1-x0))
    def level(x):
        return (low-high)*max(0, (x-.145*length)/(.855*length))
    for i in range(ceil(length/.19)):
        x = i*.19
        end = min(length,x+.182)
        if end<=x: continue
        prism(b,[(x,-1.075,level(x)),(end,-1.075,level(end)),
                 (end,1.075,level(end)),(x,1.075,level(x))],.06,p['decks'][i%7],p['deck'])
    # A centre joist below the board joints also braces the 2.15m deck.
    for start, end in ((0,.145*length),(.145*length,length)):
        metal_beam(b,(start,0,level(start)-.125),(end,0,level(end)-.125),.13,.13,p['steel'])
    for side in (-1,1):
        yy = side*1.085
        for start, end in ((0,.145*length),(.145*length,length)):
            metal_beam(b,(start,yy,level(start)-.14),(end,yy,level(end)-.14),.165,.255,p['steel'])
        for i in range(17):
            x = length*i/16
            b.beam((x,yy,level(x)-.02),(x,yy,level(x)+1.08),.037,p['steel'])
        for h,r in ((1.035,.036),(.67,.014),(.31,.014)):
            for start, end in ((0,.145*length),(.145*length,length)):
                b.beam((start,yy,level(start)+h),(end,yy,level(end)+h),r,p['rail'])
    b.finish('hinged plank gangway and rails')
    dock = ShoreFrame(x1,y1,low,tangent(far,x1))
    # The gangway finishes inside the deck; the gangway timber is slightly
    # above the float here, with its rounded end shoe overlapping the boards.
    for i in range(127):
        xx = -4.1+.182*i
        dock.box((xx,-.12,-.085),(.176,3.95,.116),p['decks'][(i*31)%7])
    for yy in (-2.14,1.89):
        dock.box((7.37,yy,-.19),(23.18,.106,.41),p['deck'])
        dock.box((7.37,yy,-.385),(22.72,.19,.125),p['keel'])
    for xx in (-2.3,3.9,11.0,17.2):
        for dy in (-1.83,1.64):
            dock.box((xx,dy,-.355),(3.5,.44,.57),p['keel'])
            dock.box((xx,dy,.026),(.23,.16,.058),p['steel'])
            dock.beam((xx-.13,dy,.09),(xx+.13,dy,.09),.030,p['rail'],8)
            dock.beam((xx,dy,.04),(xx,dy,.115),.040,p['steel'])
    for xx in (-3.10,17.45):
        dock.beam((xx,1.97,-3.25),(xx,1.97,1.34),.112,p['steel'],16)
        dock.beam((xx,1.97,1.28),(xx,1.97,1.40),.124,p['cream'],16)
    for xx,yy,sz,tint in ((1.1,-3.08,6.8,'cream'),(12,-3.22,8.55,'red')):
        # Across the boat's beam the bottom sits below the survey water datum.
        clinker_boat(dock,xx,yy,-.59,sz,1.47,p[tint],p)
        for sign in (-1,1):
            dock.beam((xx+sign*sz*.36,yy+.50,-.105),
                      (xx+sign*sz*.37,-1.845,.075),.015,p['cream'],6)
    dock.person('rowing attendant','wait',2,(9.4,-.31,-.026),-79,1.03)
    dock.finish('club pontoon, open rowing doubles and moorings')


def belvedere(p, ground):
    # Slender reading shelter, its curved soffit fully visible from the path.
    x,y = 130,far(130)+10.2
    b = ShoreFrame(x,y,datum(ground,x,y)+.015,tangent(far,x))
    for xx in (-4.42,0,4.42):
        for sign in (-1,1):
            yy = sign*1.19
            b.box((xx,yy,.052),(.245,.239,.105),p['granite'])
            b.beam((xx,yy,.09),(xx,yy,2.71),.066,p['steel'],12)
            metal_beam(b,(xx,yy,2.18),(xx,sign*1.87,2.90),.086,.093,p['rail'])
    for yy in (-1.18,1.18):
        b.box((0,yy,2.72),(10.46,.125,.193),p['steel'])
    def roof(y):
        return 2.82+.57*max(0,1-(y/2.15)**2)
    for j in range(20):
        a,d = -2.15+j*.215,-2.15+(j+1)*.215
        prism(b,[(-5.42,a,roof(a)),(5.42,a,roof(a)),(5.42,d,roof(d)),(-5.42,d,roof(d))],
              .087,p['zinc'],p['cedar'])
    for j in range(23):
        xx = -5.10+j*.461
        for i in range(8):
            a,d=-2.12+i*.53,-2.12+(i+1)*.53
            metal_beam(b,(xx,a,roof(a)-.119),(xx,d,roof(d)-.119),.105,.092,p['cedar'])
    for xx in (-2.26,2.26):
        bench(b,xx,.78,.002,p,length=2.78,direction=-1)
        b.box((xx,.775,3.15),(.64,.16,.060),p['steel'])
        b.box((xx,.775,3.11),(.52,.115,.025),p['lamp'])
        b.light('belvedere lamp',(xx,.775,3.06),.49,.108,.00013,(1,.72,.49))
    b.person('resting at the overlook','sit',7,(-2.47,.822,0),-90,1.04)
    b.person('resting at the overlook','sit',12,(2.19,.822,0),-86,1.04)
    b.person('north walk','walk',4,(-5.36,-1.98,-.012),171)
    b.finish('north overlook barrel vault and slatted benches')


def museum_approach(p):
    start = far(96)+12.8
    end = 290.30
    def sample(t, d):
        # A gentle opening curve threads the mature trees and touches the
        # gallery's entrance apron at its measured level, with shoulders below.
        x=96+5*t*t*(3-2*t)-2.7*sin(pi*t)**2
        dx=30*t*(1-t)-5.4*pi*sin(pi*t)*cos(pi*t)
        dy=end-start
        norm=hypot(dx,dy)
        z=-1.312-1.768*max(0,(t-.051)/.949)
        return x+d*dy/norm, start+t*dy-d*dx/norm, z
    b=Batch()
    for j in range(37):
        a,c=j/37,(j+1)/37
        for l,r,m in ((-2.04,-1.83,'granite'),(-1.83,1.83,'gravel'),(1.83,2.04,'granite')):
            pts = [sample(a,l),sample(a,r),sample(c,r),sample(c,l)]
            prism(b,pts,.092,p[m],p['pier'])
        for side in (-1,1):
            def foot(t):
                xx,yy,z = sample(t,side*2.04)
                # The first 9m cross the planted bank. A grassed 1:3.1
                # shoulder beyond it supports the raised accessible route.
                return (*sample(t,side*(2.14+max(.1,z+3.29)*2.96))[:2],-3.33)
            pts = [sample(a,side*2.04),sample(c,side*2.04),foot(c),foot(a)]
            b.face(pts if side<0 else pts[::-1],p['meadow'])
        if j in (7,18,29):
            pts=[sample(a-.0012,-1.83),sample(a-.0012,1.83),
                 sample(a+.0012,1.83),sample(a+.0012,-1.83)]
            b.face([(x,y,z+.009) for x,y,z in pts],p['granite'])
    b.finish('Reservoir life / graded path to the museum forecourt')
    for i,t in enumerate((.22,.45,.70,.89)):
        xx,yy,z = sample(t,1.89)
        b = ShoreFrame(xx,yy,z)
        b.box((0,0,.039),(.23,.21,.078),p['granite'])
        b.box((0,0,.356),(.121,.148,.643),p['steel'])
        b.box((-.044,0,.656),(.205,.163,.077),p['steel'])
        b.box((-.106,0,.610),(.074,.115,.028),p['lamp'])
        b.light('museum footlight',(-.139,0,.578),.09,.12,.000017,(1,.72,.47))
        b.finish('museum walk footlight '+str(i+1))
    for t,d,pose,variant,heading in ((.41,-.58,'walk',3,72),(.435,.34,'talk',4,105),(.82,.28,'carry',16,-102)):
        xx,yy,z=sample(t,d)
        ShoreFrame(xx,yy,z+.002).person('to the pump hall',pose,variant,(0,0,0),heading)


def paths(p, ground):
    b=Batch()
    # Jointed curb courses and slot drains frame the existing 12m granite
    # path. The centre passage and the entry from the bridge stay clear.
    for lo,hi in ((-157,27),(53,159)):
        n=ceil((hi-lo)/1.32)
        for j in range(n):
            a=lo+(hi-lo)*j/n+.008
            d=lo+(hi-lo)*(j+1)/n-.008
            for offset,width,m in ((3.0,.30,'granite'),(12.7,.23,'granite')):
                if offset>10 and 92<a<101: continue
                pts=[]
                for xx,dd in ((a,offset),(d,offset),(d,offset+width),(a,offset+width)):
                    yy=far(xx)+dd
                    pts.append((xx, yy, datum(ground,xx,yy)+.018))
                prism(b,pts,.033,p[m],p['basalt'])
            if j%9==2:
                for k in range(11):
                    left=a+k*.072
                    pts=[]
                    for xx,dd in ((left,3.025),(left+.025,3.025),(left+.025,3.266),(left,3.266)):
                        yy=far(xx)+dd
                        pts.append((xx,yy,datum(ground,xx,yy)+.022))
                    b.face(pts,p['basalt'])
    b.finish('Reservoir life / north walk curb courses and slot drains')
    for i,xx in enumerate((-143,-96,-39,8,64,88,145)):
        yy=far(xx)+11.9
        f=ShoreFrame(xx,yy,datum(ground,xx,yy),tangent(far,xx))
        f.box((0,0,.055),(.31,.31,.111),p['granite'])
        f.beam((0,0,.09),(0,0,3.95),.063,p['steel'],12)
        metal_beam(f,(0,0,3.68),(0,-.64,3.94),.069,.076,p['steel'])
        f.box((0,-.58,3.95),(.246,.709,.101),p['steel'])
        f.box((0,-.58,3.886),(.177,.57,.026),p['lamp'])
        f.light('north promenade lamp',(0,-.58,3.86),.177,.56,.00019,(1,.64,.41))
        if i in (0,2,4,6):
            bench(f,-3.25,0,.002,p,length=2.67,direction=-1)
            if i==2: f.person('resting by the bridge','sit',14,(-3.55,.047,.002),-90,1.04)
        f.finish('north embankment lamp '+str(i+1))
    for xx,dy,pose,variant,direction in (
            (-128,7.7,'walk',5,166),(-126.7,8.2,'carry',2,171),
            (-88,6.6,'read',7,-53),(-75,8.7,'walk',4,-15),(-74,8.4,'talk',0,-31),
            (-24,9.1,'walk',6,164),(4,6.5,'carry',9,-19),(5.22,7.1,'walk',8,-24),
            (77.5,8.5,'read',2,-82),(78.4,7.8,'talk',5,132),(115.6,6.2,'walk',0,-17),
            (116.9,7.1,'carry',11,-24),(150,9.7,'walk',8,175)):
        yy=far(xx)+dy
        f=ShoreFrame(xx,yy,datum(ground,xx,yy)+.003)
        f.person('north reservoir walkers',pose,variant,(0,0,0),direction)
    # A second, quieter cluster between the southern club and the park entrance.
    for xx,dy,pose,variant,direction in ((-227,-13.6,'walk',6,8),(-225.8,-13.1,'talk',7,0),
            (-181.4,-8,'walk',2,-173),(-182.4,-7.1,'carry',8,171)):
        yy=near(xx)+dy
        if xx>-194:
            # Endpoint west of South Bank's flagstone transition.
            t=min(1,max(0,(-158-xx)/36))
            z=.323-.451*t*t*(3-2*t)
        else:
            z=datum(ground,xx,yy)
        ShoreFrame(xx,yy,z+.002).person('on the old high quay',pose,variant,(0,0,0),direction)


def apply_panorama_quay():
    collection = section('滨水公共空间 / Reservoir public life')
    if collection.objects:
        raise ValueError('Build public shoreline life once on a fresh twilight survey.')
    ground = bpy.data.objects['Luyin / contoured reservoir, quay and promenade']
    water = bpy.data.objects['Luyin / continuous water datum']
    p = finishes()
    shelf = bpy.data.objects['North shore / planted shelves at reservoir waterline']
    p['meadow'] = harmonise_turf(ground,shelf)
    boathouse(p,ground)
    landing(p,ground,water)
    belvedere(p,ground)
    museum_approach(p)
    paths(p,ground)
    bank_garden(p,ground,shelf)
    collection['Museum walk clear width, m'] = 3.66
    collection['Pontoon freeboard, m'] = .40
    print('RESERVOIR LIFE', len(collection.objects), flush=True)


def harmonise_turf(ground, shelf):
    """North bank borrows the continuous world-space turf of its receiving lawn.

    A per-vertex shoulder weight introduces the finer mowing variation beside
    the walk, tapering it to zero where the batter meets the open lawn.
    """
    lawn=next(m for m in ground.data.materials if 'Grass' in m.name and 'public lawn' in m.name)
    turf=lawn.copy()
    turf.name='South Bank / north bank transition to old public lawn'
    nt=turf.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    original=bs.inputs['Base Color'].links[0].from_socket
    pos=next(n for n in nt.nodes if n.type=='NEW_GEOMETRY')
    noise=nt.nodes.new('ShaderNodeTexNoise')
    nt.links.new(pos.outputs['Position'],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=540
    noise.inputs['Detail'].default_value=3.2
    color=nt.nodes.new('ShaderNodeValToRGB')
    for stop,factor in zip(color.color_ramp.elements,(.68,1.1)):
        stop.color=(factor,factor,factor,1)
    nt.links.new(noise.outputs['Fac'],color.inputs[0])
    weight=nt.nodes.new('ShaderNodeAttribute')
    weight.attribute_name='north_walk_turf'
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    nt.links.new(weight.outputs['Fac'],mix.inputs[0])
    nt.links.new(original,mix.inputs[1])
    nt.links.new(color.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    mesh=shelf.data
    park=mesh.materials.find('South Bank / shaded river meadow')
    slot=len(mesh.materials)
    mesh.materials.append(turf)
    offsets=[]
    values=[]
    for vert in mesh.vertices:
        p=shelf.matrix_world @ vert.co
        xx=(p.x-X0)*1000
        yy=4000*((atan2(p.z,p.y)-S0/4+pi)%tau-pi)
        d=yy-far(xx)
        offsets.append(d)
        t=min(1,max(0,(23.2-d)/8.6))
        values.append(t*t*(3-2*t))
    field=mesh.attributes.new('north_walk_turf','FLOAT','POINT')
    field.data.foreach_set('value',values)
    for poly in mesh.polygons:
        if poly.material_index==park and all(offsets[i]>12.4 for i in poly.vertices):
            poly.material_index=slot
    return lawn


def fern(b, rng, x, y, z, h, leaves):
    # Each individually curved rachis bears opposed pairs of overlapping
    # pinnae. The wider basal fronds fall away from the fresh upright centre.
    for i in range(7):
        a=i*2.399+rng.uniform(-.26,.26)
        radial=Vector((cos(a),sin(a),0))
        side=Vector((-sin(a),cos(a),0))
        origin=Vector((x,y,z))
        reach=h*rng.uniform(.58,1.11)
        rise=h*rng.uniform(.64,1.12)
        color=rng.choice(leaves)
        def stem(t):
            return origin+radial*(reach*t**1.28)+Vector((0,0,rise*(1.87*t-1.13*t*t)))
        for j in range(1,9):
            t=j/9
            p=stem(t); q=stem(min(1,t+.12))
            b.face((p-side*.006,q,p+side*.006),leaves[0])
            for sign in (-1,1):
                length=reach*(.059+.28*sin(pi*t)**.77)
                tip=p+side*(sign*length)+radial*(.10*reach)+Vector((0,0,.05*rise))
                mid=p*.52+tip*.48
                off=radial*(length*.195)
                keel=mid+Vector((0,0,.023*rise))
                b.solid((p,mid-off,tip,mid+off,keel),((0,1,2,4),(2,3,0,4)),color)


def bank_garden(p,ground,shelf):
    from river_ward.planting import groundcover, sedge, shrub
    rng=Random(15083)
    approach=bpy.data.objects['Reservoir life / graded path to the museum forecourt']
    targets=[(ob,ob.matrix_world.inverted()) for ob in (ground,shelf,approach)]
    def grade(x,y):
        a=point(x,y,.30)
        q=point(x,y,-6.3)
        best=-7.
        for ob,inv in targets:
            start=inv@a
            down=inv@q-start
            ok,hit,_,_=ob.ray_cast(start,down.normalized(),distance=down.length)
            if ok:
                v=ob.matrix_world@hit
                best=max(best,4000-HEIGHT-1000*hypot(v.y,v.z))
        if best < -4: raise ValueError((x,y,'North garden ground'))
        return best
    fern_leaves=[mat('North shore fern / '+str(i),c,.71) for i,c in enumerate((
        (.067,.135,.076),(.101,.201,.100),(.164,.243,.106),(.217,.282,.121)))]
    silver=[mat('North shore reedgrass / '+str(i),c,.81) for i,c in enumerate((
        (.099,.170,.119),(.158,.229,.151),(.228,.277,.174),(.312,.320,.195)))]
    seed=[mat('North shore tawny plumes / '+str(i),c,.79) for i,c in enumerate((
        (.397,.311,.166),(.553,.455,.275),(.645,.576,.397)))]
    silvershrub=[mat('North shore willowherb / '+str(i),c,.75) for i,c in enumerate((
        (.094,.154,.105),(.145,.217,.130),(.232,.286,.173),(.267,.312,.176)))]
    b=Batch()
    # Separate islands leave broad meadows between. The two around x=115
    # skirt the existing mature tree, with the tallest plants outside the
    # line from the #09 camera to the arches of the pumping hall.
    drifts=[(-139,20,8,3.5),(-109,26,9,5),(-81,19.6,7.3,2.9),(-57,22,9,4.6),
            (-29,22,8,3.7),(-8,26,7,4.2),(67,23.4,7.5,4.5),
            (78.7,18.7,5.7,2.7),(85.6,30,8.1,4.7),
            (93,20,5.9,3.9),(101.6,19.4,5.6,4.1),(110,19.5,7.4,4.5),
            (118.7,23,7.5,5.6),(124.6,30,6.6,4.2),
            (123.8,17.8,4.9,2.2),(136.6,21.4,8.1,4.3),(150,25.8,6.9,4.8)]
    counts=[0,0,0,0]
    south=far(96)+12.8
    for group,(cx,dy,rx,ry) in enumerate(drifts):
        lobes=[rng.uniform(0,tau) for _ in range(2)]
        n=round(rx*ry*(1.48 if 75<cx<138 else .92))
        for k in range(n):
            a=rng.random()*tau; radius=rng.random()**.5
            warp=1+.16*sin(3*a+lobes[0])+.11*cos(5*a+lobes[1])
            x=cx+rx*radius*warp*cos(a)
            offset=dy+ry*radius*warp*sin(a)
            y=far(x)+offset
            if offset<14.72 or 27<x<54: continue
            t=(y-south)/(290.30-south)
            if -.04<t<1.07:
                t=max(0,min(1,t))
                axis=96+5*t*t*(3-2*t)-2.7*sin(pi*t)**2
                if abs(x-axis)<2.79:continue
            if (x-115)**2+(y-far(115)-23)**2<.90:continue
            z=grade(x,y)-.018
            # A dominant species within each pocket keeps a recognisable drift.
            pick=(k+group)%11
            height=rng.uniform(.77,1.23)*(.73+.27*(1-radius))
            if 98<x<112 and offset<23: height*=.80
            if pick in (0,1) and radius<.82:
                shrub(b,rng,x,y,z,.55*height,.62*height,silvershrub,[]);counts[0]+=1
            elif (group%3==1 and pick<7) or (group%3!=2 and pick in (5,7)):
                fern(b,rng,x,y,z,.71*height,fern_leaves);counts[1]+=1
            elif pick==8 or (radius>.87 and pick<5):
                groundcover(b,rng,x,y,z,.60*height,.31*height,fern_leaves);counts[2]+=1
            else:
                sedge(b,rng,x,y,z,.75*height,silver,seed,pick%3!=0);counts[3]+=1
    ob=b.finish('Reservoir life / fern banks and waterside perennial drifts')
    ob['Plant groups']=len(drifts)
    ob['Shrubs, ferns, groundcovers, grasses']=counts
    print('NORTH SHORE UNDERSTORY',counts,flush=True)
