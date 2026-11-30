"""North-bank tie-in, from the bridge's shared service court to the retained local street.

Survey metres measured on Luyin's cylinder. The three existing office rows use
the gap at x=46.65. The low lawn ends at y=811.33, short of the old roadway.
A retained approach spans this last break in the surveyed ground.
"""
from math import ceil, pi, sin, sqrt

import bpy

from river_ward.common import Batch, HEIGHT, far, mat, point


START=far(40)+38
# The southern edge of the original 03–06 km local street. A long shallow chord
# is almost straight in plan, but its actual surface heights are ray-tested.
def old_edge(x):
    return 832.70+(x+5.70)*(848.50-832.70)/(131.40+5.70)


END=old_edge(40)+.065
CROSS=631.5


def clamp(value):
    return min(1.0,max(0.0,value))


def ease(t):
    t=clamp(t)
    return t*t*(3-2*t)


def axis(y):
    # A broad compound curve turns from bridge alignment into the office gap,
    # then back towards the normal of the old diagonal road.
    # Keep the outer running lane outside a particularly low branch at
    # y=596.2. This shallow deflection clears the office front beyond y=609.
    branch_clearance=1.85*sin(pi*clamp((y-573)/36))**2
    return 40+6.65*ease((y-315)/159)+branch_clearance-6.65*clamp((y-722)/(END-722))**2


def grade(y):
    return (-1.289-1.875*ease((y-314)/78)
            -.508*ease((y-811.65)/(END-811.65)))


def widths(y):
    t=ease((y-(START+8))/67)
    r=6-2.65*t
    walk=4-1.82*t
    distance=END-y
    if distance<7.5:
        r+=7.5-sqrt(max(0,7.5**2-(7.5-max(0,distance))**2))
    return r,walk


def lift(y):
    # Table is flush to the receiving court on both sides of the bridge. Two
    # further crossings lower the kerb without a vertical step on the footway.
    near=.14*(1-ease((y-START)/3))+.127*ease((y-START-15)/4.5)
    at_stalls=1-ease((4.1-abs(y-CROSS))/1.95)
    at_grid=1-ease((4.3-abs(y-(END-12)))/2)
    return min(near,.127*at_stalls,.127*at_grid,.127*ease((END-y-.3)/1.9))


def location(y,offset,z):
    x=axis(y)+offset
    skew=(old_edge(x)-old_edge(axis(y)))*ease((y-(END-24))/24)
    return (x,y+skew,z)


def palette():
    return {key:mat('North shore / '+key,c,r,m,grain=g) for key,c,r,m,g in (
        ('asphalt',(.089,.101,.103),.88,0,.045),('walk',(.357,.350,.302),.76,.02,.06),
        ('edging',(.412,.403,.339),.72,.03,.08),('batter',(.143,.198,.103),.93,0,.26),
        ('wall',(.309,.32,.291),.79,0,.11),('white',(.75,.732,.59),.72,0,.035),
        ('yellow',(.55,.402,.14),.70,0,.035),('metal',(.07,.123,.115),.48,.61,.03),
        ('steel',(.417,.449,.426),.36,.64,.03),('brass',(.459,.333,.136),.44,.60,.04),
        ('door',(.088,.166,.173),.24,.45,.065),('dark',(.054,.064,.061),.72,.10,.045))}


def inherited_road_grade():
    # Read the actual triangle of the retained mesh for the new stop line,
    # zebra and opposite ramp. This also accounts for the cylinder chord.
    ob=next(o for o in bpy.context.scene.objects
            if o.name.startswith('Road and walking network') and '03–06' in o.name)
    inv=ob.matrix_world.inverted()
    def surface(x,y):
        start=point(x,y,2)
        a=inv@start; end=inv@point(x,y,-12)
        ok,hit,_,_=ob.ray_cast(a,(end-a).normalized(),distance=(end-a).length)
        if not ok:
            raise ValueError(f'North approach has no original road at {(x,y)}')
        pos=ob.matrix_world@hit
        return 4000-HEIGHT-1000*sqrt(pos.y**2+pos.z**2)
    return surface


def build():
    p=palette(); pavement=Batch(); fittings=Batch()
    original=inherited_road_grade()
    def pavement_z(y,d=0):
        x,real_y,_=location(y,d,0)
        if y>END-12:
            blend=ease((y-END+12)/12)
            return (1-blend)*grade(y)+blend*(original(x,old_edge(x)+.25)+.006)
        return grade(y)
    def transverse(y,d,h=0):
        return location(y,d,pavement_z(y,d)+h)
    def station(y):
        r,w=widths(y)
        h=lift(y)
        # A common granite table at the court allows turning into the water
        # laboratory from the connector without cutting through a raised kerb.
        top=[transverse(y,-r),transverse(y,r),
             transverse(y,-r,.015+h),transverse(y,-r-w,.015+h),
             transverse(y,r,.015+h),transverse(y,r+w,.015+h)]
        return top
    stops=sorted(set([START,END,*[START+3.2*i for i in range(1,ceil((END-START)/3.2))],
                      314,392,811.35,CROSS-4.1,CROSS-2.15,CROSS+2.15,CROSS+4.1,
                      END-16.3,END-14.3,END-9.7,END-7.7,
                      *[END-j*.50 for j in range(16)],END-.12]))
    for y0,y1 in zip(stops,stops[1:]):
        a,c=station(y0),station(y1)
        paving=p['walk'] if y0<START+15 else p['asphalt']
        pavement.face([a[0],a[1],c[1],c[0]],paving)
        for outer,inside,edge,side in ((3,2,0,-1),(5,4,1,1)):
            pavement.face([a[inside],a[outer],c[outer],c[inside]] if side==1
                          else [a[outer],a[inside],c[inside],c[outer]],p['walk'])
            pavement.face([a[inside],c[inside],c[edge],a[edge]],p['edging'])
            u,v=a[outer],c[outer]
            # At the old street the ground drops to a structural bay of the drum;
            # retaining walls carry the shoulders down to the existing structure.
            if y0>=811.34:
                pavement.face((u,v,(v[0],v[1],-10.70),(u[0],u[1],-10.70)),p['wall'])
            elif y1>=START+12:
                zz=-3.34
                dx=side*max(.28,(max(u[2],v[2])-zz)*1.17)
                pavement.face((u,v,(v[0]+dx,v[1],zz),(u[0]+dx,u[1],zz)),p['batter'])
            r0,r1=widths(y0)[0],widths(y1)[0]
            pavement.face((transverse(y0,side*(r0+.03),lift(y0)+.021),
                           transverse(y0,side*(r0+.21),lift(y0)+.021),
                           transverse(y1,side*(r1+.21),lift(y1)+.021),
                           transverse(y1,side*(r1+.03),lift(y1)+.021)),p['edging'])
    # Marking intervals keep the tables and intersection mouth clear. Raised
    # kerbs never interrupt the two pedestrian desire lines.
    for y in range(325,int(END)-17,10):
        if abs(y-CROSS)<8:continue
        pavement.face((transverse(y,-.054,.010),transverse(y,.054,.010),
                       transverse(y+3.1,.054,.010),transverse(y+3.1,-.054,.010)),p['yellow'])
    for yy in (CROSS,END-12):
        for k in range(8):
            left=-3.22+k*.82;right=left+.39
            pavement.face([transverse(yy-1.72,left,.012),transverse(yy-1.72,right,.012),
                           transverse(yy+1.72,right,.012),transverse(yy+1.72,left,.012)],p['white'])
    for xx in (.54,1.51,2.48):
        pavement.face((transverse(END-15.31,xx,.012),transverse(END-15.31,xx+.46,.012),
                       transverse(END-16,xx+.23,.012)),p['white'])
    # The central delivery offices now have a pair of genuinely connected,
    # sheltered entries at the same marked crossing.
    for side,wall in ((-1,26.86),(1,53.32)):
        x=axis(CROSS);r,w=widths(CROSS); kerb=x+side*(r+w)
        sill=-3.093
        pavement.face(((kerb,CROSS-1.79,pavement_z(CROSS-1.79)+.019),
                       (kerb,CROSS+1.79,pavement_z(CROSS+1.79)+.019),
                       (wall-side*.15,CROSS+1.79,sill),(wall-side*.15,CROSS-1.79,sill)),p['walk'])
        xx=wall-side*.126
        fittings.box((xx,CROSS,sill+1.35),(.21,3.16,2.69),p['metal'])
        for dy in (-.704,.704):
            fittings.box((xx-side*.128,CROSS+dy,sill+1.29),(.055,1.34,2.42),p['door'])
            fittings.box((xx-side*.156,CROSS+dy,sill+.24),(.038,1.27,.31),p['steel'])
            sy=1 if dy<0 else -1
            fittings.box((xx-side*.203,CROSS+dy+sy*.523,sill+1.11),(.084,.038,.37),p['brass'])
        fittings.box((xx-side*.63,CROSS,sill+2.84),(1.43,3.68,.16),p['edging'])
        fittings.box((xx-side*.45,CROSS,sill+2.749),(.17,2.56,.025),p['white'])
    # Pedestrian crossing of the old street continues the east footway through
    # a short landing into the retained granite allotment north of the roadway.
    walk_x=axis(END)+widths(END)[0]+1.08
    near_edge=old_edge(walk_x)
    old_width=13.79
    for k in range(14):
        yy=near_edge+.26+k*.96
        coords=[(xx,y,original(xx,y)+.015) for xx,y in
                ((walk_x-1.35,yy),(walk_x+1.35,yy+.31),(walk_x+1.35,yy+.74),(walk_x-1.35,yy+.43))]
        pavement.face(coords,p['white'])
    # Land beyond the granite road edge on its own graded sidewalk. The short
    # coping wings seal the narrow gap between grid and cylinder-surface levels.
    start=near_edge+old_width-.085
    end=start+28.0
    def landing(y,d):
        x=walk_x+d
        yy=y+(old_edge(x)-near_edge)
        bottom=original(x,end+(old_edge(x)-near_edge)+.20)+.010
        top=original(x,old_edge(x)+old_width-.4)+.006
        zz=top+(bottom-top)*ease((y-start)/(end-start))
        return (x,yy,zz)
    for j in range(14):
        y=start+2*j
        q=[landing(y,-1.50),landing(y,1.50),landing(y+2,1.50),landing(y+2,-1.50)]
        pavement.face(q,p['walk'])
        for i,k in ((0,3),(1,2)):
            a,d=q[i],q[k]
            pavement.face((a,d,(*d[:2],-5.19),(*a[:2],-5.19)),p['wall'])
    # Only the short retaining-wall section needs parapets.
    for side in (-1,1):
        previous=None
        for y in [811.40+1.65*i for i in range(15)]+[END-2.35,END-1.05,END-.31,END-.065]:
            r,w=widths(y); px,py,pz=transverse(y,side*(r+w-.11),lift(y)+.015)
            fittings.beam((px,py,pz),(px,py,pz+1.07),.034,p['metal'])
            if previous:
                for zz,rr in ((.52,.013),(1.03,.035)):
                    fittings.beam((previous[0],previous[1],previous[2]+zz),(px,py,pz+zz),rr,p['metal'])
            previous=(px,py,pz)
    for i,y in enumerate(range(355,800,42)):
        side=1 if i%2 else -1;r,w=widths(y)
        px,py,z=transverse(y,side*(r+w-.22),lift(y)+.015)
        fittings.beam((px,py,z),(px,py,z+5.15),.071,p['metal'],10)
        fittings.beam((px,py,z+4.91),(px-side*.68,py,z+5.27),.042,p['metal'])
        fittings.box((px-side*.73,py,z+5.28),(.77,.22,.090),p['metal'])
        fittings.box((px-side*.74,py,z+5.22),(.66,.171,.026),p['white'])
    pavement.finish('北岸联络路 / greenway, office access and old-grid junction')
    fittings.finish('北岸联络路 / office portals, approach parapets and lanterns')
