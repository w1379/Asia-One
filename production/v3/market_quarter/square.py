"""A paved market square and the bookshop across its raised pedestrian crossing."""
from math import cos, radians, sin, sqrt, tau
import random

import bpy
from mathutils import Matrix, Vector

from market_quarter.common import Batch, collection, frame, material


# Surveyed from the long edge of the original footway (106.34 m by -4.17 m).
DATUM = frame(8.0674, 1.041, .00186, -.03919)
TREES = [(-20.5,-2.6,.97), (10.3,5.8,1.04), (-28.5,10.8,1.15), (23.7,14.8,1.02)]


def ground(y):
    return .019 + max(0, min(1, (-8.2-y)/1.72))*.078


def pavers():
    b = Batch()
    rng = random.Random(5314)
    joints = material('grey sand joints', (.142,.137,.124), .91, grain=.024)
    limestone = [material('flamed granodiorite %d'%i,
                          (.30*k,.272*k,.225*k), .81, grain=.018)
                 for i,k in enumerate((.84,.93,.98,1.0,1.07,1.12))]
    bullnose = material('sawn basalt band', (.132,.153,.151), .68, grain=.04)
    iron = material('drain castings', (.086,.099,.092), .56, .52)
    bronze = material('brushed bronze survey inlay', (.40,.265,.112), .45, .64)
    dark = material('slots and inspection recess', (.033,.038,.033), .91)
    m, d = -43, 31
    ymin, ymax = -9.92, 18.20
    for y0,y1 in ((ymin,-8.2),(-8.2,ymax)):
        b.face([(m,y0,ground(y0)-.006), (d,y0,ground(y0)-.006),
                (d,y1,ground(y1)-.006), (m,y1,ground(y1)-.006)], joints)
    # Long joints are staggered and interrupted by darker transverse survey courses.
    row, y = 0, ymin
    while y < ymax-.001:
        top = min(ymax,y+.66)
        x = m
        while x < d-.001:
            length = rng.choice((.88,1.10,1.34)) if x>m else (.52 if row%2 else 1.10)
            end = min(d,x+length)
            x0,x1,y0,y1 = x+.003,end-.003,y+.003,top-.003
            if x1>x0 and y1>y0:
                b.face([(x0,y0,ground(y0)), (x1,y0,ground(y0)),
                        (x1,y1,ground(y1)), (x0,y1,ground(y1))],
                       bullnose if row in (0,15,41) else rng.choices(limestone,(1,2,4,6,3,1))[0])
            x = end
        y,row = top,row+1
    # Channel at the gutter consists of individually liftable slotted covers.
    for station in range(-39,31,5):
        yy = -9.45
        z = ground(yy)+.009
        b.box((station,yy,z),(.82,.27,.018),iron)
        for i in range(15):
            b.box((station-.348+i*.049,yy,z+.010),(.017,.172,.003),dark)
    for x,y in ((-12.8,1.3), (1.2,-1.9), (18.3,2.2), (-31,7.4)):
        z=ground(y)
        b.box((x,y,z+.004),(.84,.65,.011), iron)
        b.box((x,y,z+.011),(.77,.58,.009),bullnose)
        for dx in (-.32,.32):
            for dy in (-.22,.22):
                b.beam((x+dx,y+dy,z+.013),(x+dx,y+dy,z+.019),.016,bronze,8)
        for j in range(7):
            b.box((x-.22+j*.073,y,z+.017),(.008,.34,.002),iron)
        b.box((x,y-.20,z+.017),(.34,.017,.003),bronze)
    # A shallow raised lip contains the back edge of the square. Leave access routes
    # out of the plaza at both ends and opposite the lobby.
    for x in range(-42,31,2):
        if min(abs(x+.95-gap) for gap in (-27,17)) > 2.1:
            b.box((x+.95,ymax,ground(ymax)-.115),(1.89,.24,.26),bullnose)
    for x in (m,d):
        b.box((x,4.1,-.16),(.16,28.1,.36),joints)
    return b.finish('Square / granite courses, trench drains and utility lids',DATUM)


def tapered(b,a,c,r0,r1,mat,segments=8):
    a,c=Vector(a),Vector(c)
    axis=(c-a).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    directions=[u*cos(tau*i/segments)+v*sin(tau*i/segments) for i in range(segments)]
    pts=[origin+d*radius for origin,radius in ((a,r0),(c,r1)) for d in directions]
    loops=[(i,(i+1)%segments,segments+(i+1)%segments,segments+i) for i in range(segments)]
    b.solid(pts,loops,mat)


def tree(which,x,y,scale):
    rng=random.Random(852+which*157)
    wood=material('serviceberry / silver bark',(.20,.167,.122),.89,grain=.054)
    twig=material('serviceberry / current shoots',(.162,.111,.060),.78)
    greens=[material('serviceberry / foliage %s'%i,rgb,.67)
            for i,rgb in enumerate(((.081,.164,.049),(.108,.205,.057),(.141,.24,.067),
                                    (.068,.126,.038),(.183,.243,.079)))]
    for mat in greens:
        shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        shader.inputs['Subsurface Weight'].default_value=.065
        shader.inputs['Subsurface Scale'].default_value=.000018
    b=Batch()
    def foliage(p, heading):
        # Ribbed, slightly cupped oval blades sit in opposing pairs along the shoot.
        L=rng.uniform(.078,.146)
        side=Vector((-sin(heading),cos(heading),rng.uniform(-.3,.3))).normalized()
        long=Vector((cos(heading),sin(heading),rng.uniform(-.63,.83))).normalized()
        tip=p+long*L
        mid=p+long*L*.53
        w=L*rng.uniform(.22,.29)
        keel=mid+Vector((0,0,.009))
        m=rng.choices(greens,(3,5,3,4,1))[0]
        b.solid((p,p+long*L*.24+side*w*.69,mid+side*w,tip,
                 mid-side*w,p+long*L*.24-side*w*.69,keel),
                ((0,1,2,6),(2,3,6),(3,4,6),(4,5,0,6)),m)
    for stem in range(4):
        angle=tau*(stem+rng.random()*.4)/4
        u=Vector((cos(angle),sin(angle),0))
        foot=u*.09
        fork=u*rng.uniform(.20,.51)+Vector((0,0,rng.uniform(1.65,2.28)))
        knee=foot.lerp(fork,.53)-u*.10
        tapered(b,foot,knee,.081,.064,wood,11)
        tapered(b,knee,fork,.064,.049,wood,10)
        for tier in range(4):
            a=angle+rng.uniform(-1.32,1.32)
            run=rng.uniform(.65,1.26)*(1-.10*tier)
            node=fork+Vector((run*cos(a),run*sin(a),.20+tier*.45+rng.random()*.26))
            tapered(b,fork,node,.043-.003*tier,.025,wood)
            for arm in range(4):
                theta=a+(arm-1.5)*.58+rng.uniform(-.15,.15)
                width=rng.uniform(.45,.88)
                end=node+Vector((width*cos(theta),width*sin(theta),rng.uniform(.34,.72)))
                tapered(b,node,end,.022,.011,wood)
                for j in range(6):
                    az=theta+rng.uniform(-1.8,1.8)
                    base=node.lerp(end,(j+1)/7)
                    reach=rng.uniform(.34,.66)
                    tip=base+Vector((cos(az)*reach,sin(az)*reach,rng.uniform(.13,.47)))
                    tapered(b,base,tip,.0075,.0025,twig,6)
                    for side in (-1,1):
                        az2=az+side*rng.uniform(.54,1.3)
                        spur=tip+Vector((cos(az2)*.26,sin(az2)*.26,rng.uniform(-.04,.22)))
                        tapered(b,tip,spur,.003,.0009,twig,5)
                        for k in range(5):
                            foliage(tip.lerp(spur,(k+.35)/5),az2+(1 if k%2 else -1)*1.04)
                    for k in range(8):
                        foliage(base.lerp(tip,(k+.6)/8),az+(1 if k%2 else -1)*1.08)
    trans=DATUM @ Matrix.Translation((x,y,ground(y)+.01)) @ Matrix.Diagonal((scale,scale,scale,1))
    b.finish('Square / serviceberry %02d — branches and individual leaves'%(which+1),trans)


def planting():
    b=Batch()
    iron=material('tree grate / patinated iron',(.105,.126,.123),.66,.54)
    soil=material('root bed / dark mulch',(.059,.043,.030),.96,grain=.07)
    stone=material('honed edge of planting bed',(.31,.322,.296),.68,grain=.03)
    ash=material('oiled ash slats',(.295,.179,.081),.60,grain=.09)
    for i,(x,y,scale) in enumerate(TREES):
        bed_top=.045 if i%2==0 else .37
        # Opaque mulch covers the pavers below the open radial grille or seat rim.
        b.box((x,y,bed_top),(2.46,1.85,.045),soil)
        for sign in (-1,1):
            b.box((x,y+sign*.98,(bed_top+.042)*.5),(2.64,.12,bed_top+.042),stone)
            b.box((x+sign*1.28,y,(bed_top+.042)*.5),(.1,1.86,bed_top+.042),stone)
        if i%2:
            for j in range(4):
                b.box((x,y-.84-j*.09,.464),(2.76,.075,.071),ash)
        else:
            for j in range(-15,16):
                dx=j*.077
                hole=sqrt(max(0,.29**2-dx**2))
                for sign in (-1,1):
                    b.box((x+dx,y+sign*(.88+hole)*.5,.076),(.018,.88-hole,.029),iron)
            for dx in (-.67,.67):
                b.box((x+dx,y,.068),(.044,1.8,.038),iron)
        tree(i,x,y,scale)
    b.finish('Square / stone tree pits, grates and public seats',DATUM)


def book_walk():
    b=Batch()
    rng=random.Random(470)
    stones=[material('arcade basalt '+str(i),(.197*k,.216*k,.202*k),.76,grain=.035)
            for i,k in enumerate((.91,.98,1.03,1.10))]
    edge=material('arcade kerbstone',(.37,.363,.319),.73,grain=.04)
    bedding=material('charcoal mortar',(.089,.097,.090),.87)
    paint=material('crosswalk ceramic grit',(.65,.638,.509),.77,grain=.024)
    brass=material('guide / sandstone',(.426,.323,.168),.69,grain=.023)
    tar=material('raised crossing asphalt',(.096,.102,.101),.92,grain=.031)
    y0,y1=-40.1,-22.4
    floor=-.192
    b.box((1,(y0+y1)/2,floor-.095),(62,y1-y0,.18),bedding)
    for row in range(25):
        a=y0+row*(y1-y0)/25
        end=a+(y1-y0)/25
        x=-30
        while x<31.99:
            length=.55 if x==-30 and row%2==0 else 1.08
            nxt=min(32,x+length)
            b.face(((x+.004,a+.004,floor),(nxt-.004,a+.004,floor),
                    (nxt-.004,end-.004,floor),(x+.004,end-.004,floor)),rng.choice(stones))
            x=nxt
    for x in range(-30,32):
        b.box((x+.5,y1,floor-.032),(.993,.30,.074),edge)
    # The original asphalt is a tilted strip. Rise from it on both approaches
    # and slope across the table to meet the different left and right footway levels.
    def street_z(x,y):
        return -.218 + .00016*x - .0036*(y+17)
    def table_z(y):
        return floor+.01+(y-y1)/(-11.30-y1)*(.146-floor-.01)
    cx=-18
    for a,end in ((cx-6.4,cx-2.45),(cx-2.45,cx+2.45),(cx+2.45,cx+6.4)):
        pts=[]
        for x,y in ((a,y1),(end,y1),(end,-11.3),(a,-11.3)):
            z=table_z(y) if abs(x-cx)<3 else street_z(x,y)+.006
            pts.append((x,y,z))
        b.face(pts,tar)
    for i in range(11):
        y=y1+.28+i*.97
        b.face([(x,yy,table_z(yy)+.003) for x,yy in
                ((cx-1.86,y),(cx+1.86,y),(cx+1.86,y+.46),(cx-1.86,y+.46))],paint)
    # Brass-coloured blister fields signal the transition onto this pedestrian table.
    for y,z in ((y1-.50,floor+.007),(-10.3,.092)):
        for i in range(7):
            x=cx+(i-3)*.42
            b.box((x,y,z),(.414,.52,.013),brass)
            for j in range(5):
                for k in range(6):
                    base=(x+(j-2)*.074,y+(k-2.5)*.079,z+.006)
                    b.beam(base,(base[0],base[1],base[2]+.005),.014,brass,8)
    b.finish('Bookshop / promenade, raised crossing and warning blocks', DATUM)


def lanterns():
    b=Batch()
    coat=material('streetlight / grey-green enamel',(.084,.156,.145),.43,.37)
    collar=material('streetlight / bronze collar',(.35,.242,.13),.44,.61)
    lens=material('streetlight / opal lens',(.74,.73,.60),.35)
    shader=next(n for n in lens.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Emission Color'].default_value=(1,.81,.59,1)
    shader.inputs['Emission Strength'].default_value=2.4
    # Low pools mark the edges of the court. Their sources and electrical access
    # covers are visible at eye level while the sightline to the shop stays open.
    for x,y,z,h in ((-14.5,2.4,.02,3.75),(17.1,3.2,.02,3.75),(-14,-24.6,-.19,3.40),
                    (18.7,-27.1,-.19,3.40),(-35.5,6.9,.02,3.75)):
        for lo,hi,r,mat in ((0,.08,.165,collar),(.06,.56,.094,coat),(.50,h-.15,.056,coat),
                            (h-.32,h-.20,.066,collar)):
            b.beam((x,y,z+lo),(x,y,z+hi),r,mat,16)
        b.beam((x,y,z+h-.16),(x+.42,y,z+h),.047,coat,12)
        b.box((x+.47,y,z+h),(.69,.225,.117),coat)
        b.box((x+.47,y,z+h-.064),(.59,.17,.024),lens)
        light=bpy.data.lights.new('Market / public lamp','AREA')
        light.shape='DISK'
        light.size=.00040
        light.energy=.00016
        light.color=(1,.83,.65)
        ob=bpy.data.objects.new(light.name,light)
        collection().objects.link(ob)
        ob.rotation_euler=DATUM.to_quaternion().to_euler()
        ob.location=DATUM@Vector((x+.47,y,z+h-.083))
    b.finish('Square / cantilever lanterns and opaline optics',DATUM)


def directory():
    from market_quarter.stalls import inscription
    b=Batch()
    enamel=material('directory / bottle green enamel',(.055,.15,.129),.46,.26)
    ivory=material('directory / ceramic ivory',(.73,.74,.615),.68)
    brass=material('directory / brass cap',(.389,.289,.141),.45,.65)
    red=material('directory / oxide red',(.525,.172,.087),.65)
    loc=DATUM @ Matrix.Translation((-13.20,2.91,.021)) @ Matrix.Rotation(radians(106),4,'Z')
    for x in (-.49,.49):
        b.box((x,0,.999),(.046,.095,1.998),brass)
        b.box((x,0,.025),(.17,.21,.05),enamel)
    b.box((0,0,1.214),(.99,.083,1.55),enamel)
    b.box((0,-.047,1.213),(.858,.009,.566),ivory)
    # Tower footprints and their east-west street. The red dot is the user's position.
    for x,z,w,h in ((-.296,1.36,.126,.15),(.007,1.36,.16,.166),(.299,1.34,.147,.17),
                    (-.265,1.043,.163,.081),(.042,1.044,.115,.078),(.306,1.041,.164,.09)):
        b.box((x,-.054,z),(w,.006,h),enamel)
    b.box((-.040,-.055,1.22),(.722,.006,.014),brass)
    b.beam((.118,-.059,1.255),(.118,-.063,1.255),.022,red,14)
    b.finish('Square / glazed market directory',loc)
    for label,text,z,size,m in (
            ('court','街 心 市 集',1.759,.178,ivory),('court English','MARKET COURT',1.579,.084,ivory),
            ('books','书店     /     工坊',.782,.080,ivory),('map legend','BOOKS      /      PRINT WORKS',.685,.040,ivory),
            ('survey','ASIA ONE    ·    X 8.05',.547,.044,ivory)):
        inscription(loc,label,text,(0,-.049,z),(1,0,0),size,m)


def build():
    pavers()
    planting()
    book_walk()
    lanterns()
    directory()
