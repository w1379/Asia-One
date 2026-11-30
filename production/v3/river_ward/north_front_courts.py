"""The landward wings of the archive, library and maritime workshops."""
from dataclasses import dataclass
from math import cos, pi, sin

from river_ward import approach
from river_ward.common import Batch, far, label, section
from river_ward.north_bank_buildings import (
    Building, FLOOR, PLOTS, Wall, lantern, palette, path, roof_edge, storey,
)


@dataclass(frozen=True)
class Wing:
    name: str
    x: float
    y: float
    bearing: float
    width: float
    depth: float
    floors: int
    skin: str
    use: str

    def xy(self,u,v):
        c,s=cos(self.bearing),sin(self.bearing)
        return self.x+u*c-v*s,self.y+u*s+v*c

    def contains(self,x,y,pad):
        dx,dy=x-self.x,y-self.y
        c,s=cos(self.bearing),sin(self.bearing)
        u,v=dx*c+dy*s,dy*c-dx*s
        return abs(u)<self.width/2+pad+1.1 and -self.depth/2-pad-5.6<v<self.depth/2+pad+1.1


archive, works = PLOTS[0], PLOTS[4]
WINGS=(
    Wing('商埠图档院 / Port records court',*archive.xy(-43.8,-1.5),archive.bearing,
         31.0,24.0,13,'brick','records'),
    Wing('制图局 / Mapmakers court',-47.0,391.2,0,24.0,24.0,17,'limestone','atlas'),
    Wing('商船设计院 / Marine design court',*works.xy(41.6,1.8),works.bearing,
         28.,23.,11,'sand','marine'),
)
RETURNS=(
    Wing('桥港报关廊 / Customs brokers row',20.1,340.0,pi/2,46.,12.6,4,'limestone','brokers'),
    Wing('理货行 / Tally merchants row',63.8,345.,-pi/2,48.,12.8,3,'brick','merchants'),
)


def contains(x,y,pad=0):
    return any(plot.contains(x,y,pad) for plot in (*WINGS,*RETURNS))


def crown(b,w,d,z):
    p=b.plot
    if p.use=='records':
        # Copper-clad indexing room at the upper terrace. There is a real
        # ventilated loggia beneath the hipped roof, visible against the drum.
        lantern(b,0,0,w*.83,d*.74,z+.45,4.7)
        for k in range(6):
            b.box(-w*.35+w*.14*k,0,z+1.0,.22,d*.75,1.54,'copper')
    elif p.use=='atlas':
        # Three fluted piers terminate in a setback art-deco crown.
        b.box(0,0,z+1.65,w*.77,d*.73,3.30,'limestone')
        b.box(0,0,z+3.74,w*.59,d*.53,.93,'copper')
        for s in (-1,1):
            for k in (-1,0,1):
                b.box(k*w*.19,s*d*.365,z+2.45,.46,.49,4.9,'limestone')
            b.box(0,s*d*.371,z+1.57,w*.62,.10,.16,'lamp')
        b.box(0,0,z+4.64,w*.42,d*.38,.92,'zinc')
    else:
        # Working exhaust stacks and an aluminium sawtooth plant enclosure.
        for k in range(3):
            lantern(b,0,(k-1)*d*.24,w*.85,d*.24,z+.36,2.38)
        for j in range(2):
            b.beam((w*.34,-2+j*2.5,z+.38),(w*.34,-2+j*2.5,z+4.5-j*.81),.34,'metal',16)


def build_court(index,p):
    plot=WINGS[index]
    b=Building(plot,p)
    w0,d0=plot.width,plot.depth
    w,d=w0,d0
    # The forecourt abuts the older parcel rather than surrounding the new wing.
    b.box(0,-1.85,-.185,w0+2.2,d0+7.0,.37,'granite')
    z=0.
    for floor in range(plot.floors):
        if floor in (3,plot.floors-3):
            roof_edge(b,w,d,z,'limestone' if index!=2 else 'metal')
            w-=3.7 if floor==3 else 3.1
            d-=3.4 if floor==3 else 2.9
        step=4.75 if not floor else 3.64 if index==0 else 3.88
        b.box(0,0,z+.07,w+.22,d+.22,.14,'concrete')
        storey(b,w,d,z,step,max(4,round(w/4.7)),plot.skin,8137+307*index+71*floor,
               ground=floor==0,office=True)
        if index==1 and floor>2:
            for side in (0,2):
                wall=Wall(b,side,w,d)
                for j in (-1,0,1):
                    wall.box(j*w*.33,.34,z+step*.5,.41,.65,step,'limestone')
        if index==0 and floor%3==2:
            for side in range(4):
                wall=Wall(b,side,w,d)
                wall.box(0,.23,z+step-.18,wall.span+.45,.61,.32,'sand')
        if index==2 and floor in (3,6,9):
            for side in (0,2):
                wall=Wall(b,side,w,d)
                wall.box(0,.62,z+.97,wall.span+1.32,1.45,.17,'zinc')
        z+=step
    b.box(0,0,z,w+.22,d+.22,.23,'slate')
    roof_edge(b,w,d,z,'limestone')
    crown(b,w,d,z)
    # Shared passage entrance, downlights and sign band below the first
    # cornice. Real pin lights give the pale fronts a readable edge at dusk.
    b.box(0,-d0/2-1.43,3.85,w0*.85,3.05,.20,'copper')
    for j in range(5):
        u=(j-2)*w0*.18
        b.box(u,-d0/2-2.58,1.88,.205,.22,3.76,'metal')
        if not j%2:
            b.lamp('arcade', (u,-d0/2-1.40,3.70),(u,-d0/2-.22,.8),.00016,1.3)
    if index!=2:
        for s in (-1,1):
            b.lamp('parapet', (s*w*.37,-d*.54,z-.40),
                   (s*w*.28,-d*.40,z+2.55),.00012,.65)
    ob=b.finish()
    ob['Stepped floors']=plot.floors
    ob['Main roof above sill (m)']=z


def bridge_street(p):
    # These two street walls turn inland. The old approach remains the axis
    # of the district; from the water one can see shops through the bridge gap.
    walks=Batch()
    for i,plot in enumerate(RETURNS):
        b=Building(plot,p)
        w,d=plot.width,plot.depth
        level=approach.grade(plot.y)+approach.lift(plot.y)+.025
        z=level-FLOOR
        b.box(0,0,z-.64,w+.36,d+.55,1.28,'granite')
        for f in range(plot.floors):
            h=4.4 if not f else 3.43
            b.box(0,0,z+.052,w+.31,d+.41,.13,'concrete')
            storey(b,w,d,z,h,9 if not i else 10,plot.skin,297+f*31+i*113,
                   ground=f==0,office=False)
            z+=h
        b.box(0,0,z,w+.37,d+.42,.16,'slate')
        roof_edge(b,w,d,z,'limestone')
        if i==1:
            for j in (-1,0,1):
                lantern(b,w*.295*j,0,w*.22,d*.73,z+.22,2.2)
        else:
            for end in (-1,1):
                b.box(end*(w*.5-2.25),0,z+.95,4.5,d+.09,1.90,'sand')
                b.box(end*(w*.5-2.25),0,z+1.98,4.9,d+.54,.24,'zinc')
        b.box(0,-d/2-1.05,level-FLOOR+3.43,w-1.1,2.34,.19,'copper')
        for j in range(9):
            u=(j-4)*w*.109
            b.box(u,-d/2-1.89,level-FLOOR+1.69,.16,.23,3.39,'metal')
            if j%3==1:
                b.lamp('colonnade', (u,-d/2-.76,level-FLOOR+3.30),
                       (u,-d/2-.36,level-FLOOR+.82),.00013,1.05)
        b.finish()
        # A full sidewalk connects the arcade to the retained graded street
        # with no lawn gaps. Shop thresholds and the road keep their own levels.
        sign=-1 if not i else 1
        def profile(y):
            x=plot.x-sign*d/2
            edge=approach.axis(y)+sign*sum(approach.widths(y))
            h=approach.grade(y)+approach.lift(y)+.015
            return [(x,y,level+.005),(x-sign*2.18,y,level+.005),
                    ((edge+x-sign*2.18)/2,y,(h+level)/2+.003),(edge,y,h+.001)]
        for j in range(round(w)):
            a=profile(plot.y-w/2+j)
            c=profile(plot.y-w/2+j+1)
            for k in range(3):
                pts=(a[k],a[k+1],c[k+1],c[k])
                walks.face(pts if sign<0 else pts[::-1],p['granite'] if k<2 else p['sand'])
    walks.finish('桥港 / arcades and sloped sidewalks to the old office street')


def gauge_house(p):
    # The operational kiosk stays inside an open bridge-head loggia. Its
    # gauge lantern stands beside the original roof on the old service court.
    b=Batch()
    y=far(18)+34
    for x in (6.15,11.6,17.1,23.7):
        for off in (-4.67,4.67):
            b.box((x,y+off,-.03),(.34,.36,2.58),p['metal'])
            b.box((x,y+off,-1.15),(.56,.59,.34),p['granite'])
    b.box((15.0,y,1.60),(19.9,10.45,.28),p['limestone'])
    b.box((15.0,y,1.84),(20.28,10.66,.18),p['copper'])
    x=22.90
    for base,w,h in ((-1.31,3.73,4.48),(3.17,3.39,3.04),(6.21,2.98,3.28)):
        b.box((x,y+1.7,base+h*.5),(w,w,h),p['limestone'])
        b.box((x,y+1.7,base+h),(w+.36,w+.36,.16),p['zinc'])
    b.box((x,y+.181,7.70),(1.59,.09,2.46),p['blue'])
    for j in range(8):
        b.box((x-.18,y+.123,6.65+j*.295),(.75 if j%2==0 else .39,.06,.053),p['sand'])
    for dx in (-1.25,1.25):
        for dy in (-1.25,1.25):
            b.box((x+dx,y+1.7+dy,10.60),(.15,.15,2.18),p['metal'])
    b.box((x,y+1.7,10.39),(1.45,1.45,1.68),p['lamp'])
    b.box((x,y+1.7,11.75),(3.49,3.49,.22),p['copper'])
    b.beam((x,y+1.7,11.76),(x,y+1.7,14.15),.083,p['metal'],10)
    label('北堤桥务 / bridge control','北 堤 桥 务',(15,y-5.25,1.59),.38,(0,-1,0),p['limestone'])
    b.finish('北堤桥务 / kiosk loggia and navigation signal lantern')


def build():
    section('北岸街坊内院 / North quay courts')
    p=palette()
    for index in range(3):
        build_court(index,p)
    bridge_street(p)
    gauge_house(p)
    passage=Batch()
    west,central,east=WINGS
    # Aprons on the two rotated parcels connect along the operation yards.
    # The library's court turns around its retained east eave to the loggia.
    for plot,host in ((west,archive),(east,works)):
        a=plot.xy(0,-plot.depth/2-3.8)
        b=host.xy(0,-host.depth/2-4.75)
        path(passage,[(*a,FLOOR+.014),(*b,FLOOR+.014)],3.85,p)
    x,y=central.xy(0,-central.depth/2-4.55)
    path(passage,[(x,y,FLOOR+.014),(x,365.15,FLOOR+.014),(-56,362.6,FLOOR+.014),
                  (-65,362.6,FLOOR+.014)],3.1,p)
    passage.finish('北岸街坊内院 / passages to the archive, library and workshops')
