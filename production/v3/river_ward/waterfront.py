"""Luyin's South Bank. All coordinates are metres in the cylindrical survey.

The reservoir and its water material are the existing Luyin water mesh. The city
promenade, a second floodable walk, road bridge and planted service bank are
built around the surveyed high- and low-water lines. See the ward design notes.
"""
from math import ceil, cos, floor, pi, sin, tau
from random import Random

from mathutils import Vector

from river_ward.common import Batch, far, label, mat, near
from river_ward.planting import groundcover, grove, sedge, shrub

WEST,EAST=-158,153
BRIDGE=40
LOW=-1.87


def between(x,a,b): return max(0,min(1,(x-a)/(b-a)))


def palette():
    p={}
    def put(key,name,color,r=.6,m=0,g=0,e=0):
        p[key]=mat(name,color,r,m,grain=g,emission=e)
    put('limestone','pale cut granite',(.495,.470,.390),.73,g=.04)
    put('joint','recessed mineral joint',(.140,.148,.136),.84,g=.034)
    put('basalt','grit-blasted black basalt',(.128,.146,.143),.79,g=.06)
    put('pier','river concrete with dark aggregate',(.325,.345,.301),.81,g=.08)
    put('coping','worn limestone nosings',(.60,.559,.445),.65,g=.024)
    put('alkali','hydraulic concrete at flood line',(.166,.209,.181),.86,g=.08)
    put('steel','deep green enamel handrail',(.047,.098,.093),.39,.54,.045)
    put('rail','satin nickel handrail crown',(.434,.474,.452),.34,.71)
    put('ochre','oxide vermilion arch steel',(.452,.117,.065),.49,.46,.08)
    put('seam','arch stiffener in fresh oxide',(.575,.186,.094),.45,.40)
    put('tie','dull stainless spiral strand',(.36,.412,.415),.33,.74)
    put('road','bridge wearing course',(.088,.103,.106),.91,g=.027)
    put('line','road marking warm white',(.72,.706,.602),.81,g=.032)
    put('amber','bridge centreline buff',(.72,.493,.142),.74,g=.036)
    put('deck','acetylated larch deck',(.291,.192,.113),.74,g=.065)
    put('wood','seat slat honey larch',(.375,.247,.133),.65,g=.040)
    put('glow','civic opal lens',(.98,.792,.45),.36,.05,e=2.0)
    put('park','shaded river meadow',(.172,.239,.114),.93,g=.28)
    put('loam','park leaf mulch',(.099,.079,.050),.97,g=.09)
    put('copper','oxidised copper shade',(.110,.186,.157),.53,.58,g=.16)
    put('bronze','bronze dedication plates',(.398,.283,.138),.45,.67)
    put('glass','reservoir telemetry glass',(.090,.188,.180),.21,.68)
    put('cream','water rescue buoy',(.88,.804,.618),.61)
    put('safety','rescue enamel red',(.858,.223,.075),.59)
    p['stones']=[mat('historic quay block '+str(i),c,.79,grain=.06) for i,c in enumerate(
        ((.146,.157,.143),(.183,.187,.164),(.197,.202,.183),(.175,.181,.168),(.211,.206,.182)))]
    p['decks']=[mat('relaid riverside timber '+str(i),(.25*q,.165*q,.093*q),.70,grain=.036)
                for i,q in enumerate((.84,.90,.95,1,1.08,1.13,1.17))]
    p['underleaf']=[mat('park shrub foliage '+str(i),c,.76) for i,c in enumerate(
        ((.073,.135,.079),(.116,.192,.091),(.199,.285,.127),(.258,.294,.121)))]
    p['blossom']=[mat('small meadow petals '+str(i),c,.73) for i,c in enumerate(
        ((.762,.619,.403),(.804,.738,.568),(.638,.396,.249)))]
    p['pavers']=[mat('river granite sett '+str(i),(.364*q,.359*q,.311*q),.76,grain=.046)
                  for i,q in enumerate((.90,.94,.99,1.035,1.075))]
    p['grass']=[mat('tidal sedge '+str(i),c,.85) for i,c in enumerate(
        ((.105,.169,.077),(.160,.224,.093),(.226,.282,.117),(.278,.305,.135),(.114,.196,.109)))]
    p['seed']=[mat('sedge seedhead '+str(i),c,.76) for i,c in enumerate(((.382,.304,.149),(.541,.450,.234)))]
    return p


def prism(b, corners, depth, top, side=None):
    """Thin slab with a true fascia; corners go counterclockwise from above."""
    pts=list(corners); n=len(pts)
    b.face(pts,top)
    if not depth: return
    other=[(x,y,z-depth) for x,y,z in pts]
    b.face(list(reversed(other)),side or top)
    for i in range(n):
        j=(i+1)%n
        b.face((pts[j],pts[i],other[i],other[j]),side or top)


def rect(b,x1,y1,x2,y2,z,p):
    b.face(((x1,y1,z),(x2,y1,z),(x2,y2,z),(x1,y2,z)),p)


def shore_strip(b,a,c,left,right,z0,z1,m,depth=0,edge=None,shore=near):
    pts=((a,shore(a)+left,z0),(c,shore(c)+left,z1),
         (c,shore(c)+right,z1),(a,shore(a)+right,z0))
    prism(b,pts,depth,m,edge)


def metal_beam(b,start,end,width,height,m):
    a,d=Vector(start),Vector(end)
    axis=(d-a).normalized()
    ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))
    u=axis.cross(ref).normalized()*(width/2)
    v=axis.cross(u).normalized()*(height/2)
    ring=(-u-v,u-v,u+v,-u+v)
    b.solid([p+q for p in (a,d) for q in ring],
        [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)


def rail(b, path, p, pitch=1.53, infill=True, height=1.12):
    """Posts follow the actual grade. Closed perforated balustrades at drop-offs."""
    points=[Vector(v) for v in path]
    for i,(a,d) in enumerate(zip(points,points[1:])):
        length=(d-a).length; n=max(1,round(length/pitch))
        for j in range(n+(i==len(points)-2)):
            q=a.lerp(d,j/n)
            b.box(q+Vector((0,0,.035)),(.151,.151,.07),p['steel'])
            b.beam(q,q+Vector((0,0,height-.017)),.039,p['steel'],8)
        for h,r,material in ((height,.043,p['rail']),(.18,.023,p['steel']),(.88,.020,p['steel'])):
            off=Vector((0,0,h)); b.beam(a+off,d+off,r,material,8)
        if infill:
            for j in range(n*9):
                q=a.lerp(d,(j+.50)/(n*9))
                b.beam(q+Vector((0,0,.17)),q+Vector((0,0,.89)),.010,p['steel'],4)


def bench(b,x,y,z,p,length=2.5,direction=1):
    for end in (-1,1):
        xx=x+end*length*.32
        b.box((xx,y,z+.242),(.105,.57,.474),p['steel'])
        b.box((xx,y,z+.438),(.17,.67,.073),p['steel'])
        metal_beam(b,(xx,y-.19*direction,z+.42),(xx,y-.39*direction,z+.88),.066,.065,p['steel'])
    for i in range(6):
        b.box((x,y+(i-2.5)*.093,z+.491),(length,.082,.059),p['wood'])
    for j in range(3):
        b.box((x,y-(.29+.039*j)*direction,z+.64+.098*j),(length,.073,.083),p['wood'])
    for dx in (-.65,.65):
        b.beam((x+dx,y-.19*direction,z+.51),(x+dx,y-.19*direction,z+.69),.019,p['rail'])
        b.beam((x+dx,y-.19*direction,z+.69),(x+dx,y+.20*direction,z+.68),.023,p['rail'])


def lamp(b,x,y,z,p,height=4.6):
    b.box((x,y,z+.052),(.31,.31,.104),p['basalt'])
    b.beam((x,y,z+.06),(x,y,z+.91),.105,p['steel'],12)
    b.beam((x,y,z+.9),(x,y,z+height),.069,p['steel'],12)
    metal_beam(b,(x,y,z+height-.11),(x,y+.68,z+height+.03),.087,.075,p['steel'])
    b.box((x,y+.68,z+height),(.32,.69,.079),p['steel'])
    b.box((x,y+.68,z+height-.046),(.239,.52,.026),p['glow'])


def lower_z(x):
    if x< -71: return .32+(LOW-.32)*between(x,-119,-71)
    if x>89: return LOW+(.32-LOW)*between(x,89,137)
    return LOW


def bridge_z(y):
    """Road surface; path tie-in at the far bank is a raised table, with flush kerbs."""
    n,f=near(BRIDGE),far(BRIDGE)
    knots=((12,-.14),(n-18,.84),(n+2,1.80),(n+50,3.17),
           (f-104,3.17),(f-69,1.62),(f-35,.084),(f-4,-1.34),(f+20,-1.34))
    for (a,h),(b,k) in zip(knots,knots[1:]):
        if y<=b: return h+(k-h)*between(y,a,b)
    return -1.34


def bridge(p):
    b,ribs,rails=Batch(),Batch(),Batch()
    n,f=near(BRIDGE),far(BRIDGE)
    end=f+38
    # Two bus / service lanes, two cycle strips and two walking decks.
    stations=sorted(set([12+i*3 for i in range(ceil((end-12)/3))]+
        [12,n-18,n+2,n+50,f-104,f-69,f-35,f-4,f+20,end]))
    for a,d in zip(stations,stations[1:]):
        z1,z2=bridge_z(a),bridge_z(d)
        for l,r,offset,m,depth in ((34,46,0,'road',.43),(30,34,.14,'pavers',.57),(46,50,.14,'pavers',.57)):
            o1,o2=offset,offset
            def curb(y):
                if f-4<=y<=f+20: return .008
                return .008+.132*min(1,abs(y-(f-4))/4,abs(y-(f+20))/4)
            if offset: o1,o2=curb(a),curb(d)
            pts=((l,a,z1+o1),(r,a,z1+o1),(r,d,z2+o2),(l,d,z2+o2))
            prism(b,pts,depth,p['pavers'][2] if m=='pavers' else p[m],p['pier'])
        if a< f-5:
            for xx in (35.72,44.28):
                b.face(((xx-.05,a,z1+.012),(xx+.05,a,z1+.012),
                        (xx+.05,d,z2+.012),(xx-.05,d,z2+.012)),p['line'])
            for xx in (39.88,40.12):
                b.face(((xx-.047,a,z1+.014),(xx+.047,a,z1+.014),
                        (xx+.047,d,z2+.014),(xx-.047,d,z2+.014)),p['amber'])
        for x in (31.45,48.55):
            if a<n-8 or a>f-8:continue
            metal_beam(ribs,(x,a,z1-.8),(x,d,z2-.8),.49,.83,p['steel'])
        if d>n-8 and a<f-8:
            for xx in (34.1,45.9):
                metal_beam(ribs,(xx,a,z1-.62),(xx,d,z2-.62),.72,.61,p['ochre'])
        # Splitting retaining walls around the low pedestrian underpass is deliberate.
        if a<n-3 or a>f+3:
            for xx in (30.1,49.9):
                lowest=-3.36 if a>f else -.32
                pts=((xx,a,z1-.37),(xx,d,z2-.37),(xx,d,lowest),(xx,a,lowest))
                b.face(pts,p['pier'])
    # Far-side table crosses the actual old shore path obliquely.
    for i in range(12):
        x=34.19+i*.98
        a=far(x)+8
        b.face(((x,a-1.9,bridge_z(a-1.9)+.018),(x+.47,far(x+.47)+8-1.9,bridge_z(far(x+.47)+8-1.9)+.018),
                (x+.47,far(x+.47)+8+1.9,bridge_z(far(x+.47)+8+1.9)+.018),(x,a+1.9,bridge_z(a+1.9)+.018)),p['line'])
    # Steel tub girders bear on concrete hammerheads. Rounded cutwaters point upstream.
    p1,p2=n+40,f-39
    for yy in (n-3,p1,p2,f+3):
        z=bridge_z(yy)
        for xx in (33.8,46.2):
            corners=[(xx+2.0*cos(tau*i/12),yy+3.15*sin(tau*i/12),z-1.35) for i in range(12)]
            prism(ribs,corners,z+4.18,p['pier'],p['alkali'])
            b.box((xx,yy,z-1.05),(3.95,5.12,.65),p['pier'])
            b.box((xx,yy,z-.663),(1.5,2.1,.21),p['steel'])
        b.box((40,yy,z-1.13),(15.9,2.42,.58),p['pier'])
    for j in range(1,ceil((f-n)/6)):
        yy=n+j*6; z=bridge_z(yy)
        b.box((40,yy,z-.67),(19.6,.26,.49),p['steel'])
    # Twin box-section bowstrings with tessellated curved flanges, transverse ties,
    # steel hangers and inspection covers. The road has no piers in its navigation span.
    rise=(p2-p1)*.148
    def bow(t, side):
        yy=p1+(p2-p1)*t
        # A slight inward lean stabilises the pair and keeps the walking deck outside it.
        xx=BRIDGE+side*(6.65-.80*(4*t*(1-t)))
        return Vector((xx,yy,bridge_z(yy)+.57+rise*4*t*(1-t)))
    for side in (-1,1):
        for i in range(44):
            a,d=bow(i/44,side),bow((i+1)/44,side)
            metal_beam(ribs,a,d,.62,.93,p['ochre'])
            for lateral in (-.31,.31):
                off=Vector((lateral,0,.29))
                metal_beam(ribs,a+off,d+off,.075,.10,p['seam'])
        for j in range(1,17):
            t=j/17; q=bow(t,side)
            anchor_y=q.y+(1 if j%2 else -1)*1.10
            foot=(BRIDGE+side*6.65,anchor_y,bridge_z(anchor_y)+.35)
            ribs.beam(foot,q,.065,p['tie'],9)
            ribs.box(foot,(.33,.43,.34),p['steel'])
            ribs.box(q,(.73,.19,1.05),p['seam'])
        for xx in (BRIDGE+side*6.65,):
            for yy in (p1,p2):
                ribs.box((xx,yy,bridge_z(yy)+.42),(.95,2.05,.91),p['ochre'])
        for a,d in ((12,f-4),(f+20,end-.5)):
            pts=[(BRIDGE+side*9.82,a+(d-a)*j/24,bridge_z(a+(d-a)*j/24)+.14) for j in range(25)]
            rail(rails,pts,p,pitch=1.7)
    for j in (3,6,9,12,15):
        t=j/18
        metal_beam(ribs,bow(t,-1),bow(t,1),.29,.31,p['ochre'])
    for i in range(0,ceil((f-n+38)/23)):
        yy=n-12+i*23
        for xx in (30.42,49.58):
            lamp(rails,xx,yy,bridge_z(yy)+.14,p,4.85)
    for yy in (p1,p2):
        for j in range(8):
            xx=36.0+j*1.14
            b.box((xx,yy,bridge_z(yy)+.011),(1.08,.082,.021),p['steel'])
    b.finish('鹭汀桥 / roadway, edge beams and abutments')
    ribs.finish('鹭汀桥 / twin oxide arches, hanger anchors and cutwaters')
    rails.finish('鹭汀桥 / pedestrian parapets and lanterns')
    # A narrow keeper's lane ends at the water laboratory, where service vehicles
    # can reverse inside the court. Residents continue along the established path.
    yard=Batch()
    for i in range(9):
        a=19+4.8*i; d=a+4.8
        shore_strip(yard,a,d,23,47,-1.32,-1.32,p['pavers'][1],1.99,p['pier'],far)
    xx=18; yy=far(xx)+32
    # Cistern control kiosk: raised sill at the far end, roof hood over loading doors.
    for a,d in ((3,19),(19,25)):
        for left,right in ((26,39),):
            shore_strip(yard,a,d,left,right,-1.26,-1.26,p['pier'],2.12,p['alkali'],far)
    # This bank cuts diagonally across the rectangular service court, so all four
    # walls are aligned to the door apron, including the underside of the roof.
    y0=far(18)+34
    yard.box((15,y0,-.02),(13.4,6.4,2.57),p['pier'])
    yard.box((15,y0-3.25,.02),(11.7,.17,1.96),p['steel'])
    for i in range(8):
        yard.box((10.0+1.4*i,y0-3.36,.09),(1.30,.047,1.82),p['glass'])
    yard.box((15,y0,1.38),(14.6,7.8,.29),p['copper'])
    for i in range(28):
        yard.box((8.63+i*.468,y0-3.55,.04),(.089,.29,2.53),p['wood'])
    yard.finish('North shore / monitoring station and service court')


def low_walk(p):
    b,guard=Batch(),Batch()
    stairs=((-36.5,-31.1),(14.5,21.6),(59.3,66.4))
    # Deck ledger and edge stringer. Elevated beside the old bank, the lower path
    # passes under the bridge on columns without interrupting shore circulation.
    for i in range(166):
        a=-122+i*1.58; d=min(140,a+1.58)
        if a>=140: break
        h,k=lower_z(a),lower_z(d)
        shore_strip(b,a,d,.30,7.36,h-.085,k-.085,p['joint'],.38,p['steel'])
        if i%3==0:
            for dy in (1.22,6.59):
                yy=near(a)+dy
                b.beam((a,yy,-4.98),(a,yy,h-.31),.218,p['alkali'],10)
                b.box((a,yy,h-.445),(.68,.64,.33),p['pier'])
        # Coat of algae at the waterline and dressed granite upper facing.
        for lo,hi,material in ((-5.03,-3.78,'alkali'),(-3.78,.28,'basalt')):
            b.face(((a,near(a)+.27,lo),(d,near(d)+.27,lo),
                    (d,near(d)+.27,hi),(a,near(a)+.27,hi)),p[material])
    # Variable length courses of the salvaged lake wall, a high water mark and
    # projecting bronze scuppers. The lower walk lets visitors read this face.
    rng=Random(366)
    for j in range(7):
        x=-121-.52*(j%2)
        while x<140:
            a=max(-122,x);d=min(140,x+rng.uniform(.85,1.56))
            if d-a>.03:
                z=.29-j*.36
                b.face(((a,near(a)+.311,z-.345),(d,near(d)+.311,z-.345),
                        (d,near(d)+.311,z),(a,near(a)+.311,z)),rng.choice(p['stones']))
            x=d+.013
    for x in (-101,-88,-61,-26,2,78,109,124):
        yy=near(x)+.34;h=lower_z(x)
        b.box((x,yy+.04,h+.21),(.52,.13,.31),p['pier'])
        b.box((x,yy+.112,h+.21),(.385,.048,.193),p['steel'])
        for j in range(4):
            b.box((x-.13+j*.087,yy+.142,h+.21),(.023,.027,.174),p['bronze'])
    for i in range(1266):
        a=-122+i*.207; d=min(140,a+.201)
        if a>=140: break
        middle=(a+d)*.5
        # Passage remains at least 2.74m wide seaward of the foot of each stair.
        for left,right in ((.30,3.54),(3.55,7.36)):
            shore_strip(b,a,d,left,right,lower_z(a),lower_z(d),p['decks'][(i*17+round(left*3)+i//7)%7])
        if i%9==0 and (middle<14 or middle>69):
            for dy in (.63,7.03):
                b.box((middle,near(middle)+dy,lower_z(middle)+.005),(.036,.036,.01),p['steel'])
    for a,d in stairs:
        # Thirteen equal risers place each landing at the actual lower deck grade.
        run=4.37; num=13; lower=lower_z((a+d)/2)
        # For the eastern stair keep level treads across the longitudinal ramp.
        # A local stone double-landing blends down at either end onto the sloped walk.
        for j in range(num):
            off=.27+j*run/num; dz=(.32-lower)/num
            z=.32-j*dz
            shore_strip(b,a,d,off,off+run/num,z,z,p['limestone'],dz+.05,p['basalt'])
            shore_strip(b,a,d,off+run/num-.055,off+run/num-.010,z+.006,z+.006,p['coping'])
        for xx in (a+.06,d-.06):
            # Cast stair cheeks and a continuous landing slab carry the treads.
            base=lower-.22
            profile=((xx-.065,near(xx)+.27,base),(xx-.065,near(xx)+run+.27,base),
                     (xx-.065,near(xx)+run+.27,lower-.02),(xx-.065,near(xx)+.27,.25))
            b.solid(list(profile)+[(u+.13,v,w) for u,v,w in profile],
                    ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),p['basalt'])
        for xx in (a+.16,d-.16):
            for j in (0,4,8,12):
                off=.26+(j+.3)*run/num
                base=.32-j*(.32-lower)/num
                b.beam((xx,near(xx)+off,base),(xx,near(xx)+off,base+.89),.028,p['steel'])
            b.beam((xx,near(xx)+.30,.32+.92),(xx,near(xx)+run+.27,lower+.92),.039,p['rail'])
    keep=[(-158,-129.3),(-118,stairs[0][0]),(stairs[0][1],stairs[1][0]),
          (stairs[1][1],29.7),(50.3,stairs[2][0]),(stairs[2][1],136),(147.3,153)]
    for a,d in keep:
        if d-a<1:continue
        n=max(1,ceil((d-a)/4))
        path=[(a+(d-a)*i/n,near(a+(d-a)*i/n)+.08,.32) for i in range(n+1)]
        rail(guard,path,p,pitch=1.8)
    for a,d in ((-122,140),):
        points=[-122,-119,-71,89,137,140]
        pts=[]
        for aa,dd in zip(points,points[1:]):
            nn=max(1,ceil((dd-aa)/3))
            pts.extend(aa+(dd-aa)*j/nn for j in range(nn))
        pts.append(d)
        rail(guard,[(xx,near(xx)+7.21,lower_z(xx)) for xx in pts],p,pitch=1.75)
    # The end bays curve back to the upper walk with level, wide entrances.
    # Their continuous outside rails run from the timber parapet back to the
    # stone parapet. End-grain nosings cover the landings' exposed sides.
    for edge,sign in ((-122,-1),(140,1)):
        def depth(t):return .31+7.05*max(0,1-t*t)**.5
        path=[]
        for j in range(38):
            t=j/38;u=(j+1)/38
            a=edge+sign*t*7.36;d=edge+sign*u*7.36
            left=a+sign*.002;right=d-sign*.002
            inside=.30
            qa=(left,near(left)+inside,.32);qb=(right,near(right)+inside,.32)
            qc=(right,near(right)+depth(u),.32);qd=(left,near(left)+depth(t),.32)
            pts=(qa,qb,qc,qd) if sign>0 else (qd,qc,qb,qa)
            prism(b,pts,.34,p['decks'][(j*23+3)%7],p['wood'])
            path.append((a,near(a)+max(.13,depth(t)-.15),.32))
        x=edge+sign*7.36
        path.append((x,near(x)+.09,.32))
        # Parameterise the balustrade by arc length so curved tips keep the
        # same picket spacing as the straight section.
        it=[Vector(q) for q in path]
        dst=[0.]
        for a,d in zip(it,it[1:]):dst.append(dst[-1]+(d-a).length)
        smooth=[]
        for j in range(8):
            v=dst[-1]*j/7
            k=next((ii for ii in range(len(dst)-1) if dst[ii+1]>=v),len(dst)-2)
            smooth.append(it[k].lerp(it[k+1],(v-dst[k])/(dst[k+1]-dst[k])))
        rail(guard,smooth,p,pitch=1.48)
        for offset in (1.4,4.3):
            xx=edge+sign*offset; yy=near(xx)+depth(offset/7.36)*.64
            b.beam((xx,yy,-4.91),(xx,yy,.04),.25,p['alkali'],10)
        xx=edge-sign*.7
        for dy in (.8,2.4):
            b.box((xx,near(xx)+dy,.367),(.38,.38,.075),p['bronze'])
    for x in (-77,-43,2,76):
        bench(b,x,near(x)+1.08,lower_z(x),p,2.54)
    # Rescue equipment on the outer parapet; contrasting rope bands follow the torus.
    for x in (-91,-17,74,127):
        y,z=near(x)+6.94,lower_z(x)
        b.box((x,y+.10,z+.71),(.60,.13,.77),p['steel'])
        for i in range(32):
            a,d=tau*i/32,tau*(i+1)/32
            st=(x+.279*cos(a),y,z+.77+.279*sin(a)); en=(x+.279*cos(d),y,z+.77+.279*sin(d))
            b.beam(st,en,.066,p['cream'] if i//3%3==0 else p['safety'],8)
        for j in range(3):
            b.beam((x-.19,y-.05-j*.026,z+.50),(x+.17,y-.05-j*.026,z+.50),.015,p['cream'])
    b.finish('河阶 / accessible flood walk, stone landings and timber berth')
    guard.finish('河阶 / guardrail, flush posts and safety stations')


def gazebo(p,x,y):
    b=Batch()
    # The reading and water-observation pavilion opens to the lake. A kinked
    # copper flying roof drains inward to the two heavy rear downpipe columns.
    b.box((x,y,.275),(16.5,8.3,.34),p['basalt'])
    b.box((x,y,.474),(16.5,8.3,.064),p['limestone'])
    for xx in (x-6.5,x,x+6.5):
        for yy in (y-2.6,y+2.6):
            b.box((xx,yy,.61),(.52,.48,.31),p['basalt'])
            b.box((xx,yy,2.25),(.169,.169,3.24),p['steel'])
        metal_beam(b,(xx,y-4.5,4.32),(xx,y+.7,3.79),.136,.26,p['steel'])
        metal_beam(b,(xx,y+.7,3.79),(xx,y+4.3,4.28),.136,.26,p['steel'])
    for yy in (-2.55,2.55):
        b.box((x,y+yy,3.68),(15.43,.16,.23),p['steel'])
    def ceiling(d): return 3.91 + (.7-d)*.101 if d<.7 else 3.91+(d-.7)*.135
    for yy,dd in ((-4.5,.70),(.70,4.35)):
        pts=((x-7.96,y+yy,ceiling(yy)),(x+7.96,y+yy,ceiling(yy)),
             (x+7.96,y+dd,ceiling(dd)),(x-7.96,y+dd,ceiling(dd)))
        prism(b,pts,.137,p['copper'],p['steel'])
    for j in range(63):
        xx=x-7.85+j*.253
        for a,d in ((-4.48,.69),(.72,4.32)):
            metal_beam(b,(xx,y+a,ceiling(a)-.147),(xx,y+d,ceiling(d)-.147),.083,.075,p['wood'])
            if j%3==0:metal_beam(b,(xx,y+a,ceiling(a)+.011),(xx,y+d,ceiling(d)+.011),.038,.035,p['copper'])
    for xx in (x-6.5,x+6.5):
        b.beam((xx,y+.71,.49),(xx,y+.71,3.84),.053,p['copper'],10)
    for xx in (x-4.7,x+1.9):
        bench(b,xx,y-1.94,.507,p,3.0)
    # Reading panel and shelving recessed in the slim rear screen.
    b.box((x+4.9,y-2.67,1.66),(3.18,.19,2.28),p['basalt'])
    b.box((x+4.9,y-2.558,1.79),(2.79,.035,1.01),p['bronze'])
    label('观测亭 / title','水 情 观 测',(x+4.9,y-2.53,1.99),.31,(0,1,0),p['cream'])
    label('观测亭 / lower plate','RESERVOIR FIELD STATION',(x+4.9,y-2.53,1.57),.117,(0,1,0),p['cream'])
    b.finish('观测亭 / folded copper roof, reading benches and water station')


def promenade(p):
    b,plant=Batch(),Batch()
    r=Random(9411)
    entry=(-146,-112,-72,-22,17,72,107,141)
    positions=[]
    for l,rgt in ((WEST,30),(50,EAST)):
        # Grade and drainage fall from a flush civic edge into the park. The
        # waterside promenade is level across its width and continuously served.
        n=max(1,ceil((rgt-l)/3))
        def threshold(x):
            ramps=[max(0,min(1,(width+.30-abs(x-centre))/.48))
                   for centre,width in ((-158,3.2),(-72,3.5),(152,3.6))]
            return -.14*max(ramps)
        axis=sorted({l+(rgt-l)*i/n for i in range(n+1)} |
                    {x+w*s for x,w0 in ((-158,3.2),(-72,3.5),(152,3.6))
                     for w in (w0-.18,w0+.30) for s in (-1,1) if l<x+w*s<rgt})
        for a,d in zip(axis,axis[1:]):
            for ay,dy,az,dz,by,ey,bz,ez,m in (
                    (12,12,threshold(a),threshold(d),16.8,16.8,.16,.16,'pavers'),
                    (16.8,16.8,.16,.16,near(a)-16,near(d)-16,.303,.303,'park'),
                    (near(a)-16,near(d)-16,.314,.314,near(a)+.32,near(d)+.32,.314,.314,'joint')):
                # Conform long cross sections to drum curvature. On a sixteen-
                # metre span a flat chord rises eight millimetres above grade,
                # which would hide the grit joints or break a flush park path.
                bands=max(1,ceil(max(by-ay,ey-dy)/3.0))
                for band in range(bands):
                    t,u=band/bands,(band+1)/bands
                    b.face(((a,ay+t*(by-ay),az+t*(bz-az)),(d,dy+t*(ey-dy),dz+t*(ez-dz)),
                            (d,dy+u*(ey-dy),dz+u*(ez-dz)),(a,ay+u*(by-ay),az+u*(bz-az))),
                           p[m][2] if m=='pavers' else p[m])
            for edge,z in ((near,.314),):
                yy,yd=edge(a),edge(d)
                b.face(((a,yy+.31,-4.8),(d,yd+.31,-4.8),(d,yd+.31,z),(a,yy+.31,z)),p['basalt'])
        # Long, offset granite flags with a darker waterside string course.
        for row in range(18):
            yy=-15.94+row*.90; width=.894
            x=l-(row%2)*.787
            while x<rgt:
                a=max(l,x+.007); d=min(rgt,x+1.56)
                if d>a:
                    m=p['coping'] if row in (0,16) else r.choice(p['pavers'])
                    shore_strip(b,a,d,yy,yy+width,.32,.32,m)
                x+=1.574
        for xx in entry:
            if xx<l or xx>rgt:continue
            # These cuts cross each lawn; the public street enters directly at -72.
            for i in range(8):
                a=16.75+(near(xx)-16-16.75)*i/8
                d=16.75+(near(xx)-16-16.75)*(i+1)/8
                za=.171+.151*i/8;zd=.171+.151*(i+1)/8
                pts=((xx-2.37,a,za),(xx+2.37,a,za),(xx+2.37,d,zd),(xx-2.37,d,zd))
                prism(b,pts,.10,p['pavers'][i%5],p['joint'])
        if l==WEST:
            # Former pump house observation pavilion is reached by a flush ramp
            # from the main paving; a broad terrace receives the steps in front.
            xx=-53
            yy=near(xx)-18.7
            for a,d,h,k in ((yy-5,yy-3,.18,.505),(yy-3,yy+4.3,.505,.505),
                             (yy+4.3,yy+8.5,.505,.322)):
                prism(b,((xx-8.6,a,h),(xx+8.6,a,h),(xx+8.6,d,k),(xx-8.6,d,k)),.125,p['pavers'][3],p['basalt'])
            gazebo(p,xx,yy)
        # Broad planted drifts and a wandering grit walk link entries across the
        # park. The terraces are interrupted only where people need to pass.
        gardens(b,plant,p,l,rgt,entry,positions)
        # Grouped waterside seats face the lake; lamps are set behind the clear walk.
        for i in range(ceil((rgt-l)/19)):
            x=l+8+i*19
            if x>rgt-2.5 or abs(x+53)<9 or abs(x+84)<23:continue
            if min(abs(x-v) for v in entry)>3.2:
                bench(b,x,near(x)-13.51,.32,p,2.64)
            lamp(b,x+.83,near(x)-14.94,.32,p)
        for xx in range(ceil(l/5)*5,floor(rgt/5)*5+1,5):
            # Recessed storm slots and cast inspection covers beside the park edge.
            yy=near(xx)-15.74
            if xx-1.03<l or xx+1.03>rgt:continue
            b.box((xx,yy,.325),(2.06,.132,.014),p['steel'])
            for j in range(11):
                b.box((xx-.98+j*.19,yy,.338),(.030,.135,.011),p['rail'])
    transitions(b,plant,p)
    river_room(b,plant,p,positions)
    low_walk(p)
    b.finish('南埠滨水大街 / flagstone quay, park paths and complete street furniture')
    plant.finish('滨水花境 / mixed sedges and flower spikes')
    return positions


def far_landscape(p):
    b,plants=Batch(),Batch();rng=Random(2918);positions=[]
    # Re-grading only the waterward edge of the original far shore path retains
    # its link to the rest of Luyin. A low, irregular sill supports emergent reeds.
    def profile(x):
        reach=2.6+2.4*(1+sin(.065*x+1.4))+.9*sin(.128*x)
        return [(-reach-1.3,-4.70),(-reach,-4.32),(-reach*.36,-3.93),
                (.25,-3.17),(2.20,-2.2),(3.9,-1.52),(5.8,-1.34)]
    for l,r in ((WEST,28),(52,EAST)):
        for a in range(l,r,2):
            d=min(a+2,r);pa,pd=profile(a),profile(d)
            for j in range(len(pa)-1):
                pts=((a,far(a)+pa[j][0],pa[j][1]),(d,far(d)+pd[j][0],pd[j][1]),
                     (d,far(d)+pd[j+1][0],pd[j+1][1]),(a,far(a)+pa[j+1][0],pa[j+1][1]))
                b.face(pts,p['alkali' if j==0 else 'park'])
        # Reverse slope backs the old raised path. At this end of the reservoir its
        # projected edge is oblique, so the buried shoulder extends beneath it.
        for a in range(l,r,3):
            d=min(a+3,r)
            shore_strip(b,a,d,12.6,14.6,-1.39,-1.39,p['park'],shore=far)
            b.face(((a,far(a)+14.6,-1.39),(d,far(d)+14.6,-1.39),
                    (d,far(d)+23.2,-3.285),(a,far(a)+23.2,-3.285)),p['park'])
        for j in range(int((r-l)*8.4)):
            xx=rng.uniform(l,r)
            if sin(xx*.081)+sin(xx*.29)*.42<-.65:continue
            row=rng.choice((1,1,2,2,2,3,4))
            row1,row2=profile(xx)[row:row+2];t=rng.random()
            yy=far(xx)+row1[0]*(1-t)+row2[0]*t; z=row1[1]*(1-t)+row2[1]*t
            sedge(plants,rng,xx,yy,z-.016,rng.uniform(.42,1.05),p['grass'],p['seed'],j%5==0)
    for j,(xx,dy) in enumerate(((-145,21),(-135,25),(-118,17),(-104,23),(-88,28),(-79,20),(-52,23),(-31,17),(-22,21),(72,22),(87,20),(115,23),(129,22),(142,18))):
        positions.append((xx,far(xx)+dy,-1.39-1.895*between(dy,14.6,23.2),'willow' if j%3 else 'hackberry',rng.uniform(.94,1.38)))
    # Silt accumulated along the shallow shelf forms interrupted planted bars.
    # Each island has a wet margin visible between the water and the grassy top.
    for idx,(xx,dx,dy) in enumerate(((-133,7.2,3.2),(-118,5.2,2.5),(-57,9.4,3.8),(-41,5.5,2.1),(90,8.6,3.3),(104,3.8,1.7))):
        yy=far(xx)-11-rng.uniform(1.2,4.5)
        n=22
        outline=[]
        for i in range(n):
            a=tau*i/n
            k=.89+.12*sin(3*a+.37*idx)+.055*sin(5*a)
            outline.append((dx*k*cos(a),dy*k*sin(a)))
        rings=[]
        for scale,z in ((1.08,-4.69),(1,-4.43),(.88,-4.25),(.55,-4.10)):
            rings.append([(xx+scale*u,yy+scale*v-.37*scale*u,z+.055*sin(i%17*.72)) for i,(u,v) in enumerate(outline)])
        for j,(base,top) in enumerate(zip(rings,rings[1:])):
            for i in range(n):
                k=(i+1)%n
                b.face((base[i],base[k],top[k],top[i]),p['alkali' if j==0 else 'park'])
        b.face(rings[-1],p['park'])
        for j in range(44):
            a=rng.random()*tau;rr=rng.random()**.5*.50
            u,v=dx*rr*cos(a),dy*rr*sin(a)
            sedge(plants,rng,xx+u,yy+v-.37*u,-4.12,rng.uniform(.33,.72),p['grass'],p['seed'],j%7==0)
    b.finish('North shore / planted shelves at reservoir waterline')
    plants.finish('North shore / emergent reeds and flowering sedges')
    return positions


def build():
    p=palette()
    bridge(p)
    positions=promenade(p)+far_landscape(p)
    grove(positions)

def gardens(b,plants,p,lo,hi,entries,positions):
    rng=Random(6241+lo)
    def alley(x): return 21.0+2.16*sin(.043*x)+1.52*sin(.091*x+.6)
    def base(x,y): return .16+.143*between(y,16.8,near(x)-16)
    alley_axis=sorted({lo,hi,*(lo+j*1.45 for j in range(ceil((hi-lo)/1.45)))} |
                     {xx+offset for xx in entries for offset in (-2.37,2.37) if lo<xx+offset<hi})
    for a,d in zip(alley_axis,alley_axis[1:]):
        if any(abs(.5*(a+d)-xx)<2.37 for xx in entries):continue
        for left,right,m in ((-1.36,-1.24,'limestone'),(-1.24,1.24,'basalt'),(1.24,1.36,'limestone')):
            pts=[(x,alley(x)+dy,base(x,alley(x)+dy)+.034)
                 for x,dy in ((a,left),(d,left),(d,right),(a,right))]
            b.face(pts,p[m])
    cuts=[lo+1.5]+[x for x in entries if lo+3<x<hi-3]+[hi-1.5]
    tree_count=0
    for block,(l,r) in enumerate(zip(cuts,cuts[1:])):
        l+=3.0;r-=3.0
        if r-l<5:continue
        def bed(x):
            t=between(x,l,r)
            curve=max(0,sin(pi*t))**.63
            left=alley(x)+1.89
            right=near(x)-16.92
            if -106<x<-63: right=min(right,near(x)-24.65)
            if -63<x<-43: right=min(right,near(x)-24)
            w=max(1.30,(right-left)*(.42+.075*sin(.075*x)))*curve
            cy=(left+right)*.5+.48*sin(t*pi*2)
            return cy,w
        for j in range(max(7,ceil((r-l)/1.16))):
            n=max(7,ceil((r-l)/1.16))
            a=l+(r-l)*j/n;d=l+(r-l)*(j+1)/n
            ca,wa=bed(a);cd,wd=bed(d)
            for t,u in ((-1,-.62),(-.62,0),(0,.62),(.62,1)):
                pts=[]
                for x,c,w,k in ((a,ca,wa,t),(d,cd,wd,t),(d,cd,wd,u),(a,ca,wa,u)):
                    yy=c+w*k; height=.02+.18*(1-k*k)*min(1,w)
                    pts.append((x,yy,base(x,yy)+height))
                matl=p['loam'] if abs(t)>.68 or (.5+.5*sin(a*.13+u*9))>.78 else p['grass'][0 if j%8 else 1]
                b.face(pts,matl)
            # Occasional flush stone seats double as bed wall along the widest drifts.
            if 2<j<n-3 and block%2==0:
                za=base(a,ca+wa);zd=base(d,cd+wd)
                pts=((a,ca+wa-.06,za+.26),(d,cd+wd-.06,zd+.26),
                     (d,cd+wd+.28,zd+.26),(a,ca+wa+.28,za+.26))
                prism(b,pts,.28,p['coping'],p['basalt'])
        for j in range(int((r-l)*14)):
            x=rng.uniform(l+.16,r-.16);yc,w=bed(x)
            k=rng.uniform(-.91,.91); y=yc+k*w
            z=base(x,y)+.02+.18*(1-k*k)*min(1,w)
            groundcover(plants,rng,x,y,z,rng.uniform(.28,.65),rng.uniform(.14,.34),p['underleaf'])
        for j in range(int((r-l)*8.2)):
            x=rng.uniform(l+.1,r-.1);cy,w=bed(x)
            k=rng.uniform(-.94,.94); y=cy+k*w
            z=base(x,y)+.02+.18*(1-k*k)*min(1,w)
            if sin(x*.18+3*k)+cos(7.2*k-.23*x)>.73:
                shrub(plants,rng,x,y,z,.64+rng.random()*.45,.48+rng.random()*.43,p['underleaf'],p['blossom'] if j%3 else [])
            else:
                sedge(plants,rng,x,y,z,rng.uniform(.3,.82),p['grass'],p['seed'],j%11==0)
        count=max(1,round((r-l)/12.7))
        for j in range(count):
            x=l+(j+.5)*(r-l)/count+rng.uniform(-1.15,1.15)
            y,w=bed(x);y+=rng.uniform(-.28,.28)*w
            species=('hackberry','tallow','hackberry','willow')[(tree_count+block)%4]
            positions.append((x,y,base(x,y)+.17,species,rng.uniform(1.05,1.48)))
            tree_count+=1


def river_room(b,plants,p,positions):
    """A tree-backed half-oval lake overlook. Two openings cross the stepped tiers."""
    x0=-85; y0=near(x0)-12.0
    rng=Random(77585)
    def xy(a,r,z):
        return x0+r*20.5*cos(a), y0-r*11.8*sin(a),z
    # Preserve the full width of the straight public-street entrance at x=-72.
    # The route intersects the semicircle obliquely; using an angular gap alone
    # lets the broader outside planting lip cut back across the walking line.
    def outside_entrance(points):
        for edge,sign in ((-74.43,-1),(-69.57,1)):
            clipped=[]
            for previous,current in zip(points[-1:]+points[:-1],points):
                p_in=(previous[0]-edge)*sign>=0
                q_in=(current[0]-edge)*sign>=0
                if p_in!=q_in:
                    t=(edge-previous[0])/(current[0]-previous[0])
                    clipped.append(tuple(p+t*(q-p) for p,q in zip(previous,current)))
                if q_in:clipped.append(current)
            if len(clipped)>=3:yield clipped
    left_gap=.335*pi
    right_gap=.71*pi
    segments=((.03,left_gap-.064),(left_gap+.064,right_gap-.073),(right_gap+.073,pi-.03))
    for seg,(a,d) in enumerate(segments):
        n=ceil((d-a)*20)
        for j in range(n):
            aa=a+(d-a)*j/n;dd=a+(d-a)*(j+1)/n
            # Three generous viewing / seating tiers; front edge remains open.
            for inner,outer,z,material,depth in ((.69,.765,.54,'limestone',.21),
                                                (.765,.855,.85,'coping',.53),
                                                (.855,1.02,.93,'loam',.61)):
                pts=(xy(aa,inner,z),xy(dd,inner,z),xy(dd,outer,z),xy(aa,outer,z))
                for piece in outside_entrance(pts):
                    prism(b,piece,depth,p[material],p['stones'][(j+seg)%5])
            for k in range(3):
                inner=.773+k*.025
                pts=(xy(aa+.0015,inner,.891),xy(dd-.0015,inner,.891),
                     xy(dd-.0015,inner+.020,.891),xy(aa+.0015,inner+.020,.891))
                for piece in outside_entrance(pts):
                    prism(b,piece,.045,p['wood'])
        for j in range(n*8):
            a1=rng.uniform(a+.012,d-.012);t=rng.uniform(.870,1.006)
            x,y,z=xy(a1,t,.93)
            if abs(x+72)<3.16:continue
            if j%3==0:shrub(plants,rng,x,y,z,rng.uniform(.40,.66),rng.uniform(.33,.69),p['underleaf'],p['blossom'])
            else:sedge(plants,rng,x,y,z,rng.uniform(.37,.66),p['grass'],p['seed'],j%14==0)
    # Concentric radial flagstones and brass datum bands mark the inlet forecourt.
    for ring in range(8):
        r1=.008+ring*.084;r2=r1+.0828
        n=max(7,round(79*r2/.70))
        for j in range(n):
            a=j*pi/n+.0011;d=(j+1)*pi/n-.0011
            pts=(xy(a,r1,.339),xy(d,r1,.339),xy(d,r2,.339),xy(a,r2,.339))
            for piece in outside_entrance(pts):
                b.face(piece,p['pavers'][(j*71+ring*31+j//9)%5] if ring!=5 else p['basalt'])
    for a in (.16*pi,.52*pi,.89*pi):
        xx,yy,z=xy(a,.945,.91)
        positions.append((xx,yy,z,'tallow' if a>.67*pi else 'hackberry',.95 if a>.67*pi else 1.11))
    # Survey stone at the western entrance. Its bronze sill is incised to the
    # public reservoir datum, matching the graduation strip on the water face.
    xx,yy=x0-17.1,y0+.62
    for k,(w,d,h,col) in enumerate(((1.18,3.15,.28,'basalt'),(.89,2.93,1.42,'stones'),(.95,3.01,.10,'bronze'))):
        zz=(.34,.62,2.04)[k]
        b.box((xx,yy,zz+h/2),(w,d,h),p[col][2] if col=='stones' else p[col])
    label('南埠河标 / inscription','绿 荫 南 埠',(xx-.458,yy,1.60),.39,(-1,0,0),p['coping'])
    label('南埠河标 / brass datum','LUYIN  /  SOUTH BANK',(xx-.458,yy,1.14),.132,(-1,0,0),p['bronze'])
    for j in range(11):
        b.box((xx-.463,yy-1.18+j*.143,.85),(.031,.025,.067 if j%5 else .164),p['bronze'])
    for xx in (x0-20.5,x0+20.7):
        lamp(b,xx,y0+.05,.32,p,4.35)


def transitions(b,plants,p):
    """Grade each end into the old high quay and its lower lawn.

    The older survey draws a 24m-wide raised strip 3.15m above the meadow,
    with no masonry below it. Keep that alignment and surface in place. An
    earth batter supports the landward edge; blockwork fills the water face.
    """
    import bpy
    lawn=next((m for m in bpy.data.materials if m.name.startswith('City / Grass') and 'meadow' in m.name.lower()),p['park'])
    def smooth(t):
        t=max(0.,min(1.,t))
        return t*t*(3-2*t)
    def meadow_blend(edge):
        if lawn is p['park']:return lawn
        m=lawn.copy()
        m.name='South Bank / old meadow graded into '+('west' if edge<0 else 'east')+' park'
        nt=m.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        incoming=bs.inputs['Base Color'].links[0].from_socket
        sep=nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'],sep.inputs[0])
        ramp=nt.nodes.new('ShaderNodeMapRange');ramp.clamp=True
        ramp.inputs['From Min'].default_value=6.17+edge/1000
        ramp.inputs['From Max'].default_value=6.17+(edge+(1 if edge>0 else -1)*35)/1000
        nt.links.new(sep.outputs['X'],ramp.inputs['Value'])
        mix=nt.nodes.new('ShaderNodeMixRGB')
        mix.inputs[1].default_value=p['park'].diffuse_color
        nt.links.new(incoming,mix.inputs[2]);nt.links.new(ramp.outputs[0],mix.inputs[0])
        nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        return m
    restored=[mat('weathered reinstatement flag '+str(j),(.252*f,.247*f,.218*f),.82,grain=.034)
              for j,f in enumerate((.86,.92,.97,1.01,1.08))]
    rng=Random(65117)
    for edge,sign,deck_tip in ((WEST,-1,-129.36),(EAST,1,147.36)):
        meadow=meadow_blend(edge)
        def walk_edge(x):
            d=abs(x-edge)
            return near(x)-16-7.92*smooth(d/36)
        def walk_z(x):
            return .32-.451*smooth(abs(x-edge)/36)
        def lawn_z(x,y):
            n=near(x);d=abs(x-edge);mix=smooth(d/36)
            new=.16+.147*between(y,16.8,n-16)
            if y<16.8: new=-.14+.30*between(y,12,16.8)
            # At the outer ends it is the existing lower meadow, with a broad
            # 1:7 grass bank towards the raised historic walking route.
            old=-3.36+3.224*smooth(between(y,n-50,n-23.91))
            return (1-mix)*new+mix*old
        # The original park is open-ended. Strengthen the adjoining paths for a
        # further 105m before feathering the far end into the existing lawn.
        reach=131
        for j in range(ceil(reach/2)):
            dist=min(reach,j*2); ds=min(reach,(j+1)*2)
            a=edge+sign*dist;d=edge+sign*ds
            lowa=12 if dist<36 else min(walk_edge(a)-8,near(a)-49)
            lowd=12 if ds<36 else min(walk_edge(d)-8,near(d)-49)
            c1,c2=walk_edge(a),walk_edge(d)
            for band in range(12):
                t,u=band/12,(band+1)/12
                yy=(lowa+(c1-lowa)*t,lowd+(c2-lowd)*t,lowd+(c2-lowd)*u,lowa+(c1-lowa)*u)
                coords=[(xx,y,lawn_z(xx,y)) for xx,y in zip((a,d,d,a),yy)]
                if ds>111:
                    coords=[(xx,y,zz-(zz+3.36)*smooth((abs(xx-edge)-111)/20)) for xx,y,zz in coords]
                b.face(coords if sign>0 else coords[::-1],meadow)
        # Relayed flags are a fan continuous with the entire promenade width.
        # Both stone and the long curb return smoothly to the old walking datum.
        for j in range(33):
            a=edge+sign*1.09*j;d=edge+sign*1.09*(j+1)
            for row in range(20):
                t,u=row/20+.0003,(row+1)/20-.0003
                aa=a+sign*.005;dd=d-sign*.005
                pts=[]
                for xx,frac in ((aa,t),(dd,t),(dd,u),(aa,u)):
                    left=walk_edge(xx)
                    yy=left+(near(xx)+.30-left)*frac
                    z=walk_z(xx)+.003
                    pts.append((xx,yy,z))
                flags=restored if rng.random()<smooth((j-9)/21) else p['pavers']
                b.face(pts if sign>0 else pts[::-1],flags[(j*31+row*17+row//3)%5])
        # Tie into the surviving posts of the old quay. On its western arm a
        # 130m break in the survey handrail once anticipated an unbuilt landing.
        # The east post and far-west handrail were measured from city.py's survey.
        last=(-287.25 if sign<0 else 159.15)
        stations=max(5,ceil(abs(last-edge)/2.5))
        pts=[]
        for j in range(stations+1):
            x=edge+(last-edge)*j/stations
            shoulder=smooth((abs(x-edge)-abs(last-edge)+5.7)/5.7)
            y=near(x)+.08-1.28*shoulder
            floor=max(.118,walk_z(x))*(1-shoulder)+.10*shoulder
            pts.append((x,y,floor))
        rail(b,pts,p,pitch=1.62)
        # Historic masonry between the new landings and old masonry noses; the
        # last visible course is wet and the granite cap is at the old curb datum.
        end=edge+sign*reach
        length=abs(end-deck_tip)
        for course in range(11):
            dist=0.
            while dist<length:
                width=rng.uniform(.97,1.86)
                stop=min(length,dist+width)
                x=deck_tip+sign*(dist+.005);xx=deck_tip+sign*(stop-.004)
                if stop-dist>.03:
                    def top_at(q):
                        if sign*(q-edge)<=0:return .32
                        return max(.122,walk_z(q))
                    top0,top1=top_at(x),top_at(xx)
                    z0=top0-.412*course;z1=top1-.412*course
                    # Projecting ashlar block face and sloping toe beside water.
                    pts=((x,near(x)+.365,z0-.405),(xx,near(xx)+.365,z1-.405),
                         (xx,near(xx)+.365,z1),(x,near(x)+.365,z0))
                    b.face(pts if sign<0 else pts[::-1],p['alkali'] if course>8 else rng.choice(p['stones']))
                    if course==0:
                        pts=((x,near(x)-.21,z0+.008),(xx,near(xx)-.21,z1+.008),
                             (xx,near(xx)+.365,z1+.008),(x,near(x)+.365,z0+.008))
                        b.face(pts if sign>0 else pts[::-1],p['coping'])
                dist=stop
        # Under the historic promenade the lawn otherwise ends in a visible
        # black void before reaching the reservoir. A solid tapered toe stays
        # below the water and meets the original concrete revetment.
        n=ceil(length/2.8)
        for j in range(n):
            x=deck_tip+sign*length*j/n;xx=deck_tip+sign*length*(j+1)/n
            pts=((x,near(x)+.31,-4.99),(xx,near(xx)+.31,-4.99),(xx,near(xx)+.31,.118),(x,near(x)+.31,.118))
            b.face(pts,p['alkali'])
        # Looser riverside grasses and small shrubs ease the formal garden
        # planting into the old meadow. They follow the actual bank profile.
        for j in range(770):
            dist=rng.uniform(3,101);xx=edge+sign*dist
            yw=walk_edge(xx);yy=yw-rng.uniform(1.1,17)
            if yy<13.9:continue
            if sin(.122*dist+.23*(yy-yw))+sin(.31*dist-.16*(yy-yw))<.1:continue
            ground=lawn_z(xx,yy)
            if j%6==0:shrub(plants,rng,xx,yy,ground,.49,.62,p['underleaf'],[])
            else:sedge(plants,rng,xx,yy,ground,rng.uniform(.3,.67),p['grass'],p['seed'],j%9==0)
