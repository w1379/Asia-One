"""Film dressing for the eastern landing and the far end of Qiaogang Road."""
from math import pi

import bpy
from mathutils import Matrix

from river_ward.common import Batch, basis, label, mat, near, point, section, survey_matrix
from river_ward import north_front_east as east
from river_ward.waterfront import bench, metal_beam, palette, prism, shore_strip
from river_ward.west_wharf import ground_reader


def displace(name, source, old, new, angle=0, scale=(1,1,1)):
    ob = bpy.data.objects.new(name, source.data)
    section().objects.link(ob)
    ob.matrix_world = (basis(*new) @ Matrix.Rotation(angle,4,'Z') @
                       Matrix.Diagonal((*scale,1)) @ basis(*old).inverted() @ source.matrix_world)
    return ob


def street_house(source_name,title,x,y,z,scale=1):
    source = bpy.data.objects[source_name]
    plot = next(plot for plot in east.BUILDING_PLOTS if plot.name == source_name)
    old = (plot.x,east.front_at(plot.x)+plot.depth/2,east.FLOOR)
    return displace(title,source,old,(x,y,z),pi-plot.bearing,(scale,scale,scale))


def person(name,pose,index,x,y,z,bearing):
    meshes = sorted((mesh for mesh in bpy.data.meshes if mesh.name.startswith('Exchange residents / '+pose+' ')),
                    key=lambda m:m.name)
    ob = bpy.data.objects.new(name,meshes[index%len(meshes)])
    section().objects.link(ob)
    ob.matrix_world = survey_matrix(x,y,z,bearing)


def lit_area(name,eye,aim,width,energy,colour):
    data = bpy.data.lights.new(name,'AREA')
    data.shape = 'DISK'
    data.size,data.energy,data.color = width*.001,energy,colour
    ob=bpy.data.objects.new(name,data)
    section().objects.link(ob)
    ob.location=point(*eye)
    ob.rotation_euler=(point(*aim)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.visible_volume_scatter=False
    ob.visible_glossy=False


def paved_court(b,x1,x2,y1,y2,top,p):
    # Foundations retain the original three-metre grade change; the flags and
    # access stairs have independent tops, rainscreens and brass nosings.
    b.box(((x1+x2)/2,(y1+y2)/2,(top-3.9)/2),(x2-x1,y2-y1,top+3.9),p['pier'])
    for lo in range(int(x1),int(x2),3):
        hi=min(lo+3,x2)
        b.box(((lo+hi)/2,(y1+y2)/2,top+.023),(hi-lo-.013,y2-y1,.046),p['pavers'][lo%len(p['pavers'])])
    for y in (y1+.3,y2-.3):
        b.box(((x1+x2)/2,y,top+.052),(x2-x1,.32,.025),p['coping'])


def court_life(x,y,z,p):
    b=Batch()
    for dx in (-7,7):
        bench(b,x+dx,y,z,p,length=2.65)
    b.finish('River Run / courthouse seats')
    for dx,dy,pose,n,angle in ((-6.4,.2,'sit',4,1.57),(6.65,.12,'sit',2,1.57),
                               (-1,2,'walk',7,2.4),(-2.1,.9,'talk',6,2.1)):
        person('Registry steps / visitor',pose,n,x+dx,y+dy,z+(.47 if pose=='sit' else 0),angle)


def east_court(p):
    # The east curb of the street ends at x=155.6 and its public pavement
    # ends at 158.35. These two trading wings stand entirely beyond both.
    b=Batch()
    paved_court(b,160,222,-27,14,-.05,p)
    # Three doorways open to one long gallery with side returns, in a raised
    # passenger court joined flush to the original east-side pavement.
    b.box((159.2,-15,-.155),(1.8,12,.29),p['pavers'][2])
    for j in range(9):
        top=-.05-j*.15
        b.box((186,14.3+j*.34,(-3.55+top)/2),(11,.36,top+3.55),p['limestone'])
    b.finish('River Run / east booking court and quay stairs')
    warehouse=next(o for o in bpy.data.objects if o.name.startswith('West wharf / chart warehouse'))
    displace('East court / sailmakers arcade',warehouse,(-226,-9,-2.98),(182,-10,-.005),0,(.76,.86,.95))
    street_house('水路书局 / Waterway books','East court / tide tables and dispatch',208,-11,-.005,.94)
    for x in (171.6,192.4,215.7):
        lit_area('East arcade / eave wash',(x,3,3.8),(x,-2,1.2),2.3,.0004,(1,.70,.44))
    court_life(184,7,-.002,p)


def bridge_registry(p):
    # The original T junction ends at the footway y=-196. The colonnade
    # begins beyond the retained grass batter, well clear of the vehicle lanes.
    b=Batch()
    paved_court(b,6,81,-242,-207,-1.65,p)
    # A broad stair down from the south pavement to the registry forecourt.
    for j in range(11):
        top=-j*.147
        y=-196.51-j
        b.box((41,y,(top-3.66)/2),(8.8,1.03,top+3.66),p['limestone'])
        b.box((41,y+.46,top+.007),(8.76,.08,.014),p['bronze'])
    b.finish('River Run / Exchange Road civic court, paved stair landings')
    street_house('河运汇兑所 / Clearing house','Civic court / Port Registry',37,-222,-1.60,1.09)
    street_house('信平码头 / Bonded freight offices','Civic court / records annex',68,-224,-1.60,.91)
    court_life(36,-209.6,-1.60,p)
    for x in (26,39,51,65):
        lit_area('Registry / arcade lamp',(x,-208,4.3),(x,-215,1),3,.00062,(1,.66,.39))


def quay_station(p):
    # A narrow waterside landing continues from the end of the timber ramp;
    # the navigation centre remains more than 60 m from its outside fenders.
    b=Batch()
    def top(x):
        return .32-.45*max(0,min(1,(x-147.4)/40))
    for j in range(230):
        x=147.36+j*.208; end=x+.201
        shore_strip(b,x,end,.4,5.95,top(x),top(end),p['decks'][j%7])
    for j in range(12):
        x=148.45+j*4.10; y=near(x)
        for off in (1.12,5.17):
            b.beam((x,y+off,-5.5),(x,y+off,top(x)-.08),.22,p['alkali'],12)
        metal_beam(b,(x,y+.5,top(x)-.18),(x,y+5.85,top(x)-.18),.36,.31,p['steel'])
        b.box((x,y+5.82,-1.1),(.42,.28,2.65),p['wood'])
        if j%3==1:
            b.beam((x,y+4.9,top(x)),(x,y+4.9,top(x)+.43),.14,p['pier'],12)
            b.beam((x,y+4.9,top(x)+.42),(x,y+4.9,top(x)+.51),.23,p['steel'],12)
    b.finish('River Run / east pier, tidal piles and fenders')

    # The roof makes a recognizable civic silhouette, with daylight between
    # the two folded shells. No walls block the riverside pedestrian path.
    b=Batch()
    centre=159.2; cy=near(centre)-8.5
    grade=ground_reader()
    shell=mat('Luyin landing / patinated zinc roofs',(.105,.273,.25),.34,.61)
    timber=p['wood']
    for bay in range(8):
        x=centre-13.65+bay*3.9
        for side in (-1,1):
            y=cy+side*1.08
            footing=grade(x,y)
            b.box((x,y,footing+.075),(.56,.55,.18),p['coping'])
            b.box((x,y,(footing+4.11)/2),(.18,.22,4.11-footing),p['steel'])
            metal_beam(b,(x,y,3.03),(x,cy+side*2.94,4.62),.14,.21,timber)
        if bay in (1,3,5):
            bench(b,x,cy,grade(x,cy),p,length=2.5)
        if bay<7:
            for side in (-1,1):
                roof=[(x-.10,cy+side*.14,3.95),(x+3.99,cy+side*.14,3.95),
                      (x+3.99,cy+side*3.50,4.81),(x-.10,cy+side*3.50,4.81)]
                # Exteriors face up for both halves of the folded zinc canopy.
                prism(b,roof if side>0 else roof[::-1],.14,shell,timber)
                metal_beam(b,roof[2],roof[3],.102,.17,p['copper'])
            b.box((x+1.95,cy,3.80),(2.85,.07,.08),p['glow'])
    b.box((159.2,cy+3.44,4.68),(14,.16,.67),p['steel'])
    b.finish('River Run / East Pier passenger shelter, zinc gullwing roof')
    label('East Pier / illuminated fascia','东 埠   ·   EAST PIER',(159.2,cy+3.54,4.68),.43,(0,1,0),p['glow'])
    for x in (151.6,160.2,168.3):
        lit_area('East Pier / downlight',(x,cy,3.69),(x,cy+.2,.32),2,.00072,(1,.69,.38))
    for dx,dy,pose,n,angle in ((-9,2,'wait',3,.3),(-8.4,2.7,'talk',5,2),
                               (-3,1.2,'walk',1,1),(5.8,-.2,'wait',7,-.4),(7,1,'carry',4,2.8)):
        x=centre+dx
        person('East pier / evening passenger',pose,n,x,cy+dy,grade(x,cy+dy),angle)


def build(scene):
    section('东埠与登记院 / East pier and registry')
    p=palette()
    east_court(p)
    bridge_registry(p)
    quay_station(p)
    scene['River film / eastern extension']='East Pier, sailmakers court, Port Registry'
