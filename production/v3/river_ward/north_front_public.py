"""Public ground for the north-bank merchant street, its alleys and quay stairs.

All heights are municipal survey metres. The existing high walk, bridge
crossing, pump court and berth stay in use. The shopfronts meet the top of the
levee and the old municipal institutions are served from the street below it.
"""
from math import atan2, ceil, cos, floor, hypot, pi, sin

import bpy

from river_ward import approach, north_front_east as east, north_front_west as west
from river_ward.common import Batch, HEIGHT, S0, X0, far, label, mat, point, section
from river_ward.north_bank_buildings import PLOTS, lane_y, path
from river_ward.panorama_quay import ShoreFrame, finishes, tangent
from river_ward.waterfront import bench, bridge_z, metal_beam


HIGH = -1.32
LOW = -3.06
EAST = east.BLOCKS
BLOCKS = west.BLOCK_RANGES + EAST
GAPS = ((-237.,-227.),(-167.,-156.),west.PASSAGE,(-75.,-64.),
        (86.,108.),(162.,171.),(221.,230.),(283.,291.))
PITS = (-292,-270,-250,-200,-127,-95,-49,-19,72,124,149,185,208,253,272,307,320)


def tree_pits():
    return [(x,far(x)+16.25,-1.365) for x in PITS]


def front(x):
    if x<=west.BLOCK_RANGES[-1][1]:
        return west.front_y(max(x,west.BLOCK_RANGES[0][0]))
    return far(x)+26


def back(x):
    if x<=west.BLOCK_RANGES[-1][1]:
        return west.back_y(max(x,west.BLOCK_RANGES[0][0]))
    if x<30:  # carry the rear street around the original pump court
        return lane_y(x)-2.7
    plot=min(east.BUILDING_PLOTS,key=lambda p:max(0,p.left-x,x-p.right))
    return east.front_at(x)+plot.depth


def rear_end(x):
    edge=max(back(x)+7.20,lane_y(x)+4.10)
    # The retained library loggia measures to y=361.97 at its foot.
    if -158<x<-62:
        return min(edge,361.96)
    return edge


def rear_level(x,y):
    # Follow the raised bridge abutment into each of the two back-street
    # junctions. Across the rest of the blocks all goods doors meet the lane.
    t=max(0,min(1,(x-2.5)/27.5)) if x<40 else max(0,min(1,(64-x)/14))
    bridge=(approach.grade(y)+approach.lift(y)+.013 if y>=approach.START
            else bridge_z(y)+.105)
    return LOW-.012+(bridge-(LOW-.012))*(t*t*(3-2*t))


def fit_paver(name,colors,width,row,mortar):
    """Flamed, quarry-toned flags. UVs follow the curved quay in real metres."""
    m=mat('Merchant quay / '+name,colors[0],.78,.015)
    tree=m.node_tree
    if tree.nodes.get('Quay running bond'):
        return m
    tex=tree.nodes.new('ShaderNodeTexBrick')
    tex.name='Quay running bond'
    tex.inputs['Scale'].default_value=1.
    tex.inputs['Brick Width'].default_value=width
    tex.inputs['Row Height'].default_value=row
    tex.inputs['Mortar Size'].default_value=mortar
    tex.inputs['Mortar Smooth'].default_value=.70
    tex.inputs['Color1'].default_value=(*colors[0],1)
    tex.inputs['Color2'].default_value=(*colors[1],1)
    tex.inputs['Mortar'].default_value=(*colors[2],1)
    tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['UV'],tex.inputs[0])
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.24
    bump.inputs['Distance'].default_value=.000002
    bump.invert=True
    tree.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m


def finish_ground(b,name):
    ob=b.finish('Merchant embankment / '+name)
    mesh=ob.data
    uv=mesh.uv_layers.new(name='Quarry courses, metres')
    coords=[]
    for v in mesh.vertices:
        p=ob.matrix_world@v.co
        x=(p.x-X0)*1000
        y=4000*((atan2(p.z,p.y)-S0/4+pi)%(2*pi)-pi)
        # Offset follows the river instead of projecting a rigid square grid
        # across the tapering shoreline.
        scale=hypot(1,(far(x+.5)-far(x-.5)))
        coords.append((x*1.05,(y-far(x))/scale,4000-HEIGHT-1000*hypot(p.y,p.z)))
    for poly in mesh.polygons:
        for i in poly.loop_indices:
            x,y,z=coords[mesh.loops[i].vertex_index]
            uv.data[i].uv=(x,y if abs(poly.normal.z)>.55 else z)
    return ob


def cuts(left,right,extras=(),spacing=2.8):
    stops=sorted({left,right,*[v for v in extras if left<v<right]})
    result=[]
    for a,c in zip(stops,stops[1:]):
        n=max(1,ceil((c-a)/spacing))
        result.extend(a+(c-a)*j/n for j in range(n))
    return result+[right]


def strip(b,a,c,low,high,grade,surface):
    q=((a,low(a)),(c,low(c)),(c,high(c)),(a,high(a)))
    b.face([(x,y,grade(x,y)) for x,y in q],surface)


def framed_hole(b,x,materials):
    soil=materials['soil']; metal=materials['steel']
    a,c=x-1.50,x+1.50
    y=lambda x,v: far(x)+v
    def quad(x0,x1,d0,d1,z,m):
        b.face(((x0,y(x0,d0),z),(x1,y(x1,d0),z),(x1,y(x1,d1),z),(x0,y(x0,d1),z)),m)
    quad(a,c,14.90,17.60,-1.365,soil)
    # Cast perforated quadrant covers ring an exposed, mulched rooting zone.
    for sign in (-1,1):
        i=a if sign<0 else c-.100
        quad(i,i+.100,14.90,17.60,HIGH-.008,metal)
        v=14.90 if sign<0 else 17.50
        quad(a+.1,c-.1,v,v+.100,HIGH-.008,metal)
    for j in range(34):
        xx=a+.125+j*.084
        aperture=.53*(max(0,1-((xx-x)/.75)**2))**.5
        for v,end in ((15.00,16.25-aperture),(16.25+aperture,17.50)):
            quad(xx,xx+.036,v,end,HIGH-.020,metal)


def forecourt(b,p):
    spans=[(-306,2.5),(64,330)]
    extras=[k for pair in GAPS for k in pair]+[x+d for x in PITS for d in (-1.5,1.5)]
    for a,c in spans:
        axis=cuts(a,c,extras,2.65)
        for l,r in zip(axis,axis[1:]):
            x=(l+r)/2
            if any(ga<x<gc for ga,gc in GAPS):
                continue
            bands=(12.81,13.07,14.90,17.60,17.73,18.07)
            for j,(t,u) in enumerate(zip(bands,bands[1:])):
                if j==2 and any(abs(x-v)<1.5 for v in PITS):
                    continue
                strip(b,l,r,lambda q:min(far(q)+t,front(q)+.13),lambda q:min(far(q)+u,front(q)+.13),
                      lambda xx,y:HIGH-.006,p[('kerb','paler','flags','kerb','setts')[j]])
            strip(b,l,r,lambda q:min(far(q)+bands[-1],front(q)+.13),lambda q:front(q)+.13,
                  lambda xx,y:HIGH-.006,p['flags'])
    for x in PITS:
        framed_hole(b,x,p)


def grade_breaks(x,museum):
    start=front(x)+.18
    if museum:
        w=max(0,min(1,(x-86)/5,(108-x)/5))
        start=start*(1-w)+(far(x)+15)*w
    end=back(x)+(2.25 if museum else .42)
    return start,end


def cross_level(x,y,museum=False,passage=False):
    start,end=grade_breaks(x,museum)
    t=max(0,min(1,(y-start)/(end-start)))
    if -167<=x<=-156:
        t=floor(t*11+1e-7)/11
    return (HIGH-.006)*(1-t)+rear_level(x,y)*t


def cross_streets(b,p):
    for ga,gc in GAPS:
        museum=ga==86.
        passage=(ga,gc)==west.PASSAGE
        stepped=ga==-167.
        width=gc-ga
        def upper(x):return far(x)+12.81
        def bottom(x):return rear_end(x)
        def grade(x,y):
            return cross_level(x,y,museum,passage)
        # The eastern museum entry opens into a full piazza. A lighter
        # crossing strip leads through it directly to the pump hall.
        columns=[ga,ga+.26,ga+width*.30,ga+width*.70,gc-.26,gc]
        if passage:
            columns=[ga,ga+.22,gc-.22,gc]
        for j,(l,r) in enumerate(zip(columns,columns[1:])):
            stations=cuts(l,r,spacing=.95)
            for a,c in zip(stations,stations[1:]):
                def stations_y(q):
                    start,end=grade_breaks(q,museum)
                    return (upper(q),start,end,bottom(q))
                ends={q:stations_y(q) for q in (a,c)}
                for band in range(3):
                    n=11 if stepped and band==1 else max(1,ceil((ends[a][band+1]-ends[a][band])/1.45))
                    for k in range(n):
                        m=p['kerb'] if j in (0,len(columns)-2) else p['flags'] if (passage or j==2) else p['setts']
                        if museum and band==1 and k in (3,10):
                            m=p['kerb']
                        def at(q,step,zstep=None):
                            y0,y1=ends[q][band:band+2]
                            y=y0+(y1-y0)*step/n
                            z=grade(q,y)
                            if stepped and band==1:
                                t=(k if zstep is None else zstep)/n
                                z=(HIGH-.006)*(1-t)+rear_level(q,y)*t
                            return q,y,z
                        b.face((at(a,k),at(c,k),at(c,k+1),at(a,k+1)),m)
                        if stepped and band==1:
                            b.face((at(a,k+1),at(c,k+1),at(c,k+1,k+1),at(a,k+1,k+1)),p['kerb'])
        if stepped:
            # This short slot runs into the projecting library loggia. Two
            # continuous brass rails mark the controlled flight of eleven risers.
            for x in (ga+1.43,gc-1.43):
                y0,y1=grade_breaks(x,False)
                lo,hi=LOW-.012,HIGH-.006
                for t in (0,.4,.8,1):
                    y=y0+(y1-y0)*t
                    b.beam((x,y,cross_level(x,y)),(x,y,hi+(lo-hi)*t+.98),.031,p['rail'])
                b.beam((x,y0-.36,hi+.98),(x,y0,hi+.98),.042,p['bronze'])
                b.beam((x,y0,hi+.98),(x,y1,lo+.98),.042,p['bronze'])
                b.beam((x,y1,lo+.98),(x,y1+.36,lo+.98),.042,p['bronze'])
        if museum:
            continue
        # Reveal the end of the raised shop plinth at each lane and return
        # its stonework down the sloping street to the goods door.
        for x,side in ((ga,-1),(gc,1)):
            for l,r in zip(cuts(front(x),back(x), spacing=1.6),cuts(front(x),back(x),spacing=1.6)[1:]):
                z0,z1=grade(x,l),grade(x,r)
                b.face(((x,l,z0),(x,r,z1),(x,r,z1-.43),(x,l,z0-.43)),p['basalt'])


def bridge_courts(b,p):
    for a,c in ((2.5,30),(50,64)):
        stops=cuts(a,c,spacing=1.8)
        for l,r in zip(stops,stops[1:]):
            # Both arms of the retained granite table run into the historical
            # pump-service apron beginning at offset +23. This piece occupies
            # just the gap between it and the levee. The north end is open.
            for low,high,material in ((12.81,13.12,'kerb'),(13.12,19.7,'flags'),(19.7,19.91,'kerb'),(19.91,23.05,'paler')):
                strip(b,l,r,lambda x:far(x)+low,lambda x:far(x)+high,
                      lambda x,y: HIGH-.006,p[material])
            # The station's smaller apron begins at +26 and stops at x25.
            # Fill only its outer landings; the tested service route stays open.
            if r<=19 or l>=62.2:
                strip(b,l,r,lambda x:far(x)+23.02,lambda x:far(x)+26.04,
                      lambda x,y:HIGH-.006,p['flags'])


def rear_street(b,p):
    # A service street along the backs of the built blocks. The stone shoulder
    # meets each goods sill. Its central band is hard-fired brick for loading.
    sections=((-306,30),(50,330))
    extras=([k for pair in GAPS for k in pair]+[2.5,22,62.2,64,-158,-62]+
            [q for plot in east.BUILDING_PLOTS for q in (plot.left,plot.right)])
    for a,c in sections:
        ax=cuts(a,c,extras,1.8)
        for l,r in zip(ax,ax[1:]):
            x=(l+r)/2
            if any(ga<x<gc for ga,gc in GAPS):
                continue
            def near(x):return max(back(x)-.10,far(x)+(47.08 if 2.5<x<64 else -100))
            def far_edge(x):return max(rear_end(x),near(x)+3.2)
            for low,high,m in ((0,.20,'flags'),(.20,.24,'kerb'),(.24,.76,'setts'),(.76,.80,'kerb'),(.80,1,'flags')):
                def station(x,t):
                    y=near(x)*(1-t)+far_edge(x)*t
                    xx=x
                    if x in (30,50) and y>=approach.START:
                        xx=approach.axis(y)+(1 if x>40 else -1)*sum(approach.widths(y))
                    return xx,y,rear_level(x,y)
                b.face((station(l,low),station(r,low),station(r,high),station(l,high)),p[m])
            for xx in (l,):
                y=far_edge(xx)
                if -158<xx<-62 and abs(y-361.96)<.02:
                    continue
                b.face(((l,far_edge(l),rear_level(l,far_edge(l))),(r,far_edge(r),rear_level(r,far_edge(r))),
                        (r,far_edge(r),-3.52),(l,far_edge(l),-3.52)),p['basalt'])

    # Reinstate each existing back-row entrance on the new street. These
    # spurs are deliberately separate from the deep courtyards of the offices.
    street_mats={'granite':p['kerb'],'sand':p['paler']}
    for plot in PLOTS:
        x,y=plot.xy(0,-plot.depth/2-4.9)
        if plot.use in ('bureau','institute'):
            r,w=approach.widths(y)
            xx=approach.axis(y)+(1 if x>45 else -1)*(r+w)
            path(b,[(x,y,LOW-.008),(xx,y,approach.grade(y)+approach.lift(y)+.012)],3.20,street_mats)
        else:
            sy=rear_end(x)-.06
            if y>sy:
                path(b,[(x,sy,rear_level(x,sy)+.009),(x,y,LOW-.008)],6.0 if plot.use=='works' else 4.10,street_mats)
    x=-112
    ey=363.31
    sy=rear_end(x)-.05
    if sy<ey:
        path(b,[(x,sy,LOW-.005),(x,ey,LOW-.005)],4.63,street_mats)


def street_ends(b,p):
    for x,sgn in ((-306,-1),(330,1)):
        outside=x+sgn*21
        # A tapered stair cheek and flared passage return to the old raised
        # walk round the end elevation. The opposite end meets the goods lane.
        right=front(x)-far(x)
        ax=cuts(min(x,outside),max(x,outside),spacing=1.4)
        for l,r in zip(ax,ax[1:]):
            def offset(q):
                t=abs(q-outside)/21
                return 13.06+(right-13.06)*t*t*(3-2*t)
            strip(b,l,r,lambda q:far(q)+12.81,lambda q:far(q)+offset(q),
                  lambda q,y:HIGH-.008,p['flags'])
            pts=[(q,far(q)+offset(q),HIGH-.008) for q in (l,r)]
            b.face((pts[0],pts[1],(*pts[1][:2],-3.37),(*pts[0][:2],-3.37)),p['basalt'])
        span=3.30
        for j in range(20):
            def pt(side,k):
                q=x+sgn*(.02+side*span)
                t=k/20
                y=far(x)+(right*(1-t)+(rear_end(x)-far(x))*t)
                return q,y,(1-t)*(HIGH-.008)+t*(LOW-.015)
            b.face((pt(0,j),pt(1,j),pt(1,j+1),pt(0,j+1)),p['setts'])


def chair(b,x,y,z,angle,p):
    c,s=cos(angle),sin(angle)
    def at(u,v,h):
        return (x+u*c-v*s,y+u*s+v*c,z+h)
    for u in (-.20,.20):
        for v in (-.19,.19):
            b.beam(at(u*.92,v*.94,.41),at(u*1.12,v*1.12,.01),.023,p['rail'])
        b.beam(at(u,-.19,.40),at(u,-.265,.84),.024,p['rail'])
    for j in range(4):
        y0=-.205+j*.11
        b.face([at(u,v,.445) for u,v in ((-.235,y0),(.235,y0),(.235,y0+.092),(-.235,y0+.092))],p['wood'])
    for h in (.65,.76):
        b.face([at(u,-.25,k) for u,k in ((-.235,h),(.235,h),(.235,h+.083),(-.235,h+.083))],p['cedar'])


def terrace(x,count,p):
    y=front(x)-3.05
    f=ShoreFrame(x,y,HIGH-.006,tangent(far,x))
    for j in range(count):
        xx=(j-(count-1)/2)*2.16
        f.beam((xx,0,.060),(xx,0,.69),.047,p['rail'])
        for a in (0,pi*2/3,pi*4/3):
            metal_beam(f,(xx,0,.080),(xx+.31*cos(a),.31*sin(a),.026),.052,.047,p['rail'])
        ring=[(xx+.425*cos(2*pi*i/24),.425*sin(2*pi*i/24),.725) for i in range(24)]
        f.solid(ring+[(a,b,h-.043) for a,b,h in ring],
                [tuple(range(24)),tuple(range(47,23,-1))]+
                [(i,(i+1)%24,(i+1)%24+24,i+24) for i in range(24)],p['paler'])
        chair(f,xx+.16,-.71,0,.08+j*.11,p)
        chair(f,xx-.19,.66,0,pi+.14-j*.12,p)
        if j%2==0:
            f.beam((xx-.13,.08,.751),(xx-.13,.08,.841),.042,p['cream'],12)
            f.box((xx+.17,-.035,.760),(.18,.102,.018),p['green'])
    f.finish('tea terrace '+str(x))


def fixtures(p):
    # A consistent civic luminaire links the two halves of the frontage. Its
    # cast brackets, copper hood, frosted glass and downlight are separate.
    for j,x in enumerate((-299,-274,-243,-213,-183,-151,-119,-89,-52,-27,1,
                           60,79,112,137,159,181,211,238,263,287,316)):
        offset=14.06
        f=ShoreFrame(x,far(x)+offset,HIGH-.006,tangent(far,x))
        f.box((0,0,.050),(.36,.36,.10),p['basalt'])
        f.beam((0,0,.10),(0,0,.86),.109,p['rail'],12)
        f.beam((0,0,.80),(0,0,4.46),.071,p['rail'],12)
        for h,r in ((.84,.124),(3.53,.087),(4.46,.13)):
            f.beam((0,0,h),(0,0,h+.085),r,p['bronze'],12)
        for side in (-1,1):
            # The tubes bow up to the hoods; each fixture has a closed weather head.
            old=(0,0,3.81)
            for i in range(1,7):
                t=i/6
                here=(side*.79*t,0,3.81+.60*sin(t*pi*.73))
                f.beam(old,here,.035,p['rail'],8)
                old=here
            hx,_,hh=old
            f.beam((hx,0,hh),(hx,0,hh-.22),.025,p['steel'])
            for h,r in ((hh-.24,.15),(hh-.30,.20),(hh-.36,.19)):
                f.beam((hx,0,h-.028),(hx,0,h+.028),r,p['rail'],16)
            f.beam((hx,0,hh-.59),(hx,0,hh-.37),.129,p['lamp'],16)
            f.beam((hx,0,hh-.61),(hx,0,hh-.59),.134,p['bronze'],16)
        f.light('merchant street lantern',(0,0,3.60),.68,.28,.00020,(1,.74,.48))
        f.finish('merchant street paired lantern '+str(j+1))
    for x in (-278,-193,-135,-57,-16,74,153,207,239,314):
        y=far(x)+16.25
        f=ShoreFrame(x,y,HIGH-.006,tangent(far,x))
        bench(f,0,0,0,p,length=2.44,direction=-1)
        f.finish('street seat '+str(x))
    for x,n in ((-272,2),(-258,2),(-57,2),(178,2),(191,2),(321,2)):
        terrace(x,n,p)

    # The museum forecourt has an entry between staggered bronze bollards,
    # floor inlays indicating the old tidal datum and low seats to either side.
    for j,(x,dy) in enumerate(((88.50,22.3),(104.9,21.8),(89.4,38.4),(104.7,38.4))):
        y=far(x)+dy
        f=ShoreFrame(x,y,cross_level(x,y,True),tangent(far,x))
        for dx in (-.49,.49):
            f.beam((dx,0,-.015),(dx,0,.635),.061,p['rail'],12)
            f.beam((dx,0,.60),(dx,0,.65),.067,p['bronze'],12)
        f.finish('gallery approach bronze bollards '+str(j+1))
    # Draw the old gauge datum into a set of full-size survey marks on the
    # museum pavement; follow the slope so no panel or marker sits above it.
    inlay=Batch()
    for j in range(19):
        x0=90.62+j*.71
        length=.34 if j%6 else .81
        corners=[(x0,far(x0)+24),(x0+.037,far(x0+.037)+24),
                 (x0+.037,far(x0+.037)+24+length),(x0,far(x0)+24+length)]
        inlay.face([(x,y,cross_level(x,y,True)+.006) for x,y in corners],p['bronze'])
    inlay.finish('Merchant embankment / brass flood marks on the museum court')
    for j,x in enumerate((-232.,-69.5,98.,225.)):
        y=far(x)+15.45
        f=ShoreFrame(x-2.5,y,HIGH-.004,tangent(far,x))
        # Sloped bronze tablet on paired legs leaves the middle of the lane open.
        for u in (-.48,.48):
            metal_beam(f,(u,.055,0),(u,.055,.95),.047,.068,p['rail'])
        f.solid([(-.68,-.23,.89),(.68,-.23,.89),(.68,.25,1.06),(-.68,.25,1.06),
                 (-.68,-.23,.85),(.68,-.23,.85),(.68,.25,1.02),(-.68,.25,1.02)],
                [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],p['bronze'])
        for k in range(8):
            v=-.12+k*.039
            metal_beam(f,(-.49,v,.93+k*.0138),(.50-.051*(k%4),v,.93+k*.0138),.009,.009,p['cream'])
        f.finish('tide tables '+str(j+1))


def populate():
    # People use the facade-side walking line and the lower service street;
    # the original heads and silhouettes on the historic levee remain visible.
    for i,(x,dy,pose) in enumerate((
        (-291,19.5,'walk'),(-289,20.4,'talk'),(-223,18.5,'carry'),(-215,20.4,'walk'),
        (-191,15.3,'wait'),(-148,14.5,'walk'),(-136,15.0,'read'),(-94,19.8,'walk'),
        (-67,24.6,'carry'),(-54,22.2,'wait'),(-35,19.3,'walk'),(-32.7,19.75,'talk'),
        (-8,22.2,'read'),(10,17.4,'carry'),(66,20.2,'walk'),(68.3,20.9,'talk'),
        (87.9,31.2,'walk'),(95.5,41.1,'walk'),(97.1,41.8,'talk'),(104.8,31.4,'read'),
        (117.1,21.6,'walk'),(125,23.2,'wait'),(152.3,19,'walk'),
        (174,21.2,'carry'),(203,22.4,'read'),(205.3,22.7,'talk'),(233,19.6,'walk'),
        (261,20.0,'carry'),(293,21.5,'wait'),(310,19.5,'walk'))):
        y=far(x)+dy
        gap=next((g for g in GAPS if g[0]<x<g[1]),None)
        z=cross_level(x,y,gap[0]==86.,gap==west.PASSAGE) if gap else HIGH-.006
        f=ShoreFrame(x,y,z+.003,tangent(far,x))
        f.person('merchant quay pedestrian',pose,i%15,(0,0,0),
                 (11,154,177,-13,81,-82)[i%6],(1.0,.972,1.032)[i%3])
    for i,x in enumerate((-248,-196,-141,-82,-43,118,180,215,246,309)):
        y=back(x)+1.09
        f=ShoreFrame(x,y,rear_level(x,y)+.003,tangent(far,x))
        f.person('lower trading lane','carry' if i%3==0 else 'walk',i%9,(0,0,0),11 if i%2 else 176)


def build():
    coll=section('北岸商埠街与桥头广场 / North quay public ground')
    if len(coll.objects):
        raise ValueError('North quay public ground already exists')
    old=bpy.data.objects.get('北岸滨河里 / archive lane and shared entrance courts')
    if old is not None:
        bpy.data.objects.remove(old,do_unlink=True)
    p=finishes()
    p['flags']=fit_paver('grey warm granite',((.287,.277,.241),(.376,.364,.324),(.123,.130,.115)),1.21,.67,.008)
    p['paler']=fit_paver('pale flamed granite',((.354,.350,.314),(.438,.421,.372),(.17,.162,.14)),1.08,.53,.007)
    p['setts']=fit_paver('brick cartway',((.220,.157,.112),(.304,.215,.147),(.117,.100,.087)),.316,.155,.006)
    p['kerb']=mat('Merchant quay / basalt watercourse',(.163,.174,.164),.74,.04,grain=.043)
    p['soil']=mat('Merchant quay / fine tree bark mulch',(.092,.067,.039),.95,grain=.036)
    ground=Batch()
    forecourt(ground,p)
    cross_streets(ground,p)
    bridge_courts(ground,p)
    rear_street(ground,p)
    street_ends(ground,p)
    road=finish_ground(ground,'upper shopping street and lower service lanes')
    road['Tree pits']=len(PITS)
    road['Public cross streets and passages']=len(GAPS)
    fixtures(p)
    populate()
    print('NORTH QUAY PUBLIC GROUND',len(PITS),'tree pits,',len(GAPS),'cross streets,',len(coll.objects),'objects',flush=True)
