"""Luyin's municipal market. A service gallery feeds two public shopping aisles.

All dimensions are in metres. The public cross-aisle passes through bay 6;
street, storage and wet-stall doors remain reachable with a hand truck.
"""
from math import cos, pi, sin, sqrt
import random

from river_ward.common import Batch, label, mat


def finishes():
    # Clay and blue-green ceramic survive from the older market. Galvanised
    # northlights, a teaching kitchen and timber shop fittings are later work.
    values = {
        "plaster": ((.67,.56,.407),.84,0,.10),
        "tile": ((.68,.72,.61),.40,.04,.05),
        "green": ((.054,.246,.201),.35,.21,.08),
        "deep": ((.025,.091,.089),.46,.43,.07),
        "upright": ((.088,.179,.15),.42,.56,.09),
        "copper": ((.317,.179,.091),.39,.64,.07),
        "roof": ((.17,.255,.237),.53,.62,.31),
        "seam": ((.254,.331,.286),.46,.63,.09),
        "cinder": ((.215,.22,.193),.84,0,.12),
        "grout": ((.27,.273,.228),.76,0,.12),
        "brick": ((.453,.186,.11),.79,0,.09),
        "stone": ((.486,.43,.331),.73,0,.17),
        "wood": ((.403,.22,.106),.57,.03,.07),
        "lightwood": ((.571,.38,.20),.67,0,.06),
        "cloth": ((.62,.311,.122),.9,0,.055),
        "oat": ((.76,.693,.527),.86,0,.045),
        "darkwood": ((.233,.133,.068),.65,0,.035),
        "black": ((.036,.049,.048),.49,.18,.02),
        "steel": ((.43,.46,.435),.34,.74,.047),
        "glass": ((.097,.223,.214),.32,.37,0),
        "opal": ((.91,.77,.52),.35,.06,0),
        "ink": ((.82,.81,.65),.54,.07,.02),
        "tomato": ((.635,.074,.029),.45,0,.008),
        "orange": ((.817,.25,.040),.51,0,.008),
        "pear": ((.349,.481,.105),.48,0,.01),
        "leaf": ((.081,.242,.078),.62,0,.012),
        "leaf2": ((.22,.377,.104),.62,0,.01),
        "loaf": ((.647,.337,.127),.69,0,.016),
        "tea": ((.328,.263,.142),.83,0,.018),
        "milk": ((.825,.796,.624),.56,0,.01),
    }
    return {key: mat("Market / "+key,*v,emission=1.5 if key=="opal" else 0)
            for key,v in values.items()}


EDGES = tuple(-62 + i*6.8 for i in range(11))
BAYS = tuple((a+b)/2 for a,b in zip(EDGES, EDGES[1:]))
YC = -90.1
HALF_SPAN = 14.8
EAVE = 5.48
RISE = 4.62


def crown(y):
    """Segmental arch whose intrados and standing seams follow one radius."""
    radius = (HALF_SPAN**2+RISE**2)/(2*RISE)
    return EAVE + sqrt(max(0,radius**2-(y-YC)**2)) - (radius-RISE)


def band(b, x1, x2, y1, z1, y2, z2, thick, material):
    b.solid([(x,y,z+d) for d in (-thick,0)
             for x,y,z in ((x1,y1,z1),(x2,y1,z1),(x2,y2,z2),(x1,y2,z2))],
            [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)


def arc_roof(p):
    b = Batch()
    y_samples = [YC + HALF_SPAN*j/8 for j in range(-8,9)]
    # The glazed ridge monitor admits daylight through open side lights. Sheet
    # thickness, drips and the space between underside and tie are visible.
    for ix,(x1,x2) in enumerate(zip(EDGES,EDGES[1:])):
        for j,(lo,hi) in enumerate(zip(y_samples,y_samples[1:])):
            if j in (7,8):
                continue
            band(b,x1,x2,lo,crown(lo),hi,crown(hi),.121,p["roof"])
            # Timber-wool acoustic lining between the old trusses reflects
            # stall light back down into the public aisles.
            b.face([(x1+.12,hi,crown(hi)-.125),(x2-.12,hi,crown(hi)-.125),
                    (x2-.12,lo,crown(lo)-.125),(x1+.12,lo,crown(lo)-.125)],p["plaster"])
            if j in (0,3,6,9,12,15):
                b.beam((x1,lo,crown(lo)-.21),(x2,lo,crown(lo)-.21),.096,p["upright"])
            for k in range(6):
                x=x1+k*(x2-x1)/6
                b.beam((x,lo,crown(lo)+.012),(x,hi,crown(hi)+.012),.014,p["seam"],5)
        for sign in (-1,1):
            y = YC + sign*1.90
            band(b,x1,x2,YC,crown(YC)+1.06,y,crown(YC)+.85,.085,p["seam"])
            b.box(((x1+x2)/2,y,10.19),(x2-x1,.080,.105),p["deep"])
            b.box(((x1+x2)/2,y,10.88),(x2-x1,.080,.08),p["deep"])
            for k in range(5):
                b.box((x1+k*(x2-x1)/5,y,10.54),(.055,.072,.70),p["deep"])
        # Rolled rain gutters, with leader heads attached at alternate trusses.
        for sign in (-1,1):
            y=YC+sign*(HALF_SPAN+.03)
            b.box(((x1+x2)/2,y,EAVE-.09),(x2-x1,.19,.16),p["copper"])
            if ix%2==1:
                b.box((x1+.22,y,EAVE-.25),(.28,.23,.23),p["copper"])
                b.beam((x1+.22,y,EAVE-.28),(x1+.22,y,.2),.068,p["copper"],12)
    for ii,x in enumerate(EDGES):
        for lo,hi in zip(y_samples,y_samples[1:]):
            b.beam((x,lo,crown(lo)-.21),(x,hi,crown(hi)-.21),.118,p["upright"],8)
        b.beam((x,YC-HALF_SPAN,EAVE-.18),(x,YC+HALF_SPAN,EAVE-.18),.057,p["upright"],10)
        for j in range(1,8):
            y=YC+HALF_SPAN*(j-4)/4
            b.beam((x,y,EAVE-.18),(x,y,crown(y)-.23),.041,p["upright"])
            if j<7:
                yn=y+HALF_SPAN/4
                a,bz=(crown(y)-.23,EAVE-.18) if j<4 else (EAVE-.18,crown(yn)-.23)
                b.beam((x,y,a),(x,yn,bz),.033,p["upright"])
        for sign in (-1,1):
            y=YC+sign*(HALF_SPAN-.13)
            b.box((x,y,2.65),(.45,.53,5.30),p["plaster"])
            b.box((x,y,.66),(.51,.59,1.32),p["green"])
            b.box((x,y,.071),(.59,.67,.142),p["stone"])
            b.box((x,y,1.285),(.53,.61,.075),p["ink"])
            b.box((x,y,5.10),(.64,.68,.27),p["stone"])
            b.beam((x,y-sign*.17,4.65),(x,y-sign*.90,5.60),.087,p["upright"])
        # Raked brick corbels and end-wall vertical sash in the spandrel.
        if ii in (0,len(EDGES)-1):
            for k in range(-8,9):
                y=YC+k*1.66
                b.box((x,y,(EAVE+crown(y))*.5-.13),(.083,.075,max(.10,crown(y)-EAVE)),p["upright"])
    b.finish("Market hall / segmental iron trusses, patinated sheets and ventilating roof monitor")


def sign(b,p,name,words,x,y,z,w,h,normal=(0,-1,0),color="green",letter=.43):
    """Painted enamel carrier and raised, appropriately sided type."""
    nx,ny,_=normal
    b.box((x,y,z),(.095 if nx else w,.095 if ny else w,h),p["copper"])
    b.box((x+nx*.052,y+ny*.052,z),(.015 if nx else w-.08,.015 if ny else w-.08,h-.075),p[color])
    label("Market / "+name,words,(x+nx*.066,y+ny*.066,z),letter*2.22,normal,p["ink"])


def lower_sheds(p):
    b=Batch()
    # Independent low protective loggia extends over the space to browse the
    # south counters. Scallops and edge binding pick up the phase of each bay.
    public_gate=5
    for i,cx in enumerate(BAYS):
        x1,x2=EDGES[i]+.09,EDGES[i+1]-.09
        if i==public_gate:
            sign(b,p,"public crosswalk","南 埠 街 市",cx,-105.05,4.48,6.41,1.32,letter=.84)
            label("Market / founding","S O U T H    B A N K    E X C H A N G E", (cx,-105.12,3.99),.34,(0,-1,0),p["ink"])
            continue
        yback,yfront=-104.76,-106.84
        zback,zfront=3.86,3.34
        for s in range(12):
            xa=x1+(x2-x1)*s/12; xb=x1+(x2-x1)*(s+1)/12
            tone=p["cloth"] if i in (0,1,4,7) else p["oat"]
            band(b,xa,xb,yfront,zfront,yback,zback,.031,tone)
            depth=.12
            ztop=zfront-.015
            steps=[(xa+(xb-xa)*k/6,yfront,ztop-depth-.08*sin(pi*k/6)) for k in range(7)]
            b.face([(xa,yfront,ztop),*steps,(xb,yfront,ztop)],tone)
            if s in (1,10):
                band(b,xa+.046,xa+.069,yfront,zfront+.012,yback,zback+.012,.008,p["green"])
        for xx in (x1+.04,x2-.04):
            b.beam((xx,yback,2.88),(xx,yfront,3.28),.026,p["copper"])
        b.box((cx,-104.84,3.88),(x2-x1,.14,.17),p["upright"])
        b.box((cx,-104.84,2.97),(x2-x1-.60,.11,.22),p["deep"])
    # A projecting glazed-enamel blade identifies the middle entrance when
    # approached parallel to the street. Its bracket lands on a structural pier.
    xx,yy=EDGES[5],-106.03
    for z in (4.18,7.78):
        b.beam((xx,-103.54,z),(xx,-106.14,z),.073,p["upright"])
        b.beam((xx,-103.55,z-.68),(xx,-105.09,z),.045,p["upright"])
    b.beam((xx,-103.54,4.05),(xx,-103.54,7.82),.084,p["upright"])
    b.box((xx,yy,5.95),(.25,1.40,3.71),p["copper"])
    for nx in (-1,1):
        b.box((xx+nx*.136,yy,5.95),(.025,1.29,3.58),p["green"])
        for j,ch in enumerate("南埠街市"):
            label("Market / entrance blade",ch,(xx+nx*.156,yy,7.11-j*.77),
                  1.96,(nx,0,0),p["ink"])
        for sy in (-1,1):
            b.box((xx+nx*.154,yy+sy*.57,5.95),(.013,.025,3.24),p["copper"])
    # Glazed return / north back-of-house in a full-width shallow wing.
    b.box((-28,-70.14,4.50),(68,9.08,.28),p["stone"])
    for a,c in ((-62,-55.2),(-44.6,-28.2),(-20.7,6)):
        b.box(((a+c)/2,-66.62,1.87),(c-a,.32,3.74),p["brick"])
        b.box(((a+c)/2,-66.45,1.02),(c-a,.07,.085),p["stone"])
        for k in range(max(1,int((c-a)/3.35))):
            x=a+1.65+k*3.35
            b.box((x,-66.43,2.63),(2.65,.115,1.34),p["deep"])
            for j in range(3):
                b.box((x+(j-1)*.85,-66.35,2.64),(.79,.038,1.13),p["glass"])
    # Loading bays have an actual deep opening with parked pallets. No ramp
    # intersects the main cross-aisle, which continues right to the avenue.
    for x in (-54.95,-49.85,-44.8):
        b.box((x,-66.63,1.99),(.24,.32,3.98),p["plaster"])
        b.box((x,-65.75,.44),(.21,.21,.88),p["deep"])
    for x in (-52.4,-47.3):
        for j in range(10):
            b.box((x,-66.65,3.23+.073*j),(4.71,.13,.064),p["steel"])
    sign(b,p,"receiving","收货  /  RECEIVING",-49.8,-66.45,4.01,8.73,.50,(0,1,0),letter=.40)
    sign(b,p,"water gate","市 街    /    MARKET WALK",-24.45,-66.43,4.10,6.77,.52,(0,1,0),letter=.38)
    for x in (-61.8,5.76):
        b.box((x,-70.68,2.16),(.24,8.25,4.32),p["brick"])
    # Service gallery has doors into its separate stall storage rooms.
    for xa,xb in ((-61.9,-56),(-53,-38),(-35,-27.9),(-21.1,-13.5),(-10.1,5.9)):
        b.box(((xa+xb)/2,-74.56,2.04),(xb-xa,.2,4.08),p["tile"])
    b.finish("Market hall / street loggia, back of house and loading gallery")


def annex(p):
    b=Batch()
    glass=mat("Market / laminated dining-room windows",(.72,.80,.75),.15)
    tree=glass.node_tree
    if not tree.nodes.get("Dining room Fresnel"):
        f=tree.nodes.new("ShaderNodeFresnel");f.name="Dining room Fresnel"
        f.inputs["IOR"].default_value=1.50
        trans=tree.nodes.new("ShaderNodeBsdfTransparent")
        trans.inputs[0].default_value=(.965,.982,.972,1)
        reflection=tree.nodes.new("ShaderNodeBsdfGlossy")
        reflection.inputs["Roughness"].default_value=.092
        mix=tree.nodes.new("ShaderNodeMixShader")
        for output,input_ in ((f.outputs[0],mix.inputs[0]),(trans.outputs[0],mix.inputs[1]),
                              (reflection.outputs[0],mix.inputs[2]),
                              (mix.outputs[0],next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL").inputs["Surface"])):
            tree.links.new(output,input_)
    x1,x2=6.16,22.7
    y1,y2=-105.2,-66.8
    # Hollow community kitchens around their central passage. Street sides
    # carry deep tinted windows, quarry-tile spandrels and a common parapet.
    for z in (4.63,8.35,12.08):
        if z>10:
            b.box(((x1+x2)/2,(y1+y2)/2,z),(x2-x1,y2-y1,.30),p["stone"])
        else:
            # The stairs terminate on the slab at y=-82.45 after each flight.
            for xa,xb,ya,yb in ((x1,x2,y1,-82.45),(x1,x2,-76.8,y2),
                                 (x1,16.48,-82.45,-76.8),(19.74,x2,-82.45,-76.8)):
                b.box(((xa+xb)/2,(ya+yb)/2,z),(xb-xa,yb-ya,.30),p["stone"])
    for edge,aa,bb,xside in [(x1,y1,y2,True),(x2,y1,y2,True),
                               (y1,x1,x2,False),(y2,x1,x2,False)]:
        count=8 if xside else 4
        length=(bb-aa)/count
        for j in range(count):
            center=aa+length*(j+.5)
            def part(c,z,w,h,depth,material):
                pos=(edge,c,z) if xside else (c,edge,z)
                size=(depth,w,h) if xside else (w,depth,h)
                b.box(pos,size,material)
            part(aa+length*j+.16,5.98,.31,11.96,.43,p["brick"])
            # Leave west & east entrances (+ loading on the north) genuinely open.
            door=(xside and j in (2,3)) or (not xside and j==1)
            if not door:
                part(center,.47,length-.28,.94,.40,p["brick"])
                part(center,2.19,length-.35,2.47,.024,glass)
                part(center,2.19,.061,2.49,.20,p["deep"])
                part(center,2.93,length-.28,.065,.19,p["deep"])
            for floor in (4.65,8.37):
                part(center,floor+.55,length,1.07,.47,p["brick"])
                part(center,floor+2.04,length-.32,1.90,.03,glass if floor<8 and j%3 else p["glass"])
                for k in range(3):
                    part(aa+length*(j+(k+1)/4),floor+2.04,.066,1.97,.27,p["upright"])
                part(center,floor+2.56,length-.30,.061,.24,p["upright"])
                part(center,floor+1.09,length-.18,.16,.69,p["stone"])
                part(center,floor+3.37,length,.72,.41,p["plaster"])
            part(center,12.59,length,.85,.34,p["brick"])
            part(center,13.03,length,.10,.48,p["stone"])
    for x in (8.1,12.1,16.1,20.1):
        for y in (-76,-96):
            b.box((x,y,5.226),(2.2,1.11,.89),p["wood"])
            b.box((x,y,5.708),(2.29,1.18,.085),p["steel"])
            for offset in (-.68,.44):
                crock(b,x+offset,y,5.752,.232,.178,p["copper"],p["steel"])
    # A servery pass and a flush menu cabinet give the dining wing its public
    # face from the trading floor. The clear gates continue to Bridge Road.
    for y in (-101.6,-97.3):
        b.box((11.35,y,.513),(1.0,3.95,.99),p["green"])
        b.box((11.35,y,1.045),(1.08,4.07,.074),p["steel"])
        for dy in (-1.21,-.47,.27,1.01):
            crock(b,11.27,y+dy,1.085,.183,.24,p["copper"],p["steel"])
    sign(b,p,"hall canteen","南 埠 食 堂",6.01,-89.97,3.61,6.27,.83,(-1,0,0),letter=.63)
    b.box((6.005,-84.72,1.82),(.13,1.58,1.48),p["copper"])
    b.box((5.927,-84.72,1.82),(.028,1.48,1.38),p["deep"])
    for name,words,z,sz in (("menu title","今日午市",2.19,.48),("menu first","米饭  ·  时蔬",1.93,.37),
                           ("menu second","焖鱼  ·  蒸点",1.69,.37),("menu hours","11:00   –   14:30",1.43,.245)):
        label("Market / "+name,words,(5.902,-84.72,z),sz,(-1,0,0),p["ink"])
    # Wayfinding tower houses the kitchen extract risers. The on-street dial
    # faces the bridge approach; its four fasteners, ticks and hands are geometry.
    x,y=19.44,-100.78
    b.box((x,y,14.98),(5.45,5.96,5.91),p["brick"])
    b.box((x,y,17.86),(5.87,6.37,.28),p["stone"])
    for j in range(11):
        b.box((x,y,18.06+j*.157),(4.93,5.42,.091),p["upright"])
    for sx in (-1,1):
        for sy in (-1,1):
            b.box((x+sx*2.32,y+sy*2.45,18.85),(.125,.125,1.89),p["deep"])
    b.box((x,y,19.78),(5.69,6.31,.17),p["copper"])
    for nx,ny in ((1,0),(0,-1)):
        cx,cy=x+nx*2.79,y+ny*3.02
        a=(cx,cy,15.38); target=(cx+nx*.092,cy+ny*.092,15.38)
        b.beam(a,target,1.73,p["deep"],52)
        off=.105
        b.beam(target,(cx+nx*off,cy+ny*off,15.38),1.58,p["oat"],52)
        def dial(deg,rad,offset):
            theta=deg*pi/180
            return (cx+nx*offset-ny*sin(theta)*rad,cy+ny*offset+nx*sin(theta)*rad,15.38+cos(theta)*rad)
        for hr in range(12):
            b.beam(dial(hr*30,1.34,.132),dial(hr*30,1.47,.132),.031,p["deep"])
        for deg,rad,thick in ((64,1.17,.056),(302,.81,.073)):
            b.beam(dial(deg,0,.16),dial(deg,rad,.16),thick,p["deep"],8)
    sign(b,p,"teaching kitchen","南 埠 公 共 厨 房",15.0,-105.49,4.00,9.29,.78,letter=.61)
    sign(b,p,"east gate","市 场 食 堂",22.98,-91.0,4.00,8.09,.78,(1,0,0),letter=.61)
    b.finish("Market hall / working teaching kitchen, tiled street dining room and extract tower")
 

def shelf(b,p,x,y,z,w,d):
    for sx in (-1,1):
        for sy in (-1,1):
            b.box((x+sx*(w/2-.06),y+sy*(d/2-.05),z/2),(.056,.058,z),p["upright"])
    b.box((x,y,z),(w,d,.073),p["wood"])
    b.box((x,y,.22),(w-.10,d-.10,.047),p["darkwood"])


def fruit_form(b,c,scale,m,kind,phase):
    """A small lathed fruit or loaf, with shoulders and a hollow at the stem."""
    x,y,z=c; rx,ry,rz=scale
    profile=((-1,.22),(-.76,.70),(-.28,.96),(.16,1),(.61,.84),(.91,.47),(.84,.13))
    if kind=="pear":
        profile=((-1,.21),(-.80,.71),(-.39,.99),(.00,.99),(.48,.67),(.91,.40),(1,.18))
    rings=[]
    for dz,r in profile:
        rings.append([(x+rx*r*cos(a+phase)*(1+.03*sin(5*a+phase)),y+ry*r*sin(a+phase),z+rz*dz)
                      for a in (j*pi/5 for j in range(10))])
    points=sum(rings,[])
    faces=[tuple(reversed(range(10)))]
    for j in range(len(rings)-1):
        faces.extend((10*j+k,10*j+(k+1)%10,10*j+(k+1)%10+10,10*j+k+10) for k in range(10))
    faces.append(tuple(range(len(points)-10,len(points))))
    b.solid(points,faces,m)


def crate(b,p,x,y,z,w=.67,d=.49,h=.23):
    b.box((x,y,z+.019),(w-.04,d-.04,.034),p["wood"])
    for s in (-1,1):
        for tt in (-1,1):
            b.box((x+s*(w/2-.032),y+tt*(d/2-.027),z+h/2),(.055,.049,h),p["lightwood"])
        for tier in range(3):
            zz=z+.034+(h-.066)*tier/2
            b.box((x,y+s*d/2,zz),(w,.021,.048),p["lightwood"])
            b.box((x+s*w/2,y,zz),(.021,d-.021,.048),p["wood"])


def produce(b,p,x,y,z,index,rng):
    for j in range(4):
        xx=x+(j-1.5)*.78
        crate(b,p,xx,y,z,.72,.56,.175)
        kind=("tomato","pear","orange","leaf")[(index+j)%4]
        if kind=="leaf":
            for v in range(3):
                for k in range(4):
                    u=xx+(k-1.5)*.16+rng.uniform(-.013,.013); t=y+(v-1)*.13
                    for n in range(7):
                        a=n*2*pi/7+rng.uniform(-.15,.15); dx,dy=cos(a)*.073,sin(a)*.073
                        b.face([(u,t,z+.08),(u+dx*.62-dy*.34,t+dy*.62+dx*.34,z+.18),
                                (u+dx,t+dy,z+.206+rng.uniform(-.012,.024)),(u+dx*.62+dy*.31,t+dy*.62-dx*.31,z+.17)],
                               p["leaf"] if n%3 else p["leaf2"])
            continue
        for layer,cols,rows in ((0,6,4),(1,5,3),(2,4,2)):
            for v in range(rows):
                for k in range(cols):
                    if layer==2 and rng.random()<.40: continue
                    u=xx+(k-(cols-1)/2)*.098+rng.uniform(-.008,.008)
                    t=y+(v-(rows-1)/2)*.109+rng.uniform(-.009,.009)
                    zz=z+.095+layer*.079
                    r=.052*rng.uniform(.91,1.1)
                    fruit_form(b,(u,t,zz),(r,r,r*(1.25 if kind=="pear" else .94)),p[kind],kind,rng.random()*pi)
                    if kind=="pear" and layer:
                        b.beam((u,t,zz+r),(u+.006,t+.001,zz+r+.021),.0029,p["darkwood"],5)


def crock(b,x,y,z,h,r,base,lid):
    b.beam((x,y,z),(x,y,z+h*.81),r,base,12)
    b.beam((x,y,z+h*.81),(x,y,z+h*.95),r*.88,base,12)
    b.beam((x,y,z+h*.95),(x,y,z+h),r*.91,lid,12)


def stock(b,p,x,y,z,kind,idx,rng):
    if kind=="garden":
        produce(b,p,x,y,z,idx,rng)
    elif kind=="bake":
        for n in range(4):
            xx=x+(n-1.5)*.78
            b.box((xx,y,z+.027),(.72,.55,.04),p["lightwood"])
            for k in range(3):
                for row in range(2):
                    u=xx+(k-1)*.202; v=y+(row-.5)*.234
                    fruit_form(b,(u,v,z+.111),(.095,.111,.074),p["loaf"],"loaf",rng.uniform(-.25,.25))
                    for j in (-1,0,1):
                        b.beam((u-.038,v+j*.036,z+.166),(u+.038,v+j*.036+.017,z+.17),.005,p["milk"],6)
    elif kind=="tea":
        for j in range(4):
            for k in range(3):
                u=x+(j-1.5)*.64; v=y+(k-1)*.175
                crock(b,u,v,z,.181,.084,p[("copper","green","oat","tea")[j]],p["copper"])
        b.box((x+1.58,y,z+.10),(.38,.46,.20),p["deep"])
        b.box((x+1.58,y,z+.212),(.419,.48,.032),p["steel"])
    else:
        for j in range(4):
            u=x+(j-1.5)*.76
            crock(b,u,y,z,.255,.23,p["lightwood"],p["wood"])
            for i in range(3):
                b.beam((u,y,z+.066*i+.052),(u,y,z+.066*i+.060),.236,p["darkwood"],28)
            b.beam((u-.065,y,z+.254),(u+.065,y,z+.254),.020,p["copper"],8)


def island_backbar(b,p,x,y,kind,i):
    # Double-aspect lockable islands: stock is replenished from the rear
    # service aisle. The backbar and its returns frame the keeper and goods.
    back=y+2.35
    b.box((x,back,1.02),(4.33,.152,2.04),p["tile"])
    for dz in (1.43,1.53):
        b.box((x,back-.089,dz),(4.34,.038,.072),p["green"])
    for dx in (-2.15,2.15):
        b.box((x+dx,back-.38,.65),(.083,.84,1.30),p["tile"])
        b.box((x+dx,back-.38,1.32),(.099,.88,.062),p["green"])
    b.box((x,back-.38,.47),(4.15,.63,.87),p["wood"] if kind in ('tea','bake') else p["green"])
    for jj in range(5):
        xx=x+(jj-2)*.81
        b.box((xx,back-.707,.466),(.77,.041,.74),p["darkwood"] if kind in ('tea','bake') else p["deep"])
        b.beam((xx+.18,back-.74,.70),(xx+.31,back-.74,.70),.012,p["copper"])
    b.box((x,back-.40,.931),(4.28,.74,.066),p["steel"])
    if kind=="garden":
        # Pigeonholes receive shallow produce trays brought from storage.
        for z in (1.05,1.50,1.95):
            b.box((x,back-.23,z),(3.94,.34,.042),p["wood"])
            for jj in range(5):
                xx=x+(jj-2)*.76
                crate(b,p,xx,back-.27,z+.025,.65,.31,.248)
                b.box((xx,back-.435,z+.173),(.28,.011,.073),p["oat"])
    elif kind=="bake":
        for dx in (-.99,.54):
            b.box((x+dx,back-.28,1.62),(1.38,.43,1.32),p["steel"])
            for z in (1.31,1.84):
                b.box((x+dx,back-.511,z),(1.14,.055,.41),p["black"])
                b.box((x+dx,back-.546,z+.04),(.83,.026,.24),p["copper"])
                b.beam((x+dx-.35,back-.59,z-.121),(x+dx+.35,back-.59,z-.121),.019,p["steel"])
    elif kind=="steam":
        b.box((x,back-.52,2.43),(3.81,.81,.36),p["steel"])
        b.box((x,back-.23,2.88),(.68,.51,.56),p["steel"])
        for j in range(3):
            xx=x+(j-1)*.93
            crock(b,xx,back-.40,.965,.326,.288,p["copper"],p["steel"])
            for sy in (-1,1):
                b.beam((xx+sy*.29,back-.43,1.18),(xx+sy*.37,back-.43,1.18),.018,p["steel"])
    else:
        for z in (1.25,1.64,2.03):
            b.box((x,back-.23,z),(3.90,.37,.046),p["wood"])
            for j in range(8):
                xx=x+(j-3.5)*.46
                crock(b,xx,back-.24,z+.029,.214,.102,p[("green","oat","copper")[(j+i)%3]],p["copper"])
                b.box((xx,back-.339,z+.133),(.110,.009,.071),p["ink"])
    if kind in ("bake","garden","tea"):
        # Stretched cotton panels descend from the ridge to the fascia.
        # The oiled-bronze clips articulate each of the four independent covers.
        for j in range(6):
            xa=x-2.20+j*4.4/6;xb=xa+4.4/6-.014
            tone=p[("cloth" if kind=="garden" else "oat") if j%2==0 else ("oat" if kind=="garden" else "green")]
            band(b,xa,xb,y+.24,2.91,back,3.31,.030,tone)
            b.box(((xa+xb)/2,y+.244,2.846),(xb-xa,.036,.137),tone)
        for dx in (-2.13,2.13):
            b.beam((x+dx,back,.97),(x+dx,back,3.29),.033,p["upright"])
            b.beam((x+dx,y+.25,2.88),(x+dx,back,3.29),.029,p["copper"])


STALLS = (
    ("园圃青蔬","garden"),("禾记蒸点","steam"),("晨炉面包","bake"),("青瓷茶庄","tea"),
    ("南岸果社","garden"),None,("合作社菜蔬","garden"),("洲头蒸笼","steam"),
    ("日麦烘焙","bake"),("水门茶行","tea"),
)


def trading_floor(p):
    rng=random.Random(715)
    hall=Batch()
    # Bay 5 stays open north to south. Waist-height counters are grouped at
    # the spine and at the walls, leaving two longitudinal public aisles.
    for i,cx in enumerate(BAYS):
        if STALLS[i] is None: continue
        words,kind=STALLS[i]
        for row,yy in enumerate((-102.55,-86.4,-79.86)):
            if row==2 and i%2==0: continue
            if row==1 and i in (0,9): continue
            counter=Batch()
            w=4.53 if row==0 else 3.92
            counter.box((cx,yy,.429),(w,.86,.77),p["green"] if row==0 else p["grout"])
            # Individual glazed tile returns around the timber & terrazzo top.
            tile_count=int(w/.29)
            for k in range(tile_count):
                xx=cx+w*((k+.5)/tile_count-.5)
                for t in range(3):
                    counter.box((xx,yy-.439,.185+t*.212),(w/tile_count-.009,.023,.201),
                                p["tile"] if t!=2 or k%2==0 else p["green"])
            counter.box((cx,yy,.859),(w+.10,.98,.087),p["stone"])
            counter.box((cx,yy-.491,.827),(w+.07,.023,.047),p["copper"])
            if row==0:
                stock(counter,p,cx,yy,.903,kind,i,rng)
                # Rear working surfaces, stocked shelves, till and pendants.
                shelf(counter,p,cx,-99.70,.85,4.76,.59)
                for z in (1.36,1.80):
                    counter.box((cx,-99.48,z),(4.4,.33,.040),p["wood"])
                    for dx in (-1.97,.0,1.97):
                        counter.beam((cx+dx,-99.32,z-.20),(cx+dx,-99.62,z-.02),.015,p["upright"])
                    for k in range(9):
                        if k==5 and i%2==1: continue
                        crock(counter,cx+(k-4)*.375,-99.46,z+.03,.16+.045*((i+k)%3),.07,
                              p[("tea","green","copper","milk")[(k+i)%4]],p["copper"])
                for dx in (-1.86,1.86):
                    counter.box((cx+dx,-99.32,1.147),(.050,.057,1.34),p["upright"])
                counter.box((cx+1.83,yy,.95),(.40,.34,.10),p["deep"])
                counter.box((cx+1.82,yy+.04,1.048),(.30,.06,.16),p["black"])
                for dx in (-1.38,1.38):
                    for a,c in ((2.76,3.35),):
                        counter.beam((cx+dx,yy,a),(cx+dx,yy,c),.009,p["black"])
                    counter.beam((cx+dx,yy,2.73),(cx+dx,yy,2.77),.18,p["upright"],20)
                    counter.beam((cx+dx,yy,2.722),(cx+dx,yy,2.729),.155,p["opal"],20)
                sign(counter,p,"tenant %02d"%(i+1),words,cx,-103.78,2.51,3.48,.56,letter=.47)
                for dx in (-1.38,1.38):
                    counter.beam((cx+dx,-103.78,2.79),(cx+dx,-103.78,3.71),.012,p["steel"])
                for dx in (-1.13,.90):
                    counter.box((cx+dx,yy-.39,1.132),(.33,.022,.16),p["oat"])
                    label("Market / lot price",("5.80","8.20","6.50")[(i+row)%3],
                          (cx+dx,yy-.405,1.131),.25,(0,-1,0),p["black"])
                    counter.beam((cx+dx,yy-.38,.91),(cx+dx,yy-.38,1.13),.009,p["steel"])
            elif row==1:
                stock(counter,p,cx,yy,.903,kind,i+2,rng)
                island_backbar(counter,p,cx,yy,kind,i)
                # A steel canopy track doubles as the tenants' illuminated
                # fascia, facing the covered interior public aisle.
                for dx in (-1.88,1.88):
                    counter.box((cx+dx,yy+.39,1.82),(.074,.083,2.03),p["upright"])
                counter.box((cx,yy+.39,2.815),(3.93,.11,.14),p["upright"])
                counter.box((cx,yy+.39,2.732),(3.77,.078,.026),p["opal"])
                sign(counter,p,"covered stall %02d"%i,words,cx,yy+.32,2.51,2.92,.54,
                     color="brick" if i%3==0 else "green",letter=.41)
            else:
                for k in range(4):
                    xx=cx+(k-1.5)*.75
                    if (i+k)%4==0: crate(counter,p,xx,yy,.904)
                    else: crock(counter,xx,yy,.905,.25,.19,p[("oat","copper","green")[k%3]],p["lightwood"])
            counter.finish("Market stall %02d.%d / %s"%(i+1,row+1,words))
        # Shallow trench serving the wet wall gets a proper grated cover.
        hall.box((cx,-103.28,.018),(6.29,.14,.029),p["black"])
        for k in range(30):
            hall.box((cx+(k-14.5)*.207,-103.28,.037),(.032,.132,.017),p["steel"])
    for x in (-58,-51,-44,-37,-31,-18,-11,-4,3):
        for y in (-96,-82):
            hall.beam((x,y,4.12),(x,y,crown(y)-.30),.014,p["black"])
            hall.box((x,y,4.06),(1.83,.13,.13),p["upright"])
            hall.box((x,y,3.982),(1.72,.102,.024),p["opal"])
    # Reusable containers staged on dollies, not in a customer aisle. Wheels
    # and brake handles sit inside the receiving space behind the service door.
    for idx,(x,y) in enumerate(((-53.9,-68.5),(-49.4,-70.3),(-46.3,-68.9),(-55.5,-72.0))):
        hall.box((x,y,.19),(.95,.68,.082),p["upright"])
        for sx in (-1,1):
            for sy in (-1,1):
                yy=y+sy*.244; xx=x+sx*.37
                hall.beam((xx,yy-.035,.08),(xx,yy+.035,.08),.079,p["black"],14)
        for k in range(1+idx%3):
            crate(hall,p,x,y,.232+k*.28,.86,.58,.27)
        for sy in (-1,1):
            hall.beam((x-.445,y+sy*.264,.20),(x-.455,y+sy*.264,.94),.021,p["steel"])
        hall.beam((x-.455,y-.264,.94),(x-.455,y+.264,.94),.023,p["steel"])
    hall.finish("Market hall / public-aisle lights, wet-stall drains and delivery dollies")


def floor_and_stair(p):
    b=Batch()
    # Quarry-tile field and pale thresholds read continuously from the street.
    for j in range(15):
        w=39.22/15
        b.box((-19.84,-106.59+(j+.5)*w,-.065),(85.68,w,.16),p["cinder"])
    for yy in (-104.9,-97.1,-90.1,-82.1,-75.1):
        b.box((-27.99,yy,.021),(68.0,.083,.012),p["stone"])
    for xx in EDGES:
        b.box((xx,-90.1,.023),(.059,29.58,.014),p["grout"])
    for j in range(24):
        w=40.20/24
        b.box((-24.6,-107.3+(j+.5)*w,.023),(4.37,w,.012),p["stone"])
    for i in range(24):
        b.box((-24.6,-106.2+i*1.67,.031),(4.38,.031,.011),p["grout"])
    # Enclosed scissor stair in the east annex, landings face toward the hall.
    # Its double flights rise through matching cut-outs in both upper floors.
    for base,first_floor in ((.024,4.78),(4.78,8.50)):
        n=13 if base<1 else 10
        dh=(first_floor-base)/(2*n)
        y0=-82.35
        for step in range(n):
            risetop=base+(step+1)*dh
            yy=y0+.27*step
            b.box((17.29,yy,risetop-.077),(1.42,.277,.154),p["stone"])
            b.box((17.29,yy-.124,risetop+.002),(1.38,.023,.008),p["green"])
            zz=base+n*dh+(step+1)*dh
            yy=y0+.27*(n-1-step)
            b.box((18.91,yy,zz-.077),(1.43,.277,.154),p["stone"])
        yt=y0+.27*n
        b.box((18.1,yt+.60,base+n*dh-.082),(3.09,1.50,.164),p["stone"])
        for x in (16.60,17.99):
            b.beam((x,y0-.08,base+1.04),(x,yt,base+n*dh+1.0),.026,p["copper"])
            for j in range(0,n,3):
                yy=y0+j*.27; zz=base+(j+1)*dh
                b.beam((x,yy,zz),(x,yy,zz+.98),.023,p["deep"])
        b.beam((19.60,yt,base+n*dh+.98),(19.60,y0-.08,first_floor+.98),.029,p["copper"])
    # The ground-floor dining room occupies the east wall, keeping the passage clear.
    for x,y in ((9,-99),(13.3,-99),(17.8,-99),(9.5,-73.0),(13.4,-73.0),(19.0,-71.2)):
        b.beam((x,y,.02),(x,y,.74),.081,p["upright"],12)
        b.beam((x,y,.74),(x,y,.79),.56,p["wood"],32)
        for a in (-.90,.90):
            b.beam((x+a,y,.035),(x+a,y,.436),.062,p["upright"],10)
            b.beam((x+a,y,.438),(x+a,y,.467),.22,p["wood"],20)
    b.finish("Market hall / non-slip floor, stair and dining-room fittings")


def practicals(p):
    import bpy
    from river_ward.common import basis, point, section
    b=Batch()
    # The suspended spine shares power with the old upper-gallery services;
    # the downward pendant and its upper bounced light are metered separately.
    for y in (-96,-82):
        b.beam((-61,y,4.40),(5.7,y,4.40),.055,p["upright"],10)
    for i,x in enumerate(BAYS):
        for yy,fixture,power in ((-102.56,2.688,.000060),(-86.4,2.72,.000075),(-93.1,5.28,.00044)):
            if yy != -93.1 and i==5:continue
            if yy==-93.1:
                b.beam((x,yy,5.67),(x,yy,crown(yy)-.27),.029,p["deep"])
                # Spun brass shade, opal lower dish, ventilated ceramic crown.
                rings=[(.14,5.79),(.15,5.70),(.24,5.64),(.45,5.56),(.60,5.45),(.69,5.34),(.685,5.29)]
                points=[(x+r*cos(k*2*pi/24),yy+r*sin(k*2*pi/24),z) for r,z in rings for k in range(24)]
                loops=[(24*j+k,24*j+(k+1)%24,24*j+(k+1)%24+24,24*j+k+24)
                      for j in range(len(rings)-1) for k in range(24)]
                b.solid(points,loops,p["copper"])
                b.beam((x,yy,5.29),(x,yy,5.32),.652,p["opal"],28)
            light=bpy.data.lights.new("Exchange / working light","AREA")
            light.shape='RECTANGLE';light.size=.0027 if yy!=-93.1 else .00120
            light.size_y=.00023 if yy!=-93.1 else .00120
            light.energy=power;light.color=(1,.799,.546) if yy!=-93.1 else (1,.909,.749)
            ob=bpy.data.objects.new(light.name,light);section().objects.link(ob)
            ob.rotation_euler=basis(x,yy,fixture).to_quaternion().to_euler()
            ob.location=point(x,yy,fixture-.025)
            ob.visible_volume_scatter=False
        if i%2:
            d=bpy.data.lights.new("Exchange / indirect gallery light","AREA")
            d.energy=.00046;d.shape="RECTANGLE";d.size=.0052;d.size_y=.0025;d.color=(1,.875,.686)
            o=bpy.data.objects.new(d.name,d);section().objects.link(o)
            o.location=point(x,-92.8,5.92)
            o.rotation_euler=(point(x,-92.8,9)-o.location).to_track_quat('-Z','Y').to_euler()
            o.visible_volume_scatter=False
    # Mid-aisle wayfinding hangs from the roof trusses. Two directions are
    # lettered, so visitors entering from either gate can find the wet market.
    for xx,yy,txt,small in ((-11.7,-89.4,"蔬 果 市 场","FARMER'S HALL"),
                             (-39.1,-89.4,"粮 食 交 易 厅","PRODUCE EXCHANGE")):
        for nx in (-1,1):
            sign(b,p,"trading floor directory",txt,xx+nx*.065,yy,4.24,4.16,.94,(nx,0,0),
                 color="brick",letter=.52)
            label("Market / room title",small,(xx+nx*.14,yy,3.94),.285,(nx,0,0),p["ink"])
        for off in (-1.73,1.73):
            b.beam((xx,yy+off,4.7),(xx,yy+off,5.28),.014,p["copper"])
    # The long rear wall is shared by produce grading and cold storage.
    # Observation windows, running tilework and kickplates give the doors depth.
    for xx in (-59.1,-51.1,-43.5,-38.3,-33.6,-16.2,-7.9,.90):
        b.box((xx,-74.72,2.15),(3.57,.17,1.65),p["upright"])
        for j in range(4):
            b.box((xx+(j-1.5)*.85,-74.82,2.17),(.784,.047,1.46),p["glass"])
            b.box((xx+(j-1.5)*.85,-74.85,2.57),(.781,.055,.050),p["steel"])
        b.box((xx,-74.83,1.31),(3.68,.30,.083),p["stone"])
        for dy in (0,.093):
            b.box((xx,-74.69,.93+dy),(4.83,.067,.054),p["green"])
    b.finish("Market hall / gallery pendants, public directions and cold-store fittings")


def build():
    from river_ward.residents import populate
    p=finishes()
    floor_and_stair(p)
    arc_roof(p)
    lower_sheds(p)
    annex(p)
    trading_floor(p)
    practicals(p)
    populate()
