"""Shielded architectural lighting of the north quay's commercial elevations."""
from math import cos, pi, radians, sin, tau

import bpy
from mathutils import Vector

from river_ward import north_front_east as east
from river_ward import north_front_west as west
from river_ward.common import Batch, mat, point, section


LIMESTONE=(1.0,.81,.60)
CLEAR_STONE=(1.0,.90,.74)
BRICK=(1.0,.73,.52)
ROOF=(.88,.90,.76)


def fluted(w,u,z,Z,r,p):
    rings=[]
    for t,scale in ((0,1.),(.12,1.035),(.68,.94),(1.,.83)):
        ring=[]
        for j in range(64):
            a=tau*j/64
            rad=r*scale*(1-.053*(1+cos(16*a)))
            ring.append(w.at(u+rad*cos(a),.98+rad*sin(a),z+(Z-z)*t))
        rings.append(ring)
    for base,upper in zip(rings,rings[1:]):
        for j in range(64):
            k=(j+1)%64
            w.b.face((base[j],base[k],upper[k],upper[j]),p['bone'])
    for height,width,depth in ((z-.29,1.38,.35),(z-.064,1.11,.16),
                               (Z+.071,1.12,.22),(Z+.34,1.59,.34)):
        w.box(u,.98,height,width,1.36 if width>1.3 else 1.12,depth,p['ashlar'])
    for sign in (-1,1):
        # Stone capitals have scrolls at each face of the abacus.
        w.rod((u+sign*.46,.56,Z+.20),(u+sign*.46,1.39,Z+.20),.17,p['sand'],16)


def principal_elevations():
    p=west.architecture.palette()
    b=Batch()
    bank=next(w for w in west.WINGS if w.street.startswith('清算银行'))
    f=west.Front(b,bank,0)
    span=f.span
    for h,depth,thick,m in ((5.35,2.68,.43,'ashlar'),(5.65,2.55,.17,'bone'),
                           (16.96,2.53,.47,'sand'),(17.35,2.73,.46,'ashlar'),
                           (17.73,2.92,.20,'chalk')):
        f.box(0,.53,h,span-.43,depth,thick,p[m])
    for j in range(1,bank.bays):
        u=(j/bank.bays-.5)*span
        fluted(f,u,5.95,16.47,.55,p)
        if j in (2,5):
            f.box(u,.60,5.10,1.13,1.60,.59,p['sand'])
    # A broad pediment frames the upper hall independently of the glass vault.
    half=span*.225
    for v in (.80,1.47):
        b.face((f.at(-half,v,17.81),f.at(half,v,17.81),f.at(0,v,20.43)),p['ashlar'])
    for sign in (-1,1):
        a,c=f.at(0,1.64,20.48),f.at(sign*half,1.64,17.82)
        b.beam(a,c,.18,p['bone'],8)
    for wing in (w for w in west.WINGS if w.street.startswith('图书商廊')):
        w=west.Front(b,wing,0)
        number=4 if w.span>39 else 3
        pitch=w.span/number
        for height,width,depth in ((5.36,2.11,.37),(11.91,1.72,.36),(12.21,1.98,.21)):
            w.box(0,.54,height,w.span-.19,width,depth,p['sand'])
        for j in range(number+1):
            u=(j/number-.5)*w.span
            if j==0: u+=.28
            if j==number: u-=.28
            w.box(u,.64,8.01,.82,1.41,5.06,p['ashlar'])
            w.box(u,.75,9.41,1.24,1.62,.31,p['chalk'])
            w.box(u,.66,5.83,1.19,1.47,.60,p['sand'])
        for j in range(number):
            u=-w.span/2+(j+.5)*pitch
            west.arch(w,u,1.47,9.53,pitch/2-.40,1.78,.47,p['bone'])
            for k in range(14):
                def arc(t):
                    a=pi*t/14
                    return u+(pitch/2)*cos(a),9.53+2.18*sin(a)
                a,h=arc(k)
                c,H=arc(k+1)
                b.face((w.at(a,1.09,h),w.at(c,1.09,H),w.at(c,1.09,11.94),w.at(a,1.09,11.94)),
                       p[wing.stone])
            for k in range(8):
                t=u-pitch*.42+k*(pitch*.84/7)
                w.rod((t,.88,5.46),(t,.88,6.36),.048,p['green'])
            w.box(u,.88,6.39,pitch-.72,.12,.095,p['brass'])
    return b.finish('North bund / clearing hall colonnade and upper library arches')


def project(b,name,foot,lens,target,watts,angle,color,housing,fixing):
    """The yoke holds a dark cylindrical snoot; only its inland end is open."""
    a,c=Vector(lens),Vector(target)
    direction=(c-a).normalized()
    body=a-direction*.15
    b.beam(foot,body,.055,fixing,8)
    b.beam(a-direction*.29,a,.109,housing,12)
    # Put the source beyond the opaque body. Narrow spots leave the canopy and
    # cornice borders dark between pools. The actual lamp faces away from water.
    origin=point(*(a+direction*.052))
    aim=point(*target)
    data=bpy.data.lights.new(name,'SPOT')
    data.color=color
    # Metered from camera 03 with the same twilight exposure and drum fill as
    # the existing south-bank photography. The bank and library are the civic
    # accents. Neutral office fronts and their bare rooms take less light.
    words=name.split(' / ')
    index=int(words[1].split('-')[0])
    anchor=index in (3,5,6,10,11)
    if words[0]=='North uplight':
        watts*=9.5 if anchor else (5.6 if index in (1,4,8,9,13,16) else 7.4)
    elif words[0]=='North cornice':
        watts*=7.8 if anchor else 5.5
    elif words[0] in ('North gable','North roof'):
        watts*=7.1 if anchor else 5.3
    data.energy=watts*1e-6
    data.spot_size=radians(angle)
    data.spot_blend=.88
    data.shadow_soft_size=.000042
    obj=bpy.data.objects.new(name,data)
    section().objects.link(obj)
    obj.location=origin
    obj.rotation_euler=(aim-origin).to_track_quat('-Z','Y').to_euler()
    obj.visible_volume_scatter=False
    # The separate luminaire mesh supplies the visible fitting. Its analytical
    # point source should not paint a second bare bulb on the glass or water.
    obj.visible_glossy=False


def balance_rooms():
    # The original office glass exposes a few directly viewed sampling lights.
    # Keep the actual interiors, their lampshades and the light on the rear wall.
    east_prefix=tuple('North quay / '+p.name.split(' / ')[1]+' / ' for p in east.BUILDING_PLOTS)
    for obj in bpy.context.scene.objects:
        if obj.type!='LIGHT':
            continue
        tag=obj.name.lower()
        eastern=obj.name.startswith(east_prefix)
        western=obj.name.startswith('West bund / ')
        if not (eastern or western):
            continue
        if ' / room' in tag or ' / entrance' in tag or 'quay arcade' in tag or 'shop' in tag:
            obj.data.energy*=.64 if ' / room' in tag else .75
            obj.visible_glossy=False
        elif ' / stonework' in tag:
            obj.visible_glossy=False


def elevation_lamps(b,left,right,n,front,roof,kind,skin,crown,idx,p):
    """The optical axes follow solid piers and spandrels, not the glass bays."""
    width=right-left
    pitch=width/n
    level=west.FLOOR
    brick=skin in ('brickwork','brick','clay','rose')
    stone=BRICK if brick else CLEAR_STONE if kind in ('customs','agency','hotel') else LIMESTONE
    # Every other structural bay receives a buried cross-throw washer. The
    # asymmetric offset avoids placing a row of luminaires on the central walk.
    columns=list(range(1,n,2))
    if n>=5 and n%2:
        columns.append(n)
    for j,col in enumerate(columns):
        pier=left+pitch*col
        inward=-1 if col>=n else 1 if (idx+j)%2 else -1
        pier=min(right-.32,max(left+.32,pier))
        x=pier-inward*min(1.83,pitch*.41)
        run=4.15 if kind in ('bank','guild','exchange','post') else 3.54
        y=front(x)-run
        b.box((x,y,level+.025),(.59,.48,.082),p[1])
        b.box((x,y+.05,level+.074),(.49,.34,.039),p[0])
        z=level+.19
        aim=(pier,front(pier)-.11,level+9.75+(j%2)*1.03)
        watts=(2600 if brick else 1870)*(1.13 if kind in ('bank','customs') else 1.)
        project(b,'North uplight / '+str(idx)+'-'+str(j),(x,y+.06,level+.06),
                (x,y,z),aim,watts,61 if len(columns)>2 else 68,stone,*p)

    # The row of small projectors below each cornice looks diagonally along the
    # pilasters. It lights their vertical faces and shade reveals from above.
    upper=[1] if n<=3 else list(range(1,n,3))
    if n>=5 and upper[-1]<n-1:
        upper.append(n-1)
    for j,col in enumerate(upper):
        pier=left+pitch*col
        across=1 if j%2==0 else -1
        x=min(right-.56,max(left+.56,pier-across*2.16))
        y=front(x)
        a=(x,y-.20,level+roof-.45)
        c=(x,y-1.14,level+roof-.69)
        aim=(pier+.23,front(pier+.23)-.14,level+roof-7.35)
        project(b,'North cornice / '+str(idx)+'-'+str(j),a,c,aim,
                1130 if brick else 830,63,stone,*p)

    # Put the accent on the architecture that breaks the street silhouette.
    # The opposite roof slope and the neighbouring plain party walls stay dark.
    centre=(left+right)/2
    def roof_light(x,reach,sideway,height,watts,cone,tone):
        y=front(x)
        # A short shoe sits on the outside of the parapet coping and throws
        # across the setback roof. Its inside beam does not point over the river.
        foot=(x,y-.16,level+roof+.61)
        source=(x,y-.11,level+roof+.96)
        target=(x+sideway,front(x+sideway)+reach,level+roof+height)
        project(b,'North roof / '+str(idx),foot,source,target,watts,cone,tone,*p)
    if crown=='corner':
        x=right-5.45
        for side in (-1,1):
            roof_light(x+side*3.76,3.31,-side*2.28,6.1,1620,72,LIMESTONE)
    elif crown=='signal':
        x=left+4.6 if kind=='customs' else right-4.6
        for side in (-1,1):
            roof_light(x+side*2.62,2.79,-side*.94,4.8,820,64,CLEAR_STONE)
    elif crown in ('pediment','gables'):
        for side in (-1,1):
            x=centre+side*width*.30
            # Gables are built directly above the river-facing facade. Use a
            # raking side throw across the relief from the projecting cornice.
            y=front(x)
            project(b,'North gable / '+str(idx), (x,y-.21,level+roof-.23),
                    (x,y-1.04,level+roof+.01),
                    (centre+side*width*.14,front(centre+side*width*.14)-.04,level+roof+1.53),
                    415 if brick else 275,64,stone,*p)
    elif crown in ('mansard','barrel','lantern','northlight'):
        for side in (-1,1):
            x=centre+width*.31*side
            shift=-side*width*.116
            reach,height=3.15,2.73
            if crown=='lantern' and idx<len(west.WINGS):
                reach=.26*(west.back_y(x+shift)-front(x+shift))
                height=1.22
            elif crown=='northlight' or (crown=='lantern' and idx>=len(west.WINGS)):
                depth=east.BUILDING_PLOTS[idx-len(west.WINGS)].depth
                reach=depth*(.32 if crown=='northlight' else .37)+.4
                height=2.46 if crown=='northlight' else 2.34
            roof_light(x,reach,shift,height,
                       510 if crown=='mansard' else 665,69,ROOF)
    if idx==3:
        for col in (1,3,5):
            x=left+pitch*col
            y=front(x)
            project(b,'North capital / '+str(idx),(x-.47,y-1.07,level+5.72),
                    (x-.39,y-1.71,level+5.90),(x+.10,front(x+.1)-1.27,level+13.41),
                    1360,48,LIMESTONE,*p)
    if idx in (5,6):
        count=4 if width>39 else 3
        for j in range(count):
            x=left+width*(j+.5)/count
            pier=left+width*(j+.09)/count
            project(b,'North library soffit / '+str(idx),(x,front(x)-1.06,level+11.98),
                    (x-.15,front(x)-1.58,level+11.74),(pier,front(pier)-.74,level+8.07),
                    1220,78,CLEAR_STONE,*p)


def build():
    if bpy.data.collections.get('南埠 / 北岸立面照明 / Bund elevation lamps'):
        raise ValueError('Run the north elevation lighting stage once on the newly built banks.')
    section('北岸立面照明 / Bund elevation lamps')
    balance_rooms()
    principal_elevations()
    housing=mat('Bund lighting / louvred black bronze',(.045,.053,.046),.54,.64)
    fixing=mat('Bund lighting / patinated fixing',(.149,.160,.135),.55,.58)
    hardware=Batch()
    for i,w in enumerate(west.WINGS):
        roof=5.27+(w.floors-1)*(3.98 if w.use=='bank' else 3.78)
        elevation_lamps(hardware,w.a,w.b,w.bays,west.front_y,roof,w.use,w.stone,w.crown,i,(housing,fixing))
    for i,p in enumerate(east.BUILDING_PLOTS,len(west.WINGS)):
        roof=5.46+(p.floors-1)*(3.78 if p.use in ('exchange','merchant','customs') else 3.59)
        elevation_lamps(hardware,p.left,p.right,p.bays,east.front_at,roof,p.use,p.skin,p.crown,i,(housing,fixing))
    ob=hardware.finish('North bund / shielded masonry washers, yokes and coping shoes')
    total=sum(o.type=='LIGHT' for o in section().objects)
    ob['Architectural lights']=total
    print('NORTH QUAY ELEVATION LIGHTS',total,flush=True)
