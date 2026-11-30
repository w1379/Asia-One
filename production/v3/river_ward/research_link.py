"""Shared clinical research floor above Market Street, in surveyed local metres."""
from dataclasses import dataclass
from math import hypot

from river_ward.common import Batch, label


@dataclass(frozen=True)
class Entry:
    side: int
    bay: int
    x: float
    y: float
    inward: int


ENTRIES = {
    'Estuary Clinic': Entry(0,3,74.0,-104.85,1),
    'Eastbank Centre': Entry(2,10,80+23-10.5*46/17,-126.0,-1),
}
# Top of the actual slab on the second upper floor, millimetre-matched at both ends.
LEVEL=8.705
OPENING=2.12
HEAD=2.66


def block(b,x0,x1,y0,y1,z0,z1,m):
    if min(x1-x0,y1-y0,z1-z0)>.002:
        b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),m)


def core(b,outline,z0,top,step,p,e):
    """Remove a real reception room AND its full-depth connecting corridor.

    From reception the corridor crosses to the other perimeter of the office
    floor. The rooms either side occupy the core; no hidden cube fills the door.
    """
    x0,y0=outline[0]
    x1,y1=outline[2]
    x0,x1,y0,y1=x0+2.4,x1-2.4,y0+2.4,y1-2.4
    h=z0+step
    block(b,x0,x1,y0,y1,z0,h,p['paper'])
    block(b,x0,x1,y0,y1,h+step,top,p['paper'])
    join=e.y+e.inward*9.4
    near=(y0,join) if e.inward>0 else (join,y1)
    far=(join,y1) if e.inward>0 else (y0,join)
    for part,(a,c) in ((near,(e.x-3.85,e.x+3.85)),(far,(e.x-1.24,e.x+1.24))):
        block(b,x0,a,*part,h,h+step,p['paper'])
        block(b,c,x1,*part,h,h+step,p['paper'])
    # Furnished shared reception. Both the broad door and the axial route
    # through the core stay unobstructed to a width of at least 2.12 metres.
    for side in (-1,1):
        x=e.x+side*2.97
        y=e.y+e.inward*6.09
        b.box((x,y,LEVEL+.78),(1.00,3.64,.09),p['wood'])
        for end in (-1,1):
            b.box((x,y+end*1.46,LEVEL+.38),(.76,.093,.74),p['steel'])
        if side<0:
            for i in (-1,1):
                b.box((x,y+i*.83,LEVEL+.90),(.39,.32,.11),p['paper'])
                b.box((x-.27,y+i*.83,LEVEL+1.12),(.082,.51,.42),p['ink'])
        else:
            for i in range(3):
                yy=y+(i-1)*.68
                b.beam((x,yy,LEVEL+.83),(x,yy,LEVEL+1.10),.063,p['celadon'],12)
    for sign in (-1,1):
        xx=e.x+sign*1.75
        b.box((xx,e.y+e.inward*4.7,LEVEL+3.35),(.11,5.02,.075),p['warm'])
    b.box((e.x,e.y+e.inward*9.38,LEVEL+2.93),(2.88,.12,.49),p['green'])
    label('Clinic reception / research floor','合 研 层', (e.x,e.y+e.inward*9.27,LEVEL+2.95),
          .54,(0,-e.inward,0),p['letter'])


def split_sill(w,mid,dep,z,d,h,m):
    cut=OPENING/2+.08
    for a,b in ((-w.span/2,mid-cut),(mid+cut,w.span/2)):
        w.box((a+b)/2,dep,z,b-a,d,h,m)


def doors(w,u,baywidth,z,step,sill,glassheight,p):
    """Pocket sliders are modeled in their open position outside the route."""
    bottom=LEVEL
    for sign in (-1,1):
        x=u+sign*(OPENING/2+.10)
        w.box(x,.035,bottom+HEAD*.5,.15,.35,HEAD,p['brass'])
        # Glass panels are visibly parked in slim slots just inside the room.
        pocket=u+sign*(OPENING*.75+.10)
        w.panel(pocket,-.36,bottom+HEAD*.49,OPENING*.48,HEAD-.12,p['clear'])
        w.box(pocket,-.36,bottom+.18,OPENING*.48,.06,.13,p['steel'])
        w.box(pocket,-.36,bottom+HEAD-.10,OPENING*.48,.061,.082,p['steel'])
        w.box(u+sign*(OPENING*.51+.10),-.36,bottom+HEAD*.5,.053,.076,HEAD-.14,p['brass'])
        # Fixed sidelights and the plinth fill the rest of a wider clinic bay.
        available=(baywidth-OPENING-.28)/2
        if available>.10:
            xc=u+sign*(OPENING*.5+.14+available*.5)
            w.panel(xc,.03,z+sill+glassheight*.5,available-.03,glassheight,p['clear'])
    w.box(u,-.13,bottom+HEAD+.08,OPENING+.36,.68,.18,p['brass'])
    w.box(u,-.25,bottom+HEAD+.18,OPENING+.22,.20,.036,p['warm'])
    excess=step-HEAD-.23
    if excess>.06:
        w.panel(u,.043,bottom+HEAD+.17+excess/2,OPENING+.06,excess,p['clear'])


def build(p):
    b=Batch()
    a,c=ENTRIES['Eastbank Centre'],ENTRIES['Estuary Clinic']
    length=hypot(c.x-a.x,c.y-a.y)
    dx,dy=(c.x-a.x)/length,(c.y-a.y)/length
    def pt(s,u,z):
        return (a.x+s*dx+u*dy,a.y+s*dy-u*dx,z)
    def solid(s0,s1,u0,u1,z0,z1,material):
        pts=[pt(s,u,z) for z in (z0,z1) for s,u in ((s0,u0),(s0,u1),(s1,u1),(s1,u0))]
        b.solid(pts,((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),material)
    start,end=-.16,length+.16
    segments=11
    for i in range(segments):
        s0=start+(end-start)*i/segments
        s1=start+(end-start)*(i+1)/segments
        solid(s0,s1,-1.49,1.49,LEVEL-.23,LEVEL-.065,p['sill'])
        solid(s0+.004,s1-.004,-1.44,1.44,LEVEL-.065,LEVEL,p['sand'])
        solid(s0,s1,-1.56,1.56,LEVEL+2.81,LEVEL+2.93,p['green'])
        solid(s0+.05,s1-.05,-.84,.84,LEVEL+2.795,LEVEL+2.809,p['paper'])
        for side in (-1,1):
            u=side*1.42
            b.face([pt(s0+.045,u,LEVEL+.22),pt(s1-.045,u,LEVEL+.22),
                    pt(s1-.045,u,LEVEL+2.76),pt(s0+.045,u,LEVEL+2.76)],p['clear'])
            solid(s0,s1,u-.040,u+.040,LEVEL+.09,LEVEL+.24,p['steel'])
            solid(s0,s1,u-.045,u+.045,LEVEL+2.62,LEVEL+2.82,p['brass'])
            solid(s0,s1,side*1.29-.035,side*1.29+.035,LEVEL+1.03,LEVEL+1.095,p['wood'])
            if i%2==0:
                ss=(s0+s1)/2
                b.beam(pt(ss,side*1.26,LEVEL+1.055),pt(ss,side*1.43,LEVEL+.97),.020,p['steel'])
        if i%3==1:
            solid(s0+.36,s1-.36,-.07,.07,LEVEL+2.75,LEVEL+2.80,p['warm'])
    for i in range(segments+1):
        s=start+(end-start)*i/segments
        for side in (-1,1):
            u=side*1.42
            solid(s-.048,s+.048,u-.057,u+.057,LEVEL+.08,LEVEL+2.82,p['brass'])
    # Paired plate girders keep the external structure below the sightline.
    for side in (-1,1):
        u=side*1.05
        solid(start,end,u-.058,u+.058,LEVEL-.62,LEVEL-.21,p['green'])
        solid(start,end,u-.19,u+.19,LEVEL-.67,LEVEL-.60,p['green'])
        for s in (.29,length-.29):
            solid(s-.25,s+.25,u-.26,u+.26,LEVEL-.76,LEVEL-.66,p['coal'])
            solid(s-.43,s+.43,u-.32,u+.32,LEVEL-.88,LEVEL-.76,p['sill'])
    o=b.finish('Clinic / Eastbank shared research link')
    o['centreline at walk finish']=(a.x,a.y,LEVEL,c.x,c.y,LEVEL)
    o['clear door metres']=OPENING
