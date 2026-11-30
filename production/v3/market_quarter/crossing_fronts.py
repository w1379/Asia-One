"""Three occupied buildings at the junction, registered to the original walls."""
import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector

from market_quarter import crossing_street, facades
from market_quarter.common import Batch, material
from market_quarter.stalls import resident


def palette():
    p = facades.palette()
    p.update({
        'blue': material('crossing / petrol blue enamel', (.051,.158,.193), .37,.34,.12),
        'chalk': material('crossing / glazed milk tile', (.64,.629,.49), .37,.07,.11),
        'ochre': material('crossing / ochre line paint', (.72,.397,.089), .49,.19),
        'clay': material('crossing / iron red terracotta', (.40,.168,.100), .72,.02,.12),
        'alum': material('crossing / anodised silver', (.445,.475,.449), .32,.68),
        'rubber': material('crossing / cycle tyre rubber', (.033,.039,.037), .79),
    })
    return p


def rim(b, x, y, z, r, radius, mat, count=32):
    for i in range(count):
        a=math.tau*i/count
        c=math.tau*(i+1)/count
        b.beam((x+r*math.cos(a),y,z+r*math.sin(a)),
               (x+r*math.cos(c),y,z+r*math.sin(c)),radius,mat,6)


def bicycle(b,x,y,z,p,coat):
    """Standard 700 mm wheels, double triangle, forks and transmission."""
    def rod(a,c,r,mat):
        b.beam((x+a[0],y+a[1],z+a[2]),(x+c[0],y+c[1],z+c[2]),r,mat,8)
    for hub in (-.51,.51):
        rim(b,x+hub,y,z+.355,.333,.027,p['rubber'])
        rim(b,x+hub,y,z+.355,.307,.014,p['alum'])
        for i in range(16):
            a=math.tau*i/16
            rod((hub,(-1 if i%2 else 1)*.029,.355),
                (hub+.303*math.cos(a),0,.355+.303*math.sin(a)),.0031,p['alum'])
        rod((hub,-.052,.355),(hub,.052,.355),.029,p['dark'])
    crank=(-.055,0,.32)
    saddle=(-.19,0,.83)
    head=(.35,0,.79)
    for start,end,r in ((saddle,head,.023),(head,crank,.025),(crank,saddle,.021)):
        rod(start,end,r,coat)
    for side in (-.048,.048):
        rear=(-.51,side,.355)
        rod(rear,crank,.012,coat)
        rod(rear,saddle,.012,coat)
        rod((.51,side,.355),head,.014,coat)
    rod(saddle,(-.215,0,.958),.013,p['alum'])
    b.box((x-.22,y,z+.969),(.207,.115,.047),p['rubber'])
    rod(head,(.324,0,.953),.016,p['alum'])
    rod((.324,0,.953),(.388,0,.967),.018,p['alum'])
    rod((.388,-.238,.967),(.388,.238,.967),.015,p['dark'])
    rim(b,x-.055,y+.044,z+.32,.095,.011,p['alum'],18)
    rod((-.51,.048,.40),(-.055,.048,.419),.006,p['dark'])
    rod((-.51,.048,.316),(-.055,.048,.223),.006,p['dark'])
    for side in (-1,1):
        at=-.055+side*.10
        rod((-.055,side*.079,.32),(at,side*.079,.32+side*.107),.012,p['alum'])
        b.box((x+at,y+side*.102,z+.32+side*.107),(.065,.084,.022),p['rubber'])


def shop_shell(b, wall, x, width, ground, name, english, p, color):
    z=ground
    back,front=.14,3.15
    b.box((x,1.66,z-.08),(width+.32,3.45,.36),p['limestone'])
    b.box((x,back,z+2.06),(width,.25,3.92),p['linen'])
    b.box((x,1.65,z+3.98),(width+.17,3.32,.18),p['chalk'])
    for end in (-1,1):
        b.box((x+end*(width-.16)*.5,1.65,z+2.05),(.18,3.22,3.92),color)
    bay=(width-.25)/5
    for i in range(5):
        u=x+(i-2)*bay
        v=front-.68 if i==1 else front
        left,right=u-bay*.5,u+bay*.5
        for xx in (left,right):
            b.box((xx,v,z+2.00),(.072,.13,3.87),p['dark'])
            if i==1:
                b.face(((xx,v,z+.12),(xx,front,z+.12),(xx,front,z+3.90),(xx,v,z+3.90)),p['glass'])
        b.face(((left,v,z+.12),(left,v,z+3.90),(right,v,z+3.90),(right,v,z+.12)),p['glass'])
        b.box((u,v,z+2.78),(bay,.12,.080),p['alum'])
        if i==1:
            b.box((u,v,z+1.48),(.069,.12,2.66),p['dark'])
            for sign in (-1,1):
                h=u+sign*.12
                b.beam((h,v+.12,z+.93),(h,v+.12,z+1.57),.019,p['alum'])
                for high in (.97,1.52):
                    b.beam((h,v+.015,z+high),(h,v+.12,z+high),.012,p['alum'])
    b.box((x,front-.08,z+4.52),(width+.27,.42,.98),color)
    b.box((x,front+.14,z+4.955),(width+.33,.055,.09),p['alum'])
    facades.inscription(wall,name,(x-.18*width,front+.141,z+4.48),.75,p['ink'])
    facades.inscription(wall,english,(x+.22*width,front+.141,z+4.47),.45,p['ink'])
    for u in (x-.26*width,x+.26*width):
        b.box((u,1.68,z+3.85),(width*.34,.16,.075),p['strip'])
        facades.wash(wall,(u,1.78,z+3.76),width*.32,150)
    # Level with the entrance sill, the ramp falls about 20 cm over three
    # metres to the surveyed outside paving. It clears the folding canopies.
    u=x-bay
    left,right=u-1.58,u+1.58
    b.solid(((left,3.37,z+.10),(right,3.37,z+.10),(right,6.42,z-.11),(left,6.42,z-.11),
             (left,3.37,z-.21),(right,3.37,z-.21),(right,6.42,z-.21),(left,6.42,z-.21)),
            ((0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)),p['limestone'])


def bicycle_workshop(wall,p):
    # The podium on the east face slopes from -0.30 to -0.14 in this frame.
    x,ground,width=8.2,-.13,24.8
    b=Batch()
    shop_shell(b,wall,x,width,ground,'自行车工房','CYCLE SERVICE',p,p['blue'])
    # Folded sheet-metal canopy over the display window. Seven transverse
    # steel tees return the load from the folds to the original concrete.
    for i in range(7):
        a=x-width/2+i*width/7
        mid=a+width/14
        end=a+width/7
        for u,v,za,zb in ((a,mid,3.55,3.90),(mid,end,3.90,3.55)):
            pts=((u,3.18,za+.19),(v,3.18,zb+.19),(v,4.90,zb),(u,4.90,za))
            b.face(pts,p['blue'])
            b.face(((u,4.90,za),(v,4.90,zb),(v,4.90,zb-.11),(u,4.90,za-.11)),p['ochre'])
        b.beam((mid,.15,5.58),(mid,4.82,3.91),.036,p['alum'])
        b.box((mid,.09,5.60),(.26,.19,.38),p['dark'])
    for i,xx in enumerate((x-9.6,x+.34,x+4.63,x+9.38)):
        b.box((xx,1.72,ground+.265),(2.63,.85,.31),p['oak'])
        for dx in (-.52,.52):
            b.box((xx+dx,1.72,ground+.451),(.28,.20,.08),p['dark'])
        bicycle(b,xx,1.72,ground+.43,p,(p['clay'],p['blue'],p['ochre'],p['green'])[i])
        b.box((xx+.86,2.055,ground+.54),(.34,.04,.18),p['chalk'])
    # Bench, rim hooks and standing bins behind the display bikes.
    for xx in (x-9.2,x+.4,x+6.6):
        b.box((xx,.72,ground+.98),(4.16,.90,.13),p['oak'])
        for end in (-1,1):
            b.box((xx+end*1.84,.74,ground+.57),(.11,.73,.85),p['dark'])
        b.box((xx,.37,ground+2.17),(4.16,.12,1.92),p['blue'])
        for i in range(3):
            uu=xx+(i-1)*1.0
            b.box((uu,.54,ground+2.74),(.11,.31,.10),p['alum'])
            rim(b,uu,.69,ground+2.43,.29,.019,p['alum'])
        for i in range(4):
            b.box((xx+(i-1.5)*.73,.78,ground+.38),(.63,.56,.52),
                  p['oak'] if i%3 else p['clay'])
    b.finish('Junction / cycle workshop and folded street canopy',wall.matrix)


def clear_workshop_obstructions(wall):
    # The original low-polygon tree is a single unconnected 5-sided crown
    # which grows straight through the new public entrance and awning.
    forest=next(o for o in bpy.context.scene.objects if o.name.startswith('Urban forest and basins  /  03'))
    inv=wall.matrix.inverted()@forest.matrix_world
    indices=tuple(range(20663,20678))
    for i in indices:
        f=forest.data.polygons[i]
        q=inv@f.center
        if forest.data.materials[f.material_index].name!='City / Canopy 5' or not (2<q.x<10 and -1<q.y<7 and 4<q.z<11):
            raise ValueError('Workshop tree no longer matches the original entrance obstruction')
    bm=bmesh.new()
    bm.from_mesh(forest.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in indices],context='FACES')
    bm.to_mesh(forest.data)
    bm.free()
    forest.data.update()

    # This 159 m boulevard panel had pooled sodium lighting baked onto it.
    # Use the same actual asphalt as the junction continuation behind it.
    road=next(o for o in bpy.context.scene.objects if o.name.startswith('Road and walking network  /  03'))
    f=road.data.polygons[11379]
    if road.data.materials[f.material_index].name!='City / Boulevard / sodium pools':
        raise ValueError('Unexpected material on workshop boulevard')
    asphalt=crossing_street.shade('workshop boulevard asphalt',(.077,.087,.089),.79,.035,.018)
    # Old city meshes are written in kilometres; the new street meshes have
    # metre-scale local coordinates. Match the physical aggregate size.
    noise=next(n for n in asphalt.node_tree.nodes if n.type=='TEX_NOISE')
    noise.inputs['Scale'].default_value=1000/.018
    road.data.materials.append(asphalt)
    f.material_index=len(road.data.materials)-1
    return road


def boulevard_markings(road):
    cs=crossing_street
    b=Batch()
    mat=cs.finishes()
    to_mesh=road.matrix_world.inverted()@cs.DATUM
    from_mesh=to_mesh.inverted()
    down=(to_mesh.to_3x3()@Vector((0,0,-1))).normalized()
    def point(a,n):
        x,y=cs.xy(a,n)
        hit,pos,_,_=road.ray_cast(to_mesh@Vector((x,y,2)),down)
        if not hit:
            raise ValueError('Workshop approach lane left the original boulevard')
        old=(from_mesh@pos).z
        if a>=-57:
            # Follow the feather into the crowned 11 roadway, including the
            # original surface where it rises above the new mesh.
            blend=max(0,min(1,(-a-45)/12))
            new=cs.road_z(x,y)
            new+=(max(-.31+.0043*y-.00033*x,-.4)-new+.002)*blend
            old=max(old,new)
        return (x,y,old+.008)
    for a in range(-151,-42):
        stripes=[(-.14,.048,'gold'),(.14,.048,'gold')]
        if (-a)%8<3:
            stripes.extend(((-6.0,.058,'white'),(6.0,.058,'white')))
        for mid,width,colour in stripes:
            b.face([point(aa,nn) for aa,nn in
                    ((a,mid-width),(a+1,mid-width),(a+1,mid+width),(a,mid+width))],mat[colour])
    b.finish('Junction / boulevard centre and lane lines past the workshop',cs.DATUM)


class Forecourt:
    """Slope between the measured podium, boulevard and finished junction."""
    def __init__(self,wall):
        self.to_wall=wall.matrix.inverted()@crossing_street.DATUM

    def far(self,t):
        return self.to_wall@Vector(crossing_street.corner_point(-1,1,50,26.88*(1-t)))

    def far_at_x(self,u):
        # The far border coincides with the western edge of the crossing's
        # north footway; its elevation follows the actual double crossfall.
        lo,hi=self.far(0),self.far(1)
        f=max(0,min(1,(u-lo.x)/(hi.x-lo.x)))
        return self.far(f)

    def level(self,u,v):
        curb=18.03-.0957*v
        a=max(0,min(1,(u-curb+4)/4))
        a=a*a*(3-2*a)
        civic=-.187-.00602*u
        shoulder=-.207+.0105*u+.00055*v+.115
        z=civic+(shoulder-civic)*a
        end=self.far_at_x(u)
        t=max(0,min(1,(v-10)/(end.y-10)))
        return z+(end.z-z)*t*t*(3-2*t)

    def point(self,t,row):
        e=self.far(t)
        start_x=-13.0+33.84*t
        u=start_x+(e.x-start_x)*row
        v=3.36+(e.y-3.36)*row
        return (u,v,self.level(u,v))


def paving(b,court,p):
    rng=random.Random(6172)
    clay=[material('cycle forecourt / fired clinker '+str(i),
                  (.30*k,.216*k,.152*k),.83,.02,.028) for i,k in enumerate((.86,.93,.98,1.04,1.12))]
    dark=material('cycle forecourt / blue basalt setts',(.151,.178,.177),.74,.03,.034)
    joint=material('cycle forecourt / mineral joints',(.102,.099,.089),.91)
    pale=material('cycle forecourt / buff stone edging',(.391,.356,.280),.76,.02,.046)
    def tile(a,bx,c,d,mat):
        b.face((court.point(a,c),court.point(bx,c),court.point(bx,d),court.point(a,d)),mat)
    for row in range(46):
        v0,v1=row/46,(row+1)/46
        points=[0.]+[(k+.50*(row%2))/46 for k in range(1,46)]+[1.]
        for i,(a,d) in enumerate(zip(points,points[1:])):
            # The dark extruded mortar sits in the same tessellated skin as
            # the paving, with no second plane below the compound ramp.
            tile(a,d,v0,v0+.00019,joint)
            tile(a,a+.00018,v0+.00019,v1,joint)
            if i>=44 or row==45:
                mat=pale
            elif i>=37 or row in (0,7,8):
                mat=dark
            else:
                mat=rng.choice(clay)
            tile(a+.00018,d,v0+.00019,v1,mat)
    for side in (0,1):
        for j in range(46):
            left,right=court.point(side,j/46),court.point(side,(j+1)/46)
            b.face((left,right,(right[0],right[1],right[2]-.80),(left[0],left[1],left[2]-.80)),dark)
    # Liftable channel drain in the door apron, with individual latch holes.
    for i in range(12):
        u=-4+i*1.85
        v=6.78
        z=court.level(u,v)
        b.box((u,v,z+.005),(1.80,.11,.016),p['alum'])
        b.box((u,v,z+.014),(1.71,.028,.006),p['rubber'])
        for end in (-.84,.84):
            b.box((u+end,v+.034,z+.014),(.042,.017,.005),p['dark'])


def hoop(b,x,y,z,p):
    # One bent tube, with a 90 mm radius at each of the shoulders.
    feet=(-.45,.45)
    for dx in feet:
        b.box((x+dx,y,z+.018),(.185,.157,.032),p['dark'])
        b.beam((x+dx,y,z+.03),(x+dx,y,z+.73),.029,p['alum'],12)
        for bolt in (-.055,.055):
            b.beam((x+dx+bolt,y,z+.031),(x+dx+bolt,y,z+.043),.013,p['alum'],6)
    for sign in (-1,1):
        for i in range(6):
            def arc(j):
                a=math.pi*j/12
                return x+sign*(.35+.10*math.cos(a)),y,z+.73+.10*math.sin(a)
            b.beam(arc(i),arc(i+1),.029,p['alum'],10)
    b.beam((x-.35,y,z+.83),(x+.35,y,z+.83),.029,p['alum'],12)
    b.beam((x-.45,y,z+.34),(x+.45,y,z+.34),.016,p['blue'])


def pump_station(b,x,y,z,p):
    # Manual track pump: pressure gauge, sliding piston, a hanging rubber
    # hose, Schrader chuck and two tread pads at the base of the column.
    b.box((x,y,z+.04),(.68,.56,.07),p['alum'])
    for dx in (-.24,.24):
        b.box((x+dx,y,z+.085),(.145,.34,.041),p['rubber'])
        for j in range(6):
            b.box((x+dx,y-.14+j*.056,z+.109),(.130,.019,.015),p['dark'])
    b.beam((x,y,z+.075),(x,y,z+.81),.073,p['blue'],20)
    b.beam((x,y,z+.80),(x,y,z+1.19),.028,p['alum'],16)
    b.beam((x-.21,y,z+1.20),(x+.21,y,z+1.20),.030,p['rubber'],12)
    b.beam((x,y+.04,z+.58),(x,y+.105,z+.58),.083,p['alum'],24)
    b.beam((x,y+.105,z+.58),(x,y+.112,z+.58),.070,p['ink'],24)
    b.beam((x,y+.118,z+.58),(x+.043,y+.118,z+.610),.005,p['dark'])
    hose=[(x+.05,y,z+.17),(x+.16,y+.035,z+.13),(x+.27,y+.04,z+.21),
          (x+.28,y+.045,z+.48),(x+.25,y+.04,z+.68),(x+.18,y+.03,z+.77),
          (x+.12,y+.015,z+.73),(x+.10,y,z+.64)]
    for a,c in zip(hose,hose[1:]):
        b.beam(a,c,.014,p['rubber'],8)
    b.box((x+.1,y,z+.63),(.059,.048,.106),p['clay'])


def workshop_forecourt(wall,p):
    road=clear_workshop_obstructions(wall)
    boulevard_markings(road)
    court=Forecourt(wall)
    b=Batch()
    paving(b,court,p)
    bikes=Batch()
    for i in range(6):
        y=13.00+1.24*i
        x=16.28-.10*(y-13)
        z=court.level(x,y)
        start=len(b.vertices)
        hoop(b,x,y,z,p)
        for j in range(start,len(b.vertices)):
            u,v,h=b.vertices[j]
            b.vertices[j]=(u,v,h+court.level(u,v)-z)
        if i not in (0,2,5):
            continue
        by=y+.165
        z=court.level(x,by)
        start=len(bikes.vertices)
        bicycle(bikes,x,by,z,p,(p['clay'],p['blue'],p['green'])[i//2])
        if i==0:
            # Open courier basket in front of the handlebars.
            for j in range(6):
                xx=x+.38+j*.067
                bikes.beam((xx,by-.171,z+.77),(xx,by+.171,z+.77),.008,p['dark'])
                for side in (-1,1):
                    bikes.beam((xx,by+side*.171,z+.77),(xx,by+side*.211,z+.966),.009,p['dark'])
            for side in (-1,1):
                bikes.beam((x+.36,by+side*.211,z+.966),(x+.75,by+side*.211,z+.966),.011,p['dark'])
                bikes.beam((x+.46,by+side*.15,z+.77),(x+.51,by+side*.045,z+.355),.009,p['alum'])
        elif i==5:
            bikes.box((x-.46,by,z+.75),(.47,.22,.042),p['alum'])
            bikes.box((x-.48,by+.13,z+.57),(.33,.145,.33),p['navy'])
            bikes.box((x-.48,by+.188,z+.70),(.36,.05,.10),p['felt'])
        # Both tyres and each of the Sheffield stand's feet sit on the crossfall.
        # Measure the two contact patches to retain a rigid bicycle silhouette.
        slope=(court.level(x+.51,by)-court.level(x-.51,by))/1.02
        bike_z=(court.level(x+.51,by)+court.level(x-.51,by))*.5
        cs=1/math.sqrt(1+slope*slope)
        sn=slope*cs
        for j in range(start,len(bikes.vertices)):
            u,v,h=bikes.vertices[j]
            bikes.vertices[j]=(x+(u-x)*cs-(h-z)*sn,v,bike_z+(u-x)*sn+(h-z)*cs)
    x,y=11.15,17.1
    z=court.level(x,y)
    pump_station(b,x,y,z,p)
    b.box((x-.54,y+.20,z+.77),(.29,.18,1.54),p['blue'])
    b.box((x-.54,y+.20,z+1.34),(.30,.19,.13),p['ochre'])
    for j in range(3):
        b.box((x-.54,y+.306,z+1.11-j*.09),(.156,.015,.022),p['ink'])
    # Waiting bench on the quiet edge. It overlooks the cycle racks and
    # leaves the direct pedestrian line between the workshop and zebra clear.
    for x in (-6.9,-2.10):
        y=15.0
        z=court.level(x,y)
        for sx in (-.98,.98):
            b.box((x+sx,y,z+.21),(.22,.46,.39),p['dark'])
            b.beam((x+sx,y-.19,z+.41),(x+sx,y-.29,z+.83),.026,p['alum'])
        for j in range(4):
            b.box((x,y-.202+j*.135,z+.443),(2.74,.112,.075),p['oak'])
        for j in range(2):
            b.box((x,y-.26-j*.018,z+.68+j*.115),(2.74,.074,.096),p['oak'])
    b.finish('Junction / clinker forecourt, cycle stands and pump',wall.matrix)
    bikes.finish('Junction / parked road and courier bicycles',wall.matrix)
    x,y=12.35,17.72
    pos=wall.matrix@Matrix.Translation((x,y,court.level(x,y)))@Matrix.Rotation(-1.40,4,'Z')
    rider=resident(pos,'cycle commuter',4,1.007,cap=True)
    rider.name=rider.data.name='Junction / commuter at the service pump'


def post_clock(b, x, y, z, r, p):
    # Clerk's wall clock with a separate bezel, enamel dial, raised indices
    # and counterweighted hands. The two faces show the same station time.
    b.beam((x,.07,z),(x,y,z),r*1.08,p['clay'],56)
    b.beam((x,y,z),(x,y+.10,z),r*1.037,p['alum'],56)
    b.beam((x,y+.099,z),(x,y+.136,z),r,p['ink'],56)
    for i in range(60):
        a=i*math.tau/60
        hi=.92*r
        lo=(.738 if i%5==0 else .86)*r
        b.beam((x+lo*math.sin(a),y+.16,z+lo*math.cos(a)),
               (x+hi*math.sin(a),y+.16,z+hi*math.cos(a)),.035 if i%5==0 else .012,p['dark'])
    for f,l,t in ((.335,.67,.045),(.696,.44,.066)):
        a=f*math.tau
        b.beam((x-r*.15*math.sin(a),y+.21,z-r*.15*math.cos(a)),
               (x+r*l*math.sin(a),y+.21,z+r*l*math.cos(a)),t,p['dark'])
    b.beam((x,y+.20,z),(x,y+.27,z),.10,p['clay'],16)


def post_office(wall, flank,p):
    x,ground,width=-23.1,.76,26.0
    b=Batch()
    shop_shell(b,wall,x,width,ground,'信件 · 包裹','CIVIC POST',p,p['clay'])
    for cx in (x-9.2,x+1.55,x+8.25):
        # Real dividers and front lips distinguish the parcel pigeonholes.
        b.box((cx,.44,ground+1.67),(4.60,.44,2.90),p['dark'])
        for j in range(5):
            z=ground+.29+j*.655
            b.box((cx,.68,z),(4.64,.54,.055),p['oak'])
            for i in range(6):
                xx=cx+(i-2.5)*.73
                b.box((xx-.365,.64,z+.34),(.044,.48,.66),p['oak'])
                if j<4 and (3*i+j)%5!=1:
                    h=.25 if (i+j)%3 else .50
                    b.box((xx,.73,z+.036+h/2),(.53,.35,h),p['felt'] if i%3 else p['linen'])
                    b.box((xx+.083,.911,z+.066+h*.45),(.146,.012,.071),p['pages'])
        b.box((cx,1.68,ground+.67),(4.22,.85,1.11),p['clay'])
        b.box((cx,1.68,ground+1.25),(4.35,.94,.092),p['oak'])
    post_clock(b,-33.1,.66,11.2,1.80,p)
    b.finish('Junction / civic post, public counters and clock',wall.matrix)

    b=Batch()
    # The return elevation faces the other arm of the same crossing. Lockers
    # are discrete doors, with small pulls, a reader and a canopy drip.
    x,ground=39.0,.77
    b.box((x,.73,ground+.12),(15.2,1.74,.29),p['limestone'])
    b.box((x,.47,ground+1.59),(14.8,.93,2.71),p['dark'])
    for i in range(14):
        xx=x+(i-6.5)*1.025
        if i==6:
            b.box((xx,.96,ground+1.58),(.96,.16,2.50),p['alum'])
            b.box((xx,1.06,ground+1.76),(.63,.069,.55),p['glass'])
            b.box((xx,1.065,ground+1.26),(.36,.08,.15),p['dark'])
            continue
        count=3 if i%4==0 else (4 if i%3==1 else 5)
        for k in range(count):
            hh=2.47/count
            zz=ground+.34+hh*(k+.5)
            mat=p['blue'] if i>8 else p['clay']
            b.box((xx,.980,zz),(.995,.105,hh-.023),mat)
            b.box((xx+.36,1.045,zz+.02),(.081,.030,.058),p['ink'])
    b.box((x,.64,ground+3.22),(15.02,1.59,.48),p['clay'])
    facades.inscription(flank,'投寄   ·   取件',(x,1.442,ground+3.22),.35,p['ink'])
    b.box((x,1.53,ground+3.53),(15.65,3.16,.16),p['alum'])
    for u in (x-6.1,x+6.1):
        b.beam((u,.03,ground+4.64),(u,2.84,ground+3.64),.041,p['dark'])
    post_clock(b,48.1,.64,11.2,1.80,p)
    b.finish('Junction / postal lockers on the return wall',flank.matrix)


def postal_elevation(wall,p,clock=False):
    b=Batch()
    # A six-storey rhythm of shallow horizontal sun shelves changes towards
    # the roof terrace. Leave the operating sign and clock a separate bay.
    for k in range(8):
        z=17.5+k*9.10
        width=wall.span(z)
        for i in range(4):
            u=(i-1.5)*width*.23
            b.box((u,.61,z),(width*.194,1.34,.24),p['clay'])
            b.box((u,1.26,z+.008),(width*.199,.117,.23),p['alum'])
            for j in (-1,1):
                half=width*.075*j
                b.beam((u+half,.10,z-.74),(u+half,1.04,z-.105),.052,p['dark'])
    top=wall.height
    # The open crown reads in silhouette; an inset subrail joins its blades.
    for j in range(14):
        frac=(j-6.5)*.064
        high=top+1.28+.58*math.cos(j*math.pi/7)
        facades.fin(b,wall,frac,top-5.3,high,.70,.24,p['clay'])
    b.box((0,.25,top+.48),(wall.hi*.85,.37,.18),p['alum'])
    if clock:
        b.box((0,.26,7.45),(wall.span(7.45)*.90,.64,.32),p['clay'])
    b.finish('Junction / terracotta postal sun shelves and crown',wall.matrix)


def health_station(wall,p):
    # A small neighbourhood dispensary. Glazed frames and lighting use the
    # same language as Market Books, with a separate pharmacy fitout.
    x,ground,width=-5.1,-.12,22.7
    b=Batch()
    shop_shell(b,wall,x,width,ground,'社区健康站','DISPENSARY',p,p['green'])
    for k in (0,2,3,4):
        xx=x+(k-2)*(width-.25)/5
        b.box((xx,.34,ground+2.06),(3.5,.24,2.84),p['tile'])
        for row in range(4):
            zz=ground+.83+.60*row
            b.box((xx,.60,zz),(3.56,.56,.065),p['alum'])
            for col in range(9):
                h=.35 if col%4==0 else .23
                if (row+col)%8==0:
                    continue
                u=xx+(col-4)*.34
                b.box((u,.65,zz+.033+h/2),(.27,.22,h),p['linen'])
                b.box((u,.763,zz+.091),(.26,.012,.041),p['jacket'] if row%3 else p['navy'])
        b.box((xx,1.7,ground+.64),(3.57,.94,1.10),p['chalk'])
        b.box((xx,1.7,ground+1.24),(3.69,1.02,.12),p['green'])
    b.box((x+width*.50,.96,5.55),(.19,2.0,1.39),p['green'])
    for side in (-1,1):
        uu=x+width*.50+side*.104
        b.box((uu,1.08,5.55),(.022,.71,.23),p['ink'])
        b.box((uu,1.08,5.55),(.024,.23,.71),p['ink'])
    b.finish('Junction / neighbourhood dispensary',wall.matrix)


def build():
    scene=bpy.context.scene
    civic=next(o for o in scene.objects if o.name.startswith('Interchange cores /'))
    postal=next(o for o in scene.objects if o.name.startswith('Building fabric  /  06'))
    repair=facades.Wall(civic,1530)
    hall=facades.Wall(postal,147)
    flank=facades.Wall(postal,148)
    clinic=facades.Wall(civic,1212)
    for wall,width,h in ((repair,46.53,8.4),(hall,76.47,96.99),(flank,106.06,96.98),(clinic,40.68,8.4)):
        if abs(wall.lo-width)>.08 or abs(wall.height-h)>.08:
            raise ValueError('Measured crossing facade no longer matches its source building')
    p=palette()
    bicycle_workshop(repair,p)
    workshop_forecourt(repair,p)
    post_office(hall,flank,p)
    health_station(clinic,p)
    facades.podium_return(facades.Wall(civic,1528),p,'blue')
    facades.podium_return(facades.Wall(civic,1214),p,'green')
    for i in (145,146,147,148):
        postal_elevation(facades.Wall(postal,i),p,i in (147,148))
    blue_trim=dict(p, copper=p['blue'], metal=p['alum'])
    for side,index in enumerate((1537,1539,1541,1543)):
        facades.upper(facades.Wall(civic,index),'archive',blue_trim,side)
    clinic_trim=dict(p, metal=p['green'])
    for side,index in enumerate((1219,1221,1223,1225)):
        facades.upper(facades.Wall(civic,index),'reading',clinic_trim,side)
