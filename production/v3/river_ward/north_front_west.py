"""The western four blocks of Luyin's north-bank commercial embankment.

Exterior survey coordinates are metres. The inner street skirts the projecting
eaves of the old library. A passage on its entrance axis leads under the new
stone gallery. The eastern end of the marine offices faces the bridge court.
"""
from dataclasses import dataclass
from math import atan2, ceil, cos, hypot, pi, sin, tau
from random import Random

import bpy

from river_ward import architecture
from river_ward.common import Batch, far, label, mat, point, section
from river_ward.north_bank_buildings import lane_y


BLOCK_RANGES=((-306.,-237.),(-227.,-167.),(-156.,-75.),(-64.,2.5))
FLOOR=-1.32
PASSAGE=(-114.6,-109.4)
ALIGNMENT=((-306,25.6),(-237,25.6),(-227,24.5),(-203,22.9),(-180,18.4),
           (-167,17.6),(-156,17.6),(-141,18.0),(-115,21.0),(-93,23.8),
           (-75,24.7),(-64,24.5),(-23,25.1),(3,24.8))


def front_y(x):
    """River-facing construction line, including the upper library block."""
    for (a,da),(b,db) in zip(ALIGNMENT,ALIGNMENT[1:]):
        if x<=b:
            t=max(0,(x-a)/(b-a))
            return (far(a)+da)*(1-t)+(far(b)+db)*t
    return far(x)+ALIGNMENT[-1][1]


def back_y(x):
    return min(front_y(x)+21.1, lane_y(x)-2.72)


def occupies_ground(x,y,padding=0):
    return (any(a-padding<=x<=b+padding for a,b in BLOCK_RANGES) and
            front_y(x)-padding<=y<=back_y(x)+padding)


@dataclass(frozen=True)
class Wing:
    street: str
    a: float
    b: float
    floors: int
    use: str
    stone: str
    crown: str
    bays: int


# A block shares its party walls. These are ownership and construction changes
# along one pavement, rather than uniform free-standing buildings on a lawn.
WINGS=(
    Wing('平码商栈 / Bonded stores',-306,-281,4,'loft','brickwork','gables',5),
    Wing('商船会馆 / Mercantile hall',-281,-250.5,5,'guild','ashlar','mansard',6),
    Wing('岸线行旅 / Passage offices',-250.5,-237,4,'loft','clay','terrace',3),
    Wing('清算银行 / Clearing bank',-227,-190,5,'bank','ashlar','barrel',7),
    Wing('水运保险楼 / Navigation assurance',-190,-167,6,'agency','sand','terrace',5),
    Wing('图书商廊西翼 / Library arcade west',-156,PASSAGE[0],4,'guild','rose','lantern',8),
    Wing('图书商廊东翼 / Library arcade east',PASSAGE[1],-75,5,'guild','ashlar','mansard',7),
    Wing('茶业交易厅 / Tea exchange',-64,-38,5,'loft','brickwork','gables',5),
    Wing('轮船事务所 / Steamship offices',-38,-16,6,'agency','chalk','terrace',5),
    Wing('航商角楼 / Shipping chamber',-16,2.5,7,'bank','ashlar','corner',4),
)


def entry_points():
    return [(w.a+(w.b-w.a)*(w.bays//2+.5)/w.bays,
             front_y(w.a+(w.b-w.a)*(w.bays//2+.5)/w.bays),FLOOR) for w in WINGS]


BOX=((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))


class Front:
    """One surveyed facade. u runs along the street; v points outside."""
    def __init__(self,b,w,side):
        self.b,self.w,self.side=b,w,side
        self.x=(w.a+w.b)/2
        end=w.b if side==1 else w.a
        self.span=w.b-w.a if side%2==0 else back_y(end)-front_y(end)

    def at(self,u,v,z):
        side,w=self.side,self.w
        if side==0:
            x=self.x+u
            return x,front_y(x)-v,FLOOR+z
        if side==2:
            x=self.x-u
            return x,back_y(x)+v,FLOOR+z
        if side==1:
            return w.b+v,(front_y(w.b)+back_y(w.b))/2+u,FLOOR+z
        return w.a-v,(front_y(w.a)+back_y(w.a))/2-u,FLOOR+z

    def box(self,u,v,z,width,depth,height,material):
        count=max(1,ceil(width/5)) if self.side%2==0 else 1
        span=width/count
        for i in range(count):
            a=u-width/2+i*span
            pts=[self.at(t,vv,zz) for zz in (z-height/2,z+height/2)
                 for t,vv in ((a,v+depth/2),(a+span,v+depth/2),
                              (a+span,v-depth/2),(a,v-depth/2))]
            self.b.solid(pts,BOX,material)

    def panel(self,u,v,z,w,h,m):
        self.b.face([self.at(u+w*du,v,z+h*dz) for du,dz in
                     ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],m)

    def rod(self,a,c,r,m,sides=8):
        self.b.beam(self.at(*a),self.at(*c),r,m,sides)

    def lamp(self,u,v,z,aim,watts,size,color,tag):
        origin=point(*self.at(u,v,z))
        target=point(*self.at(*aim))
        name=f'West bund / {self.w.street.split(" / ")[1]} / {tag}'
        light=bpy.data.lights.new(name,'AREA')
        light.energy=watts*1e-6
        light.color=color
        light.shape='RECTANGLE'
        light.size=size[0]*.001
        light.size_y=size[1]*.001
        obj=bpy.data.objects.new(name,light)
        section().objects.link(obj)
        obj.location=origin
        obj.rotation_euler=(target-origin).to_track_quat('-Z','Y').to_euler()
        obj.visible_volume_scatter=False


def slab(b,a,c,z,thick,material,inset=0,overhang=0,stair=None):
    """A continuous floor follows the bend at the library return."""
    count=ceil((c-a)/3)
    stations=[a+(c-a)*i/count for i in range(count+1)]
    if stair is not None:
        stations.extend((stair-1.12,stair+1.12))
    stations=sorted(set(stations))
    for x,X in zip(stations,stations[1:]):
        cutback=4.22 if stair is not None and abs((x+X)*.5-stair)<1.12 else 0
        corners=((x,front_y(x)+inset-overhang),(X,front_y(X)+inset-overhang),
                 (X,back_y(X)-inset+overhang-cutback),(x,back_y(x)-inset+overhang-cutback))
        b.solid([(u,v,FLOOR+h) for h in (z-thick,z) for u,v in corners],BOX,material)


def arch(w,u,v,z,r,rise,thick,m):
    # Elliptical voussoirs have a stone soffit and a readable radial joint.
    for k in range(15):
        a=pi*k/15+.0035
        b=pi*(k+1)/15-.0035
        pts=[w.at(u+cos(t)*(r+dr),vv,z+sin(t)*(rise+dr))
             for vv in (v-.34,v) for t,dr in ((a,0),(b,0),(b,thick),(a,thick))]
        w.b.solid(pts,BOX,m)


def furnishing(w,u,width,z,p,kind,storey,i,rng,active):
    depth=2.52
    back=p['linen'] if i%7==0 else p['paper'] if i%3 else p['sand']
    w.box(u,-depth,z+1.61,width,.12,3.34,back)
    w.box(u+width*.48,-depth/2,z+1.59,.105,depth,3.26,p['bone'])
    if not storey and kind in ('loft','guild'):
        # Merchant's sample bookcases and a display island in the shop window.
        for j in range(3):
            w.box(u,-depth+.20,z+.45+.55*j,width*.78,.36,.07,p['wood'])
            for h in range(4):
                w.box(u+width*(h-1.5)*.16,-depth+.21,z+.64+.55*j,.25,.20,.30,
                      p[('shade','blue','rose','green')[(j+h+i)%4]])
        w.box(u,-1.28,z+.58,width*.54,.70,1.16,p['wood'])
        w.box(u+.21,-1.25,z+1.24,.53,.38,.14,p['paper'])
    else:
        w.box(u,-1.44,z+.81,width*.65,.74,.095,p['wood'])
        for k in (-1,1):
            w.box(u+k*width*.25,-1.44,z+.38,.085,.52,.76,p['steel'])
        if i%3:
            w.box(u+.11,-1.43,z+1.11,.57,.09,.40,p['ink'])
            w.box(u-.43,-1.52,z+.885,.36,.26,.055,p['paper'])
        else:
            w.box(u+.11,-depth+.10,z+1.83,width*.54,.10,.91,p['wood'])
            w.box(u+.11,-depth+.163,z+1.83,width*.5,.026,.76,p['shade'])
    if active:
        w.box(u,-.88,z+3.19,min(1.65,width*.6),.22,.073,p['milk'] if storey else p['warm'])
        w.lamp(u,-.89,z+3.14,(u,-depth+.3,z+.96),118 if storey else 157,
               (1.42,.38),(.97,.89,.72) if i%4==1 else (1,.74,.49),'room')
    if storey and rng.random()<.25:
        drop=rng.uniform(.33,.91)
        w.box(u,-.35,z+3.03-drop/2,width-.17,.043,drop,p['shade'])


def shopfront(w,i,n,p,kind,door):
    bw=w.span/n
    u=-w.span/2+bw*(i+.5)
    width=bw-.66
    wall=p[w.w.stone]
    recessed=w.side==0 and kind in ('guild','bank')
    glazing=-1.77 if recessed else -.31
    spring=3.65
    keyheight=1.10
    w.box(u-bw/2+.19,0,2.53,.38,.71,5.06,wall)
    w.box(u+bw/2-.19,0,2.53,.38,.71,5.06,wall)
    if recessed:
        arch(w,u,.34,spring,width/2,keyheight,.285,p['chalk'] if kind=='guild' else p['ashlar'])
        for j in range(10):
            def top(k):
                a=pi*k/10
                return u+width*.5*cos(a),spring+keyheight*sin(a)+.20
            a,h=top(j)
            c,H=top(j+1)
            w.b.face([w.at(a,.05,h),w.at(c,.05,H),w.at(c,.05,5.16),w.at(a,.05,5.16)],wall)
        for side in (-1,1):
            w.box(u+side*(width/2+.055),.10,spring/2,.20,.58,spring,p['sand'])
            w.box(u+side*(width/2+.055),.11,3.58,.38,.75,.24,p['bone'])
        w.box(u,-.72,5.07,bw,1.91,.16,p['paper'])
    else:
        w.box(u,.13,4.64,bw,.67,.89,wall)
        w.box(u,.28,4.05,bw,.75,.18,p['sand'])
    base=.08 if door else .40
    w.box(u,glazing-.01,base/2,width,.29,base,p['sill'])
    w.panel(u,glazing,2.18+base/2,width,4.36-base,p['clear'])
    for dx in (-.5,0,.5):
        w.box(u+dx*width,glazing+.04,2.19,.085,.15,4.37,p['green'])
    w.box(u,glazing+.04,3.02,width,.16,.081,p['green'])
    w.box(u,glazing+.04,4.35,width,.16,.092,p['green'])
    if door:
        for side in (-1,1):
            w.box(u+side*.36,glazing+.13,1.18,.045,.11,.52,p['brass'])
        w.box(u,glazing-1.43,.012,width,2.87,.044,p['sill'])
        w.box(u,glazing-2.71,2.23,width,.24,4.46,p['blue'])
        w.box(u,glazing-2.53,1.68,1.10,.09,.71,p['paper'])
    else:
        # Offset the display room to meet the recessed loggia glass line.
        shifted=Offset(w,glazing)
        furnishing(shifted,u,width,.22,p,kind,0,i,Random(i*153+70),i%4!=1 and w.side!=2)
    if door or (w.side==0 and recessed and i%3==0):
        w.box(u,glazing+.22,4.26,.84,.26,.06,p['warm'])
        w.lamp(u,glazing+.22,4.20,(u,glazing-.68,1.02),153,(.84,.26),(1,.69,.42),'entrance')


class Offset:
    """Forward room coordinates to a set-back shop window."""
    def __init__(self,wall,v):
        self.wall,self.v=wall,v

    def box(self,u,v,z,*args):
        self.wall.box(u,v+self.v,z,*args)

    def lamp(self,u,v,z,aim,*args):
        a,b,c=aim
        self.wall.lamp(u,v+self.v,z,(a,b+self.v,c),*args)


def upper_storey(w,n,z,h,k,p,seed):
    span=w.span/n
    st=w.w
    pier=.94 if st.use in ('bank','guild') else (.68 if st.use=='loft' else .48)
    width=span-pier
    rng=Random(seed)
    for i in range(n):
        u=-w.span/2+(i+.5)*span
        sill=.86 if st.use!='agency' else .60
        clear=h-sill-(.78 if st.use in ('bank','loft') else .50)
        w.box(u-span*.5+pier*.25,0,z+h*.5,pier/2,.48,h,p[st.stone])
        w.box(u+span*.5-pier*.25,0,z+h*.5,pier/2,.48,h,p[st.stone])
        w.box(u,-.07,z+sill*.5,width,.39,sill,p[st.stone])
        w.box(u,-.07,z+sill+clear+(h-sill-clear)/2,width,.39,h-sill-clear,p[st.stone])
        w.box(u,.11,z+sill-.035,width+.25,.56,.135,p['chalk'] if st.stone!='brickwork' else p['sand'])
        w.panel(u,-.152,z+sill+clear/2,width,clear,p['clear'])
        splits=3 if width>3.7 else 2
        for j in range(1,splits):
            w.box(u+(j/splits-.5)*width,-.10,z+sill+clear/2,.075,.16,clear,p['green'])
        w.box(u,-.10,z+sill+clear*.69,width,.16,.074,p['green'])
        # Leases commonly occupy adjoining rooms. Illumination reads in
        # clusters over the entire river elevation, with dark floors between.
        lit=(i//2+2*k+seed//11)%5 in (0,2)
        active=lit and w.side in (0,1,3) and (i%2==0 or w.side==0 and k<3)
        if w.side==2:
            active=i%4==1 and k%3==1
        furnishing(w,u,width,z+.07,p,st.use,k,i,rng,active)
        if st.use in ('bank','agency') and w.side==0:
            if st.use=='bank':
                if k<w.w.floors-1 and i%2==0:
                    w.box(u-span/2+.18,.29,z+h/2,.37,.66,h,p['bone'])
                    w.box(u-span/2+.18,.64,z+h/2,.18,.12,h-.13,p['chalk'])
            else:
                w.box(u-span/2+.12,.38,z+h/2,.20,.74,h-.15,p['celadon'])
        if st.use=='loft' and k in (1,3):
            for sign in (-1,1):
                w.box(u+sign*(width/2-.18),.17,z+sill-.18,.16,.36,.32,p['sand'])


def barrel(b,w,z,p):
    # A glazed vault over a stone drum belongs to the double-height banking
    # floor. Cross ribs and longitudinal bars are visible against the sky.
    a,c=w.a+3.,w.b-3.
    def pt(x,angle):
        mid=(front_y(x)+back_y(x))*.5
        radius=(back_y(x)-front_y(x))*.35
        return x,mid+radius*cos(angle),FLOOR+z+1.14+radius*.72*sin(angle)
    for j in range(14):
        t,T=pi*j/14,pi*(j+1)/14
        for k in range(9):
            x=a+(c-a)*k/9
            X=a+(c-a)*(k+1)/9
            b.face((pt(x,t),pt(X,t),pt(X,T),pt(x,T)),p['clear'] if j%4!=0 else p['celadon'])
            if k==0:
                b.beam(pt(a,t),pt(a,T),.136,p['green'])
            b.beam(pt(X,t),pt(X,T),.125,p['green'])
            if j%2==0:
                b.beam(pt(x,t),pt(X,t),.065,p['brass'])
    for x in (a,c):
        b.face([pt(x,pi*j/24) for j in range(25)],p['clear'])
        b.beam(pt(x,0),pt(x,pi),.18,p['green'])
    for x in (a+(c-a)*v for v in (.2,.4,.6,.8)):
        mid=(front_y(x)+back_y(x))/2
        b.box((x,mid,FLOOR+z+1.66),(2.22,1.15,.46),p['paper'])
        b.beam((x,mid-2,FLOOR+z+1.14),(x,mid+2,FLOOR+z+1.14),.10,p['wood'])


def pitched(b,w,z,p,mansard=False):
    # The steeper mansard faces carry individual dormer cheeks and cap flashings.
    a,c=w.a+.25,w.b-.25
    count=ceil((c-a)/6)
    def pt(x,u,h):
        return x,front_y(x)+(back_y(x)-front_y(x))*u,FLOOR+z+h
    profile=((.025,.40),(.23,3.70),(.5,4.38),(.77,3.70),(.975,.40)) if mansard else (
             (.02,.46),(.50,4.05),(.98,.46))
    for i in range(count):
        x=a+(c-a)*i/count
        X=a+(c-a)*(i+1)/count
        for (u,h),(v,H) in zip(profile,profile[1:]):
            b.face((pt(x,u,h),pt(X,u,h),pt(X,v,H),pt(x,v,H)),p['roof'])
            for j in range(4):
                xx=x+(X-x)*j/4
                b.beam(pt(xx,u,h+.04),pt(xx,v,H+.04),.042,p['green'],6)
        if mansard:
            xx=(x+X)/2
            yy=front_y(xx)+(back_y(xx)-front_y(xx))*.115
            f=FLOOR+z
            b.box((xx,yy+.28,f+1.68),(1.62,1.30,2.27),p['sand'])
            b.box((xx,yy-.39,f+1.72),(1.22,.08,1.66),p['pane3'])
            b.box((xx,yy-.44,f+1.72),(.06,.11,1.68),p['wood'])
            b.box((xx,yy+.16,f+2.86),(1.96,1.67,.16),p['green'])
    for x in (a,c):
        b.face([pt(x,u,h) for u,h in profile],p['clay'] if not mansard else p['roof'])
    if not mansard:
        # A wave of merchant house gables marks the front of the western block.
        f=Front(b,w,0)
        for i in range(3):
            u=(i-1)*f.span/3
            span=f.span*.138
            h=2.46 if i==1 else 1.75
            for level in range(4):
                f.box(u,.04,z+.53+h*(level+.5)/4,
                      2*span*(1-level*.20),.52,h/4+.02,p[w.stone])
                f.box(u,.04,z+.54+h*(level+1)/4,
                      2*span*(1-level*.20)+.11,.65,.11,p['sand'])


def turret(b,w,z,p):
    # The eastern chamber overlooks the bridge court. Its eight-sided reading
    # room, open balustrade and patinated ribbed cupola form the bridge marker.
    x=w.b-5.45
    y=front_y(x)+5.72
    floor=FLOOR+z
    def pt(r,a,h):
        return x+r*cos(a),y+r*sin(a),floor+h
    def ringband(r,R,h,H,m):
        for j in range(16):
            a,t=tau*j/16,tau*(j+1)/16
            b.face((pt(r,a,h),pt(r,t,h),pt(R,t,H),pt(R,a,H)),m)
    for r,R,h,H,m in ((4.71,4.71,.01,.72,'ashlar'),(4.71,4.10,.72,.94,'sand'),
                       (4.10,4.10,.94,1.42,'ashlar'),(4.28,4.28,4.92,5.12,'brass'),
                       (4.28,3.86,5.12,5.24,'green')):
        ringband(r,R,h,H,p[m])
    for j in range(8):
        a=-pi/8+tau*j/8
        t=a+pi/4
        b.face((pt(4.03,a,1.42),pt(4.03,t,1.42),pt(4.03,t,4.94),pt(4.03,a,4.94)),p['clear'])
        b.beam(pt(4.1,a,1.28),pt(4.1,a,5.0),.28,p['bone'],10)
        b.beam(pt(4.10,a,3.87),pt(4.10,t,3.87),.085,p['green'])
        b.beam(pt(4.52,a,1.13),pt(4.52,t,1.13),.07,p['brass'])
        b.beam(pt(4.52,a,.32),pt(4.52,a,1.13),.05,p['green'])
    for j in range(8):
        t,T=(pi*.5*j/8,pi*.5*(j+1)/8)
        r,R=3.96*cos(t),max(.10,3.96*cos(T))
        h,H=5.23+3.72*sin(t),5.23+3.72*sin(T)
        ringband(r,R,h,H,p['roof'])
        for i in range(16):
            a=tau*i/16
            b.beam(pt(r+.035,a,h),pt(R+.035,a,H),.051,p['brass'],6)
    b.beam(pt(0,0,8.76),pt(0,0,10.39),.095,p['brass'],10)
    b.box((x,y,floor+2.10),(3.05,2.85,2.19),p['paper'])
    v=Front(b,w,0)
    u=x-(w.a+w.b)/2
    for j in (-1,1):
        v.lamp(u+j*2.11,-5.0,z+4.31,(u,-5.7,z+2.29),165,(.73,.38),(1,.78,.51),'lantern')


def terrace(b,w,z,p):
    a,c=w.a+2.,w.b-2.
    x=(a+c)/2
    y=(front_y(x)+back_y(x))/2
    width=(c-a)*.69
    depth=(back_y(x)-front_y(x))*.46
    top=FLOOR+z
    b.box((x,y,top+1.46),(width,depth,2.91),p['stone_green'])
    for j in range(max(2,round(width/1.21))):
        xx=x-width/2+.61+j*1.21
        b.box((xx,y-depth/2-.03,top+1.55),(.98,.10,1.72),p['pane2'])
    b.box((x,y,top+3.02),(width+.60,depth+.54,.19),p['chalk'])
    b.box((x,y+depth*.03,top+3.54),(width*.60,depth*.70,.85),p['zinc'])
    for j in range(6):
        b.box((x,y-depth*.33,top+3.30+j*.10),(width*.55,.14,.042),p['ink'])


def high_monitor(b,w,z,p):
    # An offset, continuous ridge above the library publishing hall.
    a,c=w.a+1.5,w.b-1.5
    for i in range(ceil((c-a)/2)):
        count=ceil((c-a)/2)
        l,r=a+(c-a)*i/count,a+(c-a)*(i+1)/count
        def vertex(x,s,h):
            return x,front_y(x)+s*(back_y(x)-front_y(x)),FLOOR+z+h
        for v,V,h,H,m in ((.10,.32,.45,1.54,'roof'),(.32,.32,1.54,2.90,'clear'),
                          (.32,.67,2.90,3.92,'roof'),(.67,.90,3.92,.48,'roof')):
            b.face((vertex(l,v,h),vertex(r,v,h),vertex(r,V,H),vertex(l,V,H)),p[m])
        b.beam(vertex(l,.32,1.45),vertex(l,.32,2.9),.068,p['green'])
        b.beam(vertex(l,.67,3.94),vertex(r,.67,3.94),.095,p['brass'])


def rear_service(w,n,p):
    # The rear street is one floor-landing lower than the embankment.
    bw=w.span/n
    for j in range(n):
        u=-w.span*.5+(j+.5)*bw
        if j!=n//2:
            w.box(u,-.12,-.87,bw,.48,1.80,p['sill'])
            continue
        for k in (-1,1):
            w.box(u+k*(bw/4+.55),-.12,-.87,bw/2-1.1,.48,1.80,p['sill'])
            w.box(u+k*.52,.03,-.62,.99,.10,2.21,p['green'])
            w.box(u+k*.18,.14,-.53,.04,.085,.35,p['brass'])
        w.box(u,-.07,.62,2.25,.37,.19,p['sand'])
        w.box(u,.67,.75,3.10,1.55,.13,p['green'])
        w.lamp(u,.55,.63,(u,.27,-.67),71,(.55,.23),(1,.71,.46),'back stair')
        for side in (-1,1):
            w.box(u+side*1.12,-2.08,.05,.13,4.33,3.66,p['bone'])
            w.rod((u+side*.95,-.46,-.86),(u+side*.95,-4.12,.92),.044,p['brass'])
        w.box(u,-.28,-1.78,2.21,.56,.09,p['sill'])
        for j in range(12):
            rise=(j+1)*1.745/12
            w.box(u,-.55-(j+.5)*.31,-1.745+rise/2,2.21,.321,rise,p['sill'])


def endwall(b,w,x,z,h,p):
    f,back=front_y(x),back_y(x)
    b.box((x,(f+back)/2,FLOOR+z+h/2),(.15,back-f,h),p['sill'])


def wing(w,p,idx):
    b=Batch()
    left=next((n for n in WINGS if n.b==w.a),None)
    right=next((n for n in WINGS if n.a==w.b),None)
    faces=[Front(b,w,i) for i in range(4)]
    rear_stair=(w.a+w.b)/2+(w.b-w.a)*(.5-(w.bays//2+.5)/w.bays)
    slab(b,w.a,w.b,0,.24,p['sill'],stair=rear_stair)
    # Masonry stem walls run down to the old meadow, beneath the raised quay.
    for side,wall in enumerate(faces):
        if side!=2:
            wall.box(0,-.20,-1.59,wall.span,.62,3.20,p['sill'])
        else:
            rear_service(wall,w.bays,p)
    z=0
    for floor in range(w.floors):
        h=5.27 if floor==0 else (3.98 if w.use=='bank' else 3.78)
        for side,wall in enumerate(faces):
            neighbor=right if side==1 else left if side==3 else None
            if neighbor and floor<=neighbor.floors-1:
                endwall(b,w,(w.b-.10 if side==1 else w.a+.10),z,h,p)
                continue
            n=w.bays if side%2==0 else max(2,round(wall.span/4.24))
            if floor==0:
                for i in range(n):
                    if side==2 and i==n//2:
                        u=-wall.span/2+wall.span*(i+.5)/n
                        for sign in (-1,1):
                            wall.box(u+sign*(wall.span/n*.25+.55),-.10,2.63,
                                     wall.span/n*.5-1.10,.48,5.27,p[w.stone])
                        wall.panel(u,-.14,2.47,2.20,3.53,p['clear'])
                        wall.box(u,0,2.64,.07,.20,3.53,p['green'])
                        wall.box(u,-.1,4.83,2.2,.48,.87,p[w.stone])
                        continue
                    shopfront(wall,i,n,p,w.use,i==n//2)
            else:
                upper_storey(wall,n,z,h,floor,p,idx*81+floor*13+side*9)
            if floor in (0,w.floors-1) or (floor==2 and w.use in ('bank','loft')):
                for depth,height,drop in ((.93,.16,.28),(.60,.10,.13),(.43,.09,.02)):
                    wall.box(0,.18,z+h-drop,wall.span+.12,depth,height,p['sand'] if w.stone=='brickwork' else p['bone'])
        slab(b,w.a,w.b,z+h,.19,p['stone_green'] if floor==w.floors-1 else p['sill'])
        z+=h
    front=faces[0]
    for wall in faces:
        wall.box(0,-.05,z+.29,wall.span,.34,.63,p[w.stone])
        wall.box(0,-.04,z+.65,wall.span+.19,.55,.11,p['sand'])
    if w.crown=='gables' or w.crown=='mansard':
        pitched(b,w,z,p,w.crown=='mansard')
    elif w.crown=='barrel':
        barrel(b,w,z,p)
    elif w.crown=='corner':
        turret(b,w,z,p)
    elif w.crown=='lantern':
        high_monitor(b,w,z,p)
    else:
        terrace(b,w,z,p)
    for sign in (-1,1):
        # These narrow grazers sit beneath the first cornice and look across
        # the next pilaster, including enough ambient spill to read the stone.
        u=sign*front.span*.33
        front.box(u,.48,5.62,.34,.35,.21,p['green'])
        front.lamp(u,.51,5.75,(u-sign*.67,.10,10.03),283,(.43,.18),
                   (1,.83,.61) if idx%2 else (1,.76,.47),'stonework')
    if w.use in ('bank','agency') or idx in (1,5):
        name=w.street.split(' / ')[0]
        front.box(0,.10,5.08,min(front.span-1.2,len(name)*1.05+2.),.56,.80,p['green'])
        x,y,zz=front.at(0,.40,5.08)
        slope=(front_y(x+1)-front_y(x-1))*.5
        label(w.street+' / quay name',name,(x,y,zz),.72,(slope,-1,0),p['letter'])
    obj=b.finish(w.street)
    obj['West bund floors']=w.floors
    obj['Street eave above threshold m']=round(z+.7,2)
    obj['Waterfront length m']=round(w.b-w.a,2)
    return obj


def gallery_link(p):
    # The stone copying gallery bridges the library's axial entrance. Its
    # coffered soffit and side walls read as a gateway from both directions.
    w=Wing('图书馆门廊 / Library gate',PASSAGE[0]-.15,PASSAGE[1]+.15,
           3,'guild','ashlar','terrace',2)
    b=Batch()
    front=Front(b,w,0)
    slab(b,w.a,w.b,5.70,.40,p['bone'])
    curb=5.26
    back=Front(b,w,2)
    for side,f in enumerate((front,back)):
        f.box(0,.14,curb+.11,f.span+.38,.64,.27,p['ashlar'])
        arch(f,0,.20,2.82,f.span/2-.13,2.07,.27,p['sand'])
        for j in range(12):
            def edge(k):
                a=pi*k/12
                return cos(a)*(f.span*.5-.13),2.82+2.07*sin(a)+.22
            a,h=edge(j)
            c,H=edge(j+1)
            b.face((f.at(a,-.04,h),f.at(c,-.04,H),f.at(c,-.04,5.32),f.at(a,-.04,5.32)),p['ashlar'])
        for k in range(2):
            upper_storey(f,2,5.70+k*3.78,3.78,k+1,p,102+k+side*23)
        f.box(0,.12,13.28,f.span+.40,.71,.22,p['bone'])
    slab(b,w.a,w.b,9.48,.20,p['sill'])
    slab(b,w.a,w.b,13.32,.20,p['sill'])
    x=(w.a+w.b)/2
    f,bk=front_y(x),back_y(x)
    for j in range(5):
        y=f+(bk-f)*(j+.5)/5
        b.box((x,y,FLOOR+5.29),(w.b-w.a,.22,.19),p['sand'])
    return b.finish(w.street)


def build():
    section('北岸西外滩 / Western commercial quay')
    p=architecture.palette()
    p['roof']=mat('West bund / weathered blue-green standing seams',(.102,.188,.159),.46,.54,grain=.087)
    p['stone_green']=mat('West bund / dressed grey-green keratophyre',(.223,.265,.241),.71,.06,grain=.064)
    p['zinc']=mat('West bund / zinc parapet caps',(.21,.25,.246),.45,.64,grain=.042)
    p['linen']=mat('West bund / linen display lining',(.58,.51,.37),.81,grain=.03)
    objects=[wing(w,p,i) for i,w in enumerate(WINGS)]
    objects.append(gallery_link(p))
    print('WESTERN COMMERCIAL QUAY',len(objects),'structures',
          sum(w.b-w.a for w in WINGS),'metres of buildings',flush=True)
    return objects
