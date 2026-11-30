"""Return-air plant and maintenance decks above the surveyed market towers."""
from math import ceil, cos, sin, tau

import bpy
from mathutils import Matrix, Vector

from market_quarter.common import Batch, collection, frame, material


# Face 4415 of the original civic cores. The coordinate system follows the
# plane of the slab rather than bending paving or railings around the cylinder.
ROOF = (8.106682, .878220, .202440)
OUTLINE = ((-23.14, -24.92), (23.14, -24.92), (28.65, -19.68),
           (28.65, 19.68), (23.14, 24.92), (-23.14, 24.92),
           (-28.65, 19.68), (-28.65, -19.68))


def finishes():
    return {
        'felt': material('mineral roof membrane', (.185, .194, .178), .91, grain=.045),
        'weld': material('welded membrane lap', (.155, .162, .149), .84),
        'joint': material('paving joints and drain bed', (.059, .067, .064), .89),
        'pavers': tuple(material('roof paver ' + str(i), (k*1.06, k*1.015, k*.90),
                                 .85, grain=.032) for i, k in enumerate((.305,.33,.315,.34))),
        'curb': material('washed limestone curb', (.39, .395, .345), .77, grain=.07),
        'rail': material('satin anodised handrail', (.43, .50, .48), .31, .67),
        'frame': material('patinated green roof metal', (.102, .221, .197), .49, .41),
        'dark': material('plant shadow and seals', (.024, .036, .036), .64, .32),
        'zinc': material('brushed zinc capping', (.42, .46, .43), .43, .65),
        'cream': material('stone-grey folded enamel', (.47, .50, .452), .49, .27),
        'sage': material('air-handler sage enamel', (.245, .354, .303), .48, .35),
        'hose': material('oxide hose and valve handles', (.44, .137, .061), .53, .20),
        'amber': material('safety ochre enamel', (.66, .382, .10), .50, .25),
        'glass': material('wired door lights', (.046, .116, .113), .24, .47),
        'ink': material('roof wayfinding ivory', (.81, .81, .68), .53),
    }


def inset(points, margin):
    """Intersect the translated edges of a counter-clockwise convex curb."""
    vertices = [Vector(p) for p in points]
    result = []
    for i, p in enumerate(vertices):
        left = (p-vertices[i-1]).normalized()
        right = (vertices[(i+1) % len(points)]-p).normalized()
        bisector = Vector((-left.y-right.y, left.x+right.x))
        result.append(p + bisector * (margin / (1 + left.dot(right))))
    return result


def edge_pairs(points):
    return zip(points, points[1:] + points[:1])


def xyz(point, z):
    return point.x, point.y, z


def band(b, outside, inside, top, depth, cap, side):
    for (a, c), (d, e) in zip(edge_pairs(outside), edge_pairs(inside)):
        b.face((xyz(a, top), xyz(c, top), xyz(e, top), xyz(d, top)), cap)
        b.face((xyz(c, top), xyz(a, top), xyz(a, top-depth), xyz(c, top-depth)), side)
        b.face((xyz(d, top), xyz(e, top), xyz(e, top-depth), xyz(d, top-depth)), side)


def terrace(b, m):
    # The original chamfered roof rises 20 mm at two of the surveyed vertices.
    b.face([xyz(p, .050) for p in inset(OUTLINE,.025)], m['felt'])
    for y in range(-24, 25, 2):
        half = 28.58-max(0, abs(y)-19.6)*1.06
        b.box((0, y, .051), (2*half, .026, .005), m['weld'])
    for row in range(-12, 12):
        for col in range(-3, 4):
            x = col*8.15 + 3.2*(row % 2)
            if abs(x)<24:
                b.box((x,row*2+1,.051),(.021,1.998,.004),m['weld'])

    band(b, inset(OUTLINE,.045), inset(OUTLINE,.44), .212, .195, m['curb'],m['curb'])
    band(b, inset(OUTLINE,.035), inset(OUTLINE,.453), .231, .026, m['zinc'],m['zinc'])
    # Stagger the radial joints on a two-course promenade, including the
    # chamfered corners. The same paver size continues across the access spur.
    band(b,inset(OUTLINE,.48),inset(OUTLINE,2.43),.103,.055,m['joint'],m['joint'])
    for row in range(3):
        outer, inner = [inset(OUTLINE, .505 + .634*row + offset) for offset in (0,.616)]
        for side, ((a,c),(d,e)) in enumerate(zip(edge_pairs(outer),edge_pairs(inner))):
            count = ceil((c-a).length / 1.23)
            breaks = [0.] + [(i+.50*(row%2))/count for i in range(1,count)] + [1.]
            for i,(f,g) in enumerate(zip(breaks,breaks[1:])):
                gap = .006 / (c-a).length
                corners = (a.lerp(c,f+gap),a.lerp(c,g-gap),d.lerp(e,g-gap),d.lerp(e,f+gap))
                b.face([xyz(v,.116) for v in corners],m['pavers'][(3*i+row+side)%4])
    for row in range(10):
        for col in range(2):
            b.box((-9.4+(col-.5)*.98,16.51+(row+.5)*.60,.085),
                  (.967,.585,.062),m['pavers'][(row+2*col)%4])

    loop=inset(OUTLINE,.26)
    for a,c in edge_pairs(loop):
        for z,r,finish in ((.535,.015,'frame'),(.815,.019,'frame'),(1.205,.035,'rail')):
            b.beam(xyz(a,z),xyz(c,z),r,m[finish],10)
        posts=ceil((c-a).length/1.70)
        for j in range(posts):
            p=a.lerp(c,j/posts)
            b.box(xyz(p,.252),(.14,.11,.040),m['frame'])
            b.beam(xyz(p,.264),xyz(p,1.19),.026,m['frame'],8)
            for dx in (-.053,.053):
                b.beam((p.x+dx,p.y,.270),(p.x+dx,p.y,.277),.010,m['rail'],6)

    # Two wash-water channels take the terrace run-off at the plant enclosure.
    for x in (-15, 8):
        b.box((x,19.28,.068),(8.7,.24,.03),m['dark'])
        for i in range(4):
            b.box((x,19.28+(i-1.5)*.054,.087),(8.70,.016,.016),m['zinc'])
        for i in range(18):
            b.box((x-4.27+i*.50,19.28,.082),(.028,.238,.014),m['rail'])


def rim(b, center, radius, thickness, mat, pieces=36):
    x,y,z=center
    for j in range(pieces):
        a=tau*j/pieces
        c=tau*(j+1)/pieces
        b.beam((x+radius*cos(a),y+radius*sin(a),z),
               (x+radius*cos(c),y+radius*sin(c),z),thickness,mat,6)


def fan(b, x, y, z, r, m):
    # Recessed impeller. The enclosure lip and open guard stand above the
    # dark lower plate so the blades read at oblique angles.
    b.beam((x,y,z),(x,y,z+.08),r,m['dark'],36)
    for i in range(7):
        a=tau*i/7
        outline=((.17,a+.02,.12),(.64,a+.48,.13),(.85,a+.38,.20),
                 (.77,a+.12,.20),(.25,a-.15,.14))
        b.face([(x+r*t*cos(ang),y+r*t*sin(ang),z+h) for t,ang,h in outline],m['zinc'])
    b.beam((x,y,z+.10),(x,y,z+.21),.17*r,m['frame'],16)
    for f,t in ((.31,.013),(.53,.014),(.75,.015),(.98,.045)):
        rim(b,(x,y,z+.245),f*r,t,m['rail'] if f<.98 else m['frame'])
    for j in range(8):
        a=j*tau/8
        b.beam((x,y,z+.244),(x+r*cos(a),y+r*sin(a),z+.244),.013,m['frame'],6)


def air_handler(b,x,y,z,m,twin=True):
    length,depth = (4.7 if twin else 2.65),2.48
    for dx in (-length*.37,length*.37):
        for dy in (-.87,.87):
            b.box((x+dx,y+dy,z+.17),(.50,.53,.30),m['curb'])
    for dy in (-.86,.86):
        b.box((x,y+dy,z+.35),(length+.22,.18,.16),m['frame'])
    b.box((x,y,z+1.02),(length,depth,1.24),m['sage'])
    b.box((x,y,z+1.64),(length+.09,depth+.08,.12),m['zinc'])
    bays=4 if twin else 2
    for i in range(bays):
        xx=x+(i-(bays-1)/2)*length/bays
        for side in (-1,1):
            yy=y+side*(depth*.5+.019)
            w=length/bays-.18
            b.box((xx,yy,z+1.04),(w,.065,.82),m['dark'])
            for j in range(6):
                b.box((xx,yy+.046*side,z+.72+.126*j),(w+.045,.105,.045),m['zinc'])
    for dx in ((-1.14,1.14) if twin else (0,)):
        fan(b,x+dx,y,z+1.70,1.00,m)


def label(matrix, x, y, z, line, size, mat):
    font=bpy.data.curves.new('Return-air plant lettering','FONT')
    font.body=line
    font.size=size
    font.materials.append(mat)
    obj=bpy.data.objects.new('Market roof / '+line,font)
    collection().objects.link(obj)
    # The entrance faces increasing arc. Read left-to-right from the deck.
    orient=Matrix(((-1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))
    obj.matrix_world=matrix @ Matrix.Translation((x,y,z)) @ orient


def plant_room(b,m,matrix):
    # Registered to original face 4420. The 4.66 m service bulkhead stays in
    # place. Sheet panels, openings and flashing dress its four existing walls.
    b.box((0,1.895,4.704),(39.94,29.30,.11),m['zinc'])
    b.box((0,1.895,4.55),(39.73,29.02,.16),m['frame'])
    for y in (-12.62,16.40):
        side = 1 if y>0 else -1
        for i in range(22):
            x=(i-10.5)*1.80
            b.box((x,y,2.31),(1.782,.13,4.36),m['cream'])
        b.box((0,y+side*.07,.28),(39.66,.07,.36),m['frame'])
    for x in (-19.84,19.84):
        for i in range(16):
            b.box((x,1.895+(i-7.5)*1.80,2.31),(.14,1.780,4.36),m['cream'])
        b.box((x,1.895,.28),(.21,28.97,.36),m['frame'])

    # Public-side access door under the cantilevered drip moulding.
    x,y=-9.40,16.51
    b.box((x,y,1.38),(2.12,.16,2.59),m['dark'])
    b.box((x,y+.081,1.37),(1.91,.047,2.47),m['frame'])
    for dx in (-.50,.50):
        b.box((x+dx,y+.113,1.38),(.88,.041,2.38),m['sage'])
        b.box((x+dx,y+.144,1.77),(.52,.045,.63),m['rail'])
        b.box((x+dx,y+.172,1.77),(.45,.017,.55),m['glass'])
        h=x+dx*.31
        b.beam((h,y+.20,.98),(h,y+.20,1.26),.024,m['rail'],10)
        for zz in (1.01,1.23):
            b.beam((h,y+.13,zz),(h,y+.20,zz),.018,m['rail'])
    b.box((x,y+.238,2.81),(2.65,.68,.10),m['frame'])
    b.box((x,y+.505,2.752),(1.66,.10,.024),m['ink'])
    b.box((x-1.58,y+.030,1.51),(.47,.08,.52),m['frame'])
    b.box((x-1.58,y+.080,1.51),(.39,.035,.43),m['dark'])
    for i in range(3):
        b.box((x-1.58,y+.101,1.62-.10*i),(.23,.014,.023),m['amber'] if i==0 else m['rail'])

    label(matrix,-5.0,16.485,2.05,'R / 02',.82,m['frame'])
    label(matrix,-5.02,16.485,1.65,'RETURN  AIR',.24,m['frame'])
    # The full-width dark pockets give the louvres depth between the folds.
    for xx in (-15.5,4.0,10.6,15.6):
        width=4.12 if xx!=10.6 else 2.90
        b.box((xx,16.50,2.32),(width+.19,.19,1.72),m['frame'])
        b.box((xx,16.607,2.31),(width,.037,1.52),m['dark'])
        for j in range(11):
            zz=1.67+j*.125
            b.face(((xx-width/2,16.63,zz+.06),(xx+width/2,16.63,zz+.06),
                    (xx+width/2,16.74,zz),(xx-width/2,16.74,zz)),m['sage'])
        for dx in (-width*.25,0,width*.25):
            b.box((xx+dx,16.736,2.31),(.035,.047,1.49),m['frame'])

    # Access ladder bolts to the wall; individual standoff shoes separate it
    # from the cladding, and its rails turn back over the roof coping.
    for xx in (18.0,18.51):
        b.beam((xx,16.96,.19),(xx,16.96,5.57),.034,m['rail'],10)
        b.beam((xx,16.96,5.57),(xx,16.00,5.57),.034,m['rail'],10)
        b.beam((xx,16.00,5.57),(xx,16.00,4.745),.034,m['rail'],10)
        for zz in (.48,1.86,3.22,4.42):
            b.box((xx,16.54,zz),(.14,.13,.19),m['frame'])
            b.beam((xx,16.56,zz),(xx,16.98,zz),.023,m['frame'])
    for i in range(16):
        zz=.38+i*.28
        b.beam((18.0,16.96,zz),(18.51,16.96,zz),.021,m['rail'])


def manifold(b,x,y,z,m):
    # Insulated paired supply and return lines link the skirt plant to the
    # side of the original bulkhead. Clamps sit directly over concrete saddles.
    for j in range(2):
        xx=x+j*.55
        zz=z+.55+j*.22
        b.beam((xx,y,zz),(xx,y+10,zz),.142,m['zinc'],16)
        b.beam((xx,y+10,zz),(xx,y+10,zz+1.10),.142,m['zinc'],16)
        b.beam((xx,y+10,zz+1.10),(19.88,y+10,zz+1.10),.142,m['zinc'],16)
        for offset in (.65,3.45,6.30,9.2):
            b.box((xx,y+offset,z+.12),(.44,.38,.24),m['curb'])
            b.box((xx,y+offset,(zz+z+.21)/2),(.085,.16,zz-z-.20),m['frame'])
            b.beam((xx,y+offset-.038,zz),(xx,y+offset+.038,zz),.159,m['frame'],16)
        for offset in (1.6,1.8):
            b.beam((xx,y+offset,zz),(xx,y+offset+.055,zz),.154,m['amber'],16)


def satellite_roofs(m):
    # A lower roof with saw-tooth glazing, a separate plant deck, and the
    # stepped tower across the street. Origins are their actual topmost faces.
    b=Batch()
    for x in (-9,0,9):
        for y in (-3.5,3.5):
            x0,x1=x-3.65,x+3.65
            y0,y1=y-2.15,y+2.15
            b.box((x,y,.25),(7.5,4.5,.44),m['frame'])
            b.face(((x0,y0,.48),(x1,y0,.48),(x1,y1,2.10),(x0,y1,2.10)),m['glass'])
            for xx in (x0,x1):
                b.face(((xx,y0,.44),(xx,y1,.44),(xx,y1,2.1)),m['cream'])
            b.box((x,y1,1.26),(7.30,.12,1.70),m['sage'])
            for dx in (-3.65,-1.82,0,1.82,3.65):
                b.beam((x+dx,y0,.50),(x+dx,y1,2.12),.045,m['zinc'])
    b.finish('Market roof / clerestories above the eastern block',frame(8.222364,.995987,.169024))

    b=Batch()
    for x in (-11,-4,3):
        air_handler(b,x,2,.08,m)
        b.box((x,-1.42,1.02),(1.53,4.50,.95),m['sage'])
        for y in (-2.46,-.69,.61):
            b.box((x,y,1.02),(1.60,.08,1.02),m['zinc'])
    b.box((0,-4,.88),(28,1.24,1.43),m['sage'])
    for x in range(-13,15,2):
        b.box((x,-4,.92),(.075,1.31,1.49),m['zinc'])
    for x in (-12,-6,0,6,12):
        b.box((x,-4,.095),(.45,1.60,.18),m['curb'])
    b.finish('Market roof / heat exchange over the service courts',frame(8.227536,.874962,.132783))

    b=Batch()
    for xx in (-6.4,3.9):
        b.box((xx,-1,.36),(5.80,13.4,.62),m['frame'])
        for j in range(5):
            yy=-6.4+j*2.65
            b.box((xx,yy,1.21),(5.62,2.32,1.12),m['sage'])
            for i in range(6):
                b.box((xx,yy-1.176,.81+i*.147),(5.34,.16,.061),m['dark'])
            b.box((xx,yy,1.82),(5.73,2.48,.17),m['zinc'])
    b.finish('Market roof / screened intake on the stepped tower',frame(7.966192,.895961,.210626))


def build():
    m=finishes()
    matrix=frame(*ROOF)
    deck=Batch()
    terrace(deck,m)
    deck.finish('Market roof / paver walk, drains and guard along the chamfer',matrix)
    plant=Batch()
    plant_room(plant,m,matrix)
    for x in (-12,-4.7,2.6):
        air_handler(plant,x,11,4.767,m)
    air_handler(plant,23.10,-11.75,.06,m,False)
    manifold(plant,22.51,-10.58,.06,m)
    plant.finish('Market roof / return-air plant, folded louvers and service access',matrix)
    satellite_roofs(m)
