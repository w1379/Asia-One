"""The eastern street wall of the North Bund, surveyed from the bridge abutment.

The frontage follows the quay. Cross streets use the station's x grid and the
back doors address the lower lane. The gallery approach remains a public square.
"""
from dataclasses import dataclass
from math import atan, ceil, cos, pi, sin
from random import Random

from river_ward.common import far, label, mat, section
from river_ward.north_bank_buildings import (
    Building, Wall, entry, lantern, palette, roof_edge, workspace,
)


FLOOR = -1.32
REAR = -3.06


@dataclass(frozen=True)
class FrontPlot:
    left: float
    right: float
    depth: float
    name: str
    use: str
    floors: int
    bays: int
    skin: str
    crown: str
    inscription: str

    @property
    def x(self):
        return (self.left+self.right)/2

    @property
    def bearing(self):
        return atan((far(self.right)-far(self.left))/(self.right-self.left))

    @property
    def width(self):
        # Distances along the facade, including the inclination of the shoreline.
        return (self.right-self.left)/cos(self.bearing)

    def xy(self,u,v):
        x=self.x+u*cos(self.bearing)
        return x,front_at(x)+self.depth/2+v


BUILDING_PLOTS=(
    FrontPlot(64,86,17.8,'桥关公署 / Bridge customs','customs',5,4,'limestone','signal','桥 关 公 署'),
    FrontPlot(108,140,18.3,'河运汇兑所 / Clearing house','exchange',6,6,'travertine','pediment','河 运 汇 兑 所'),
    FrontPlot(140.03,162,17.3,'信平码头 / Bonded freight offices','freight',5,4,'brick','mansard','信 平 货 运'),
    FrontPlot(171,196.5,18.1,'领港饭店 / Pilots hotel','hotel',6,5,'porcelain','terrace','领 港 饭 店'),
    FrontPlot(196.53,221,17.6,'航标工艺社 / Instrument makers','makers',4,5,'brick','northlight','航 标 器 作'),
    FrontPlot(230,262,18.8,'百川商行 / Hundred Rivers merchants','merchant',5,6,'limestone','mansard','百 川 商 行'),
    FrontPlot(262.03,283,17.2,'海程保险 / Marine assurance','assurance',6,4,'porcelain','signal','海 程 保 险'),
    FrontPlot(291,311.3,17.2,'东堤信局 / East post rooms','post',4,4,'brick','pediment','东 堤 信 局'),
    FrontPlot(311.33,330,17.5,'水路书局 / Waterway books','books',4,4,'travertine','lantern','水 路 书 局'),
)
BLOCKS=((64,86),(108,162),(171,221),(230,283),(291,330))


def front_at(x):
    return far(x)+26


def occupies_ground(x,y,padding=0):
    off=y-front_at(x)
    return any(plot.left-padding<=x<=plot.right+padding and
               -.5-padding<=off<=plot.depth+.45+padding for plot in BUILDING_PLOTS)


class FrontBuilding(Building):
    def world(self,u,v,z):
        return (*self.plot.xy(u,v),FLOOR+z)


class Recess(Wall):
    def __init__(self,wall,depth):
        self.b,self.side,self.span=wall.b,wall.side,wall.span
        self.end=wall.end-depth


def party_side(plot,side):
    return ((side==1 and any(abs(other.left-plot.right)<.1 for other in BUILDING_PLOTS))
            or (side==3 and any(abs(other.right-plot.left)<.1 for other in BUILDING_PLOTS)))


def basement(b):
    p=b.plot
    h=FLOOR-REAR
    b.box(0,0,-h-.25,p.width,p.depth,.5,'granite')
    pitch=p.width/p.bays
    door_t=-p.width/2+(p.bays//2+.5)*pitch
    stair_x=-door_t
    stair_width=2.74
    stair_depth=4.10
    b.box(0,-stair_depth/2,-.075,p.width,p.depth-stair_depth,.15,'granite')
    for a,c in ((-p.width/2,stair_x-stair_width/2),(stair_x+stair_width/2,p.width/2)):
        b.box((a+c)/2,(p.depth-stair_depth)/2,-.075,c-a,stair_depth,.15,'granite')
    for idx in (0,1,3):
        wall=Wall(b,idx,p.width,p.depth)
        wall.box(0,-.17,-h/2,wall.span,.32,h,'granite')
    # The raised quay floor makes a half-sunken delivery vestibule towards the
    # old back lane. Doors span the missing plinth as well as the upper plinth.
    wall=Wall(b,2,p.width,p.depth)
    doorway=2.4
    for a,c in ((-p.width/2,door_t-doorway/2),(door_t+doorway/2,p.width/2)):
        wall.box((a+c)/2,-.15,-h/2,c-a,.30,h,'granite')
    for sign in (-1,1):
        wall.box(door_t+sign*.6,-.23,-h+.76,1.18,.08,1.52,'blue')
        wall.box(door_t+sign*.6,-.23,-h+1.91,1.07,.08,.77,'glass')
        wall.box(door_t+sign*.12,-.13,-h+.95,.055,.08,.37,'copper')
        wall.box(door_t+sign*1.25,-.20,-h+1.18,.14,.25,2.36,'limestone')
    wall.box(door_t,.07,-h+.012,2.54,.60,.055,'granite')
    wall.box(door_t,-.15,-h+2.38,2.63,.31,.16,'limestone')
    # Eleven risers ascend within the half-basement from a clear door landing.
    for j in range(11):
        height=h*(j+1)/11
        wall.box(door_t,-1.08-(j+.5)*.276,-h+height/2,
                 stair_width-.02,.277,height,'granite')


def arch(w,t,opening,spring,rise,band,key):
    # A shallow masonry arch has a true soffit and individual wedge joints.
    for j in range(12):
        aa,bb=pi*j/12,pi*(j+1)/12
        def at(a,r,v):
            return w.pt(t+(opening/2+r)*cos(a),v,spring+(rise+r)*sin(a))
        w.b.face((at(aa+.005,0,.16),at(bb-.005,0,.16),
                  at(bb-.005,band,.16),at(aa+.005,band,.16)),key)
        w.b.face((at(aa,0,-.36),at(bb,0,-.36),at(bb,0,.16),at(aa,0,.16)),'sand')
        x0=t+(opening/2+band)*cos(aa)
        x1=t+(opening/2+band)*cos(bb)
        w.b.face((at(aa,band,.02),at(bb,band,.02),w.pt(x1,.02,5.11),w.pt(x0,.02,5.11)),key)


def display(w,t,width,z,program,seed):
    """A door or working shop is visible from the covered pedestrian gallery."""
    rng=Random(seed)
    if program in ('hotel','exchange','customs','assurance','merchant'):
        w.box(t,-2.15,z+.60,width*.77,.72,1.12,'timber')
        w.box(t,-2.14,z+1.20,width*.82,.80,.11,'travertine')
        for sign in (-1,1):
            c=t+sign*width*.24
            w.box(c,-2.16,z+1.42,.06,.06,.39,'copper')
            w.box(c,-2.15,z+1.69,.46,.33,.17,'lamp')
        w.box(t,-3.15,z+2.73,width*.64,.12,.97,'timber')
        w.box(t,-3.05,z+2.73,width*.59,.05,.78,'linen')
        for k in range(7):
            w.box(t+(k-3)*.112,-3.008,z+2.76+.059*(k%3),.111,.025,.046,'blue')
    else:
        # Parcel cubbies, booksellers' fitted shelves and instruments share
        # their rectangular casework but have different contents.
        for row in range(3):
            z0=z+.62+row*.57
            w.box(t,-2.08,z0,width*.76,.56,.073,'timber')
            for k in range(6):
                c=t+(k-2.5)*width*.113
                if program=='makers':
                    w.box(c,-2.0,z0+.15,.27,.24,.22,'copper')
                    w.box(c,-2.0,z0+.33,.09,.11,.16,'metal')
                else:
                    w.box(c,-2.0,z0+.22,width*.090,.31,rng.uniform(.27,.43),
                          rng.choice(('plum','paper','blue','linen')))


def ground_floor(b,i):
    p=b.plot
    classical=p.use in ('customs','exchange','merchant','post')
    for side in range(4):
        wall=Wall(b,side,p.width,p.depth)
        if party_side(p,side):
            wall.box(0,-.15,2.68,wall.span,.30,5.36,p.skin)
            continue
        bays=p.bays if side%2==0 else 3
        pitch=wall.span/bays
        front=side==0
        depth=1.85 if front else .21
        showwall=Recess(wall,depth)
        for j in range(bays):
            t=-wall.span/2+(j+.5)*pitch
            seed=31*i+5*j+11*side
            pier=.68 if classical else .51
            opening=pitch-pier-.18
            wall.box(t-pitch/2+pier*.5,-.13,2.62,pier,.62,5.24,p.skin)
            if j==bays-1:
                wall.box(t+pitch*.5-.18,-.13,2.62,.36,.62,5.24,p.skin)
            wall.box(t-pitch*.5+pier*.5,.04,.21,pier+.22,.85,.42,'granite')
            if front and classical:
                arch(wall,t+.13,opening,3.35,1.05,.25,p.skin)
            else:
                wall.box(t,0,4.68,pitch,.61,.87,p.skin)
            door=front and j==(bays-1)//2 or side==2 and j==bays//2
            if door and side==2:
                showwall.face(t-opening/2,t+opening/2,-.36,.83,4.02,'glass')
                showwall.box(t,-.19,.78,opening,.16,.14,'copper')
            elif door:
                entry(showwall,t,opening,.035,4.12)
            else:
                workspace(showwall,t,opening,.15,4.04,front and (j+i)%3!=1,seed,office=False)
                if front:
                    display(showwall,t,opening,.15,p.use,seed)
            if front:
                if j%2==0:
                    wall.box(t,-.86,5.15,.54,.30,.10,'lamp')
                    b.lamp('quay arcade '+str(j),wall.pt(t,-.86,5.07),
                           wall.pt(t,-1.66,.21),.00013,.58)
                wall.box(t,-1.08,.045,pitch-.015,2.74,.105,'granite')
            wall.box(t,.17,5.20,pitch+.02,.88,.20,'limestone')
        wall.box(0,.04,5.35,wall.span+.14,.86,.17,'copper' if not classical else 'sand')
    b.box(0,0,5.38,p.width,p.depth,.22,'soffit')
    front=Wall(b,0,p.width,p.depth)
    tw=min(8.1,p.width*.48)
    front.box(0,.43,4.89,tw,.21,.60,'blue' if classical else 'metal')
    at=b.world(*front.pt(0,.55,4.91))
    normal=(sin(p.bearing),-cos(p.bearing),0)
    label(p.name+' / entry lettering',p.inscription,at,.42,normal,b.p['letter'])


def upper_floor(b,i,level,z,ht):
    p=b.plot
    modern=p.use in ('hotel','assurance','books')
    for side in range(4):
        wall=Wall(b,side,p.width,p.depth)
        if party_side(p,side):
            wall.box(0,-.16,z+ht/2,wall.span,.32,ht,p.skin)
            continue
        n=p.bays if side%2==0 else 3
        pitch=wall.span/n
        for j in range(n):
            seed=i*31+level*113+j+side*17
            t=-wall.span/2+(j+.5)*pitch
            pier=(.76 if j==0 else .62) if not modern else .37
            sill=.70 if not modern else .45
            head=.56 if not modern else .33
            window=pitch-pier
            window_t=t+.5*pier
            wall.box(t-pitch/2+pier/2,-.10,z+ht/2,pier,.49,ht,p.skin)
            wall.box(window_t,-.11,z+sill/2,window,.46,sill,p.skin)
            wall.box(window_t,-.11,z+ht-head/2,window,.46,head,p.skin)
            wall.box(window_t,.10,z+sill-.02,window+.18,.49,.12,'granite')
            active=(side==0 and (j//2+level+i)%4==0 or side in (1,3) and seed%9==0
                    or side==2 and seed%12==0)
            workspace(Recess(wall,.16),window_t,window,z+sill,ht-sill-head,active,seed,office=modern)
            if p.use in ('freight','makers','post'):
                for du in (-.27,.27):
                    wall.box(window_t+du*window,-.10,z+sill+(ht-sill-head)/2,
                             .059,.15,ht-sill-head,'metal')
                wall.box(window_t,.02,z+ht-head+.08,window+.24,.29,.12,'sand')
            if side==0 and p.use in ('customs','exchange') and level<p.floors-1:
                # A giant order spans the office floors of the two money houses.
                pier_t=t-pitch/2+pier/2
                wall.box(pier_t,.27,z+ht/2,.62,.79,ht,'travertine')
                if level in (1,p.floors-2):
                    h=z+.32 if level==1 else z+ht-.35
                    wall.box(pier_t,.32,h,.96,.92,.51,'limestone')
            if side==0 and p.use=='assurance':
                wall.box(t-pitch/2+.08,.27,z+ht/2,.11,.77,ht,'copper')
        wall.box(0,.03,z+ht-.09,wall.span+.07,.58,.17,'limestone' if modern else p.skin)
        if p.use=='hotel' and side==0 and level in (2,4):
            wall.box(0,.62,z+.05,wall.span+.42,1.48,.19,'porcelain')
            for k in range(2*n+1):
                t=wall.span*(k/(2*n)-.5)
                wall.box(t,1.19,z+.52,.068,.075,.93,'copper')
            wall.box(0,1.19,z+1.01,wall.span,.095,.085,'copper')
            wall.face(-wall.span/2,wall.span/2,1.17,z+.21,z+.92,'glass')
    b.box(0,0,z+ht-.07,p.width,p.depth,.16,'soffit')


def lantern_tower(b,u,v,z):
    # A stepped copper lookout has a usable stairhead and glazed lantern on
    # all four faces. The two corner lookouts are different sizes and heights.
    k=.88 if b.plot.use=='assurance' else 1.
    w=6.1*k
    b.box(u,v,z+.68,w+1.7,w+1.6,1.36,'limestone')
    b.box(u,v,z+2.95,w-.68,w-.73,3.24,'blue')
    for side in range(4):
        def q(a,dist,h):
            co=((a,-dist),(dist,a),(-a,dist),(-dist,-a))[side]
            return (u+co[0],v+co[1],z+h)
        opening=w-.94
        b.face([q(a,w/2-.08,h) for a,h in ((-opening/2,1.61),(opening/2,1.61),
                                             (opening/2,4.40),(-opening/2,4.40))],'glass')
        for j in range(5):
            b.beam(q(opening*(j/4-.5),w/2-.05,1.54),
                   q(opening*(j/4-.5),w/2-.05,4.41),.078,'copper',8)
        b.face((q(-w/2-.43,w/2+.43,4.66),q(w/2+.43,w/2+.43,4.66),
                q(.47,.47,6.72),q(-.47,.47,6.72)),'copper')
    b.box(u,v,z+4.54,w+.86,w+.86,.27,'sand')
    b.box(u,v,z+6.67,.91,.91,.33,'copper')
    b.beam((u,v,z+6.79),(u,v,z+8.18),.066,'copper',10)


def roof(b,z):
    p=b.plot
    w,d=p.width,p.depth
    roof_edge(b,w,d,z,p.skin)
    wall=Wall(b,0,w,d)
    for rise,width,depth,mat_key in ((-.26,.32,.65,'limestone'),(.12,.58,.94,'sand'),
                                     (.28,.38,1.03,'limestone')):
        wall.box(0,.14,z+rise,w+width,depth,.18,mat_key)
    if p.crown=='signal':
        lantern_tower(b,(-1 if p.use=='customs' else 1)*(w*.5-4.6),-.5*d+4.15,z+.36)
        lantern(b,w*.10,d*.17,w*.32,d*.33,z+.23,1.61)
    elif p.crown=='pediment':
        half=w*(.29 if p.use=='exchange' else .35)
        front=-d/2-.38
        for y in (front,front+2.48):
            b.face(((-half,y,z+.26),(half,y,z+.26),(0,y,z+3.12)),'travertine')
        for sign in (-1,1):
            b.face(((0,front,z+3.23),(sign*half,front,z+.36),
                    (sign*half,front+2.48,z+.36),(0,front+2.48,z+3.23)),'copper')
        lantern(b,0,d*.12,w*.71,d*.42,z+.36,2.95)
    elif p.crown=='mansard':
        for sign in (-1,1):
            b.face(((-w*.49,sign*d*.49,z+.45),(w*.49,sign*d*.49,z+.45),
                    (w*.44,sign*d*.32,z+3.56),(-w*.44,sign*d*.32,z+3.56)),'slate')
            b.face(((sign*w*.49,-d*.49,z+.45),(sign*w*.49,d*.49,z+.45),
                    (sign*w*.44,d*.32,z+3.56),(sign*w*.44,-d*.32,z+3.56)),'slate')
        b.box(0,0,z+3.58,w*.88,d*.64,.12,'zinc')
        for j in range(p.bays-1):
            u=w*((j+1)/p.bays-.5)
            b.box(u,-d*.408,z+1.72,1.93,1.42,2.39,'limestone')
            b.box(u,-d*.408-.73,z+1.76,1.41,.09,1.72,'glass')
            b.box(u,-d*.409,z+2.98,2.14,1.67,.21,'zinc')
    elif p.crown=='terrace':
        for x in (-w*.30,0,w*.30):
            for y in (-d*.233,d*.27):
                b.box(x,y,z+1.62,.21,.22,3.24,'copper')
        b.box(0,.38,z+3.33,w*.77,d*.62,.25,'porcelain')
        b.box(0,.97*d*.25,z+1.52,w*.59,.21,3.04,'timber')
        for j in range(7):
            b.box((j-3)*w*.088,.75,z+1.06,w*.065,1.21,.81,'timber')
        b.lamp('hotel roof',(-w*.13,.2,z+3.16),(0,.8,z+.5),.00035,2.4)
    elif p.crown=='northlight':
        for k in (-1,0,1):
            lantern(b,k*w*.30,.4,w*.28,d*.81,z+.37,2.84)
    else:
        lantern(b,0,.35,w*.79,d*.61,z+.37,2.57)


def build():
    section('东埠沿江街廓 / East Bund frontage')
    p=palette()
    p['travertine']=mat('Bund / honey honed travertine',(.59,.47,.32),.69,grain=.16)
    p['porcelain']=mat('Bund / pale salt glazed faience',(.49,.558,.505),.38,.12,grain=.085)
    p['letter']=mat('Bund / ivory enamel fascia',(.89,.76,.48),.44,.09,emission=.38)
    out=[]
    for i,plot in enumerate(BUILDING_PLOTS):
        b=FrontBuilding(plot,p)
        basement(b)
        ground_floor(b,i)
        z=5.46
        floor_h=3.78 if plot.use in ('exchange','merchant','customs') else 3.59
        for level in range(1,plot.floors):
            upper_floor(b,i,level,z,floor_h)
            z+=floor_h
        roof(b,z)
        obj=b.finish()
        obj['Facade x range m']=(plot.left,plot.right)
        obj['Quay floor m']=FLOOR
        obj['Upper cornice m']=FLOOR+z
        out.append(obj)
    print('EAST BUND',len(out),'adjoining frontages on',len(BLOCKS),'blocks,',
          sum(ob['Facade rooms'] for ob in out),'furnished bays',flush=True)
    return out
