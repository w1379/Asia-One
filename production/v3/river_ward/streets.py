"""The connected street bed, pedestrian lane and the two retained avenue tie-ins."""
import math
import random

import bpy
from mathutils import Matrix

from river_ward.common import Batch, basis, label, mat, near, point, section, survey_matrix
from mathutils import Vector


# Centre lines and half carriageway widths. Outer two streets serve back-of-house.
XS=((-158,3.2),(-72,3.5),(40,6),(152,3.6))
YS=((-190,3.3),(-116,4),(-52,7.3),(5,3.1))


def paving():
    m=mat('Flamed silver-grey courses',(.32,.315,.282),.78)
    nt=m.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tile=nt.nodes.new('ShaderNodeTexBrick')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],tile.inputs['Vector'])
    for k,v in [('Scale',1.0),('Brick Width',1.04),('Row Height',.53),('Mortar Size',.006),
                ('Mortar Smooth',.7),('Color1',(.222,.224,.201,1)),('Color2',(.38,.369,.332,1)),
                ('Mortar',(.124,.120,.109,1))]:
        tile.inputs[k].default_value=v
    nt.links.new(tile.outputs['Color'],bs.inputs['Base Color'])
    return m


def tess(b,x0,x1,y0,y1,z,m):
    # Tiling in the arc direction limits chord error to less than a millimetre.
    n=max(1,math.ceil((y1-y0)/5))
    for j in range(n):
        a=y0+(y1-y0)*j/n
        c=y0+(y1-y0)*(j+1)/n
        b.face(((x0,a,z),(x1,a,z),(x1,c,z),(x0,c,z)),m)


def sidewalk(b,left,right,low,high,surface,kerb,shared,receiving=False):
    # Grid stations include kerb ramps on both legs of every corner. Offsetting
    # the four corner vertices clips the vehicle swept path without blocking a ramp.
    def axis(lo,hi):
        return sorted({lo,lo+.75,lo+2.0,lo+2.65,lo+5.7,lo+6.5,
                       hi,hi-.75,hi-2,hi-2.65,hi-5.7,hi-6.5,
                       *[lo+7+i*4 for i in range(int((hi-lo-14)/4)+1)]})
    def corner(x,y):
        dx,dy=min(x-left,right-x),min(y-low,high-y)
        # A pair of shallow pram ramps match the stripe landings.
        r=max(0,min(1,(dx-1.7)/.95,(6.65-dx)/.95)) * max(0,1-dy/1.9)
        r=max(r,max(0,min(1,(dy-1.7)/.95,(6.65-dy)/.95))*max(0,1-dx/1.9))
        for edge in shared:
            r=max(r,max(0,1-abs(y-edge)/1.8))
        h=-.134*r
        if receiving:
            # Inset the delivery lay-by into the footway beside the hall's receiving doors.
            bay=max(0,min(1,(x+61)/3,(-39-x)/3))
            deep=max(0,1-(high-y)/5.7)
            y-=2.53*bay*deep
            if -55.6<x<-47.4:
                h=min(h,-.134*deep*max(0,min(1,(x+55.6)/1.4,(-47.4-x)/1.4)))
        if dx<1.1 and dy<1.1:
            x+=(1 if x<left+2 else -1)*.65*(1-dx/1.1)*(1-dy/1.1)
            y+=(1 if y<low+2 else -1)*.65*(1-dx/1.1)*(1-dy/1.1)
        return x,y,h
    xx,yy=axis(left,right),axis(low,high)
    if receiving:
        xx=sorted(set(xx)|{-61.,-58.,-55.6,-54.2,-48.8,-47.4,-42.,-39.})
    for a,c in zip(xx,xx[1:]):
        for d,e in zip(yy,yy[1:]):
            b.face([corner(a,d),corner(c,d),corner(c,e),corner(a,e)],surface)
    for edge in ([corner(x,low) for x in xx],[corner(right,y) for y in yy],
                 [corner(x,high) for x in reversed(xx)],[corner(left,y) for y in reversed(yy)]):
        for p,q in zip(edge,edge[1:]):
            b.face(((p[0],p[1],-.30),(q[0],q[1],-.30),q,p),kerb)


def transition(b,sign,stone,road,grass):
    # Match the alignment, width and elevation of the surviving reservoir road.
    start=(-161.2 if sign<0 else 155.6)
    for j in range(16):
        ends=[]
        for k in (j,j+1):
            t=k/16
            x=start+sign*t*56
            curve=t*t*(3-2*t)
            y=-52+(near(x)-60)*curve
            w=7.3+(7.75-7.3)*curve
            h=-.14+(-2.17+.14)*curve
            ends.append((x,y,w,h))
        for key,material in [('road',road),('left',stone),('right',stone),
                             ('garden1',grass),('garden2',grass)]:
            def band(data):
                x,y,w,h=data
                a,c,z0,z1={'road':(-w,w,h,h),'left':(-w-2,-w,h+.07,h+.07),
                        'right':(w,w+2,h+.07,h+.07),'garden1':(-w-8,-w-2,-3.27,h+.07),
                        'garden2':(w+2,w+8,h+.07,-3.27)}[key]
                return (x,y+a,z0),(x,y+c,z1)
            p,q=band(ends[0]);r,s=band(ends[1])
            pts=(p,r,s,q)
            b.face(pts if sign>0 else pts[::-1],material)


def perimeter(b,stone,curb,soil):
    """Outer pavements and graded edges round the business district's service streets."""
    meadow=next((m for m in bpy.data.materials if m.name.startswith('City / Grass') and 'meadow' in m.name.lower()),soil)
    for edge,sign,parkedge in ((-161.2,-1,-158.),(155.6,1,153.)):
        outer=edge+sign*2.72
        # The sidewalk is ramped where the market street crosses the service lane.
        rows=sorted(set([-193.3,12.,-62.,-42.,-120.,-112.]+[float(y) for y in range(-193,12)]))
        def elevation(y):
            return -.141*max(max(0,min(1,(3.2-abs(y-center))/1.6)) for center in (-190,-116,5,-62,-42))
        for y,Y in zip(rows,rows[1:]):
            if y>=-62 and Y<=-42:
                continue
            h,H=elevation(y),elevation(Y)
            b.face([(edge,y,-.144),(edge,Y,-.144),(edge,Y,H),(edge,y,h)],curb)
            poly=[(edge,y,h),(outer,y,h),(outer,Y,H),(edge,Y,H)]
            b.face(poly if sign>0 else poly[::-1],stone)
            # At the park junction, carry the civic lawn's 36m fan through the
            # corner. Away from the waterfront the earthwork is a narrower berm.
            def verge(yy,hh,t):
                blend=max(0,min(1,(yy+7)/19))
                width=12.4+(36-abs(outer-parkedge)-12.4)*blend
                xx=outer+sign*width*t
                u=t*t*(3-2*t)
                zp=(1-u)*hh+u*(-3.325)
                return (xx,yy,zp)
            for k in range(5):
                t,u=k/5,(k+1)/5
                poly=[verge(y,h,t),verge(y,h,u),verge(Y,H,u),verge(Y,H,t)]
                b.face(poly if sign>0 else poly[::-1],meadow if k>1 else soil)
    tess(b,-164,158.35,-196.0,-193.3,0,stone)
    for x in range(-164,159,4):
        for i in range(5):
            t,u=i/5,(i+1)/5
            def pt(a,f):
                return a,-196-13.8*f,-3.325*(f*f*(3-2*f))
            b.face((pt(x,t),pt(x,u),pt(x+4,u),pt(x+4,t)),meadow if i>1 else soil)


def verge_trees(grade_object):
    """Continue the botanical palette already growing further along Luyin's bank."""
    trunk=next(o.data for o in bpy.data.objects if o.name.startswith('Wild syringa /') and o.type=='MESH')
    inv=grade_object.matrix_world.inverted()
    rng=random.Random(12155)
    for x,y,height in ((-169,-21,7.8),(-172,-76,8.6),(-170,-108,8.0),(-169,-166,7.6),
                       (-125,-203,7.2),(-81,-202,7.9),(27,-202,8.1),(62,-203,6.8),(134,-204,7.5),
                       (165,-130,7.4),(164,-89,8.1),(165,-24,7.3),(164,-14,6.6)):
        def grounded(xx,yy):
            start=point(xx,yy,2)
            dr=-(basis(xx,yy,2).to_3x3() @ Vector((0,0,1)))
            ok,v,_,_=grade_object.ray_cast(inv@start,(inv.to_3x3()@dr).normalized())
            if not ok:
                return None
            wp=grade_object.matrix_world@v
            return 2+(wp-start).dot(-dr)*1000
        z=grounded(x,y)
        if z is None:
            continue
        ob=bpy.data.objects.new('Perimeter planting / wild syringa',trunk)
        section().objects.link(ob)
        ob.matrix_world=survey_matrix(x,y,z-.09,rng.random()*math.tau) @ Matrix.Scale(height/4.56,4)

def build():
    asp=mat('Mastic carriageway with fine aggregate',(.068,.075,.075),.81,grain=.047)
    stone=paving()
    curb=mat('Bush-hammered granite kerb',(.34,.341,.302),.77,grain=.032)
    soil=mat('Embankment grass and mineral soil',(.134,.182,.086),.88,grain=.19)
    iron=mat('Drainage / ductile iron',(.064,.071,.065),.58,.49)
    pale=mat('Worn ivory road enamel',(.64,.629,.53),.78,grain=.033)
    yellow=mat('Warm mineral pigment',(.52,.315,.083),.68,grain=.035)
    brass=mat('Route brass',(.41,.272,.13),.44,.63)
    sett=mat('Market lane / kiln slate',(.24,.196,.153),.81,grain=.032)
    trim=mat('Market lane / pewter granite',(.235,.23,.201),.78,grain=.038)
    b=Batch()
    tess(b,-161.2,155.6,-193.3,12,-.14,asp)
    for (x,hx),(X,hX) in zip(XS,XS[1:]):
        for (y,hy),(Y,hY) in zip(YS,YS[1:]):
            l,r,d,u=x+hx,X-hX,y+hy,Y-hY
            shared=[edge for center,edge in [(y,d),(Y,u)] if center==-116]
            sidewalk(b,l,r,d,u,stone,curb,shared,receiving=(x==-72 and Y==-52))
            # The front walk wraps around the entire bridge-head block.
        tess(b,x+hx,X-hX,8.1,12,0,stone)
    for x,h in XS:
        if x==40:
            for side in (-1,1):
                tess(b,x+side*h-(4 if side<0 else 0),x+side*h+(4 if side>0 else 0),
                     9,12,0,stone)
    transition(b,-1,stone,asp,soil)
    transition(b,1,stone,asp,soil)
    perimeter(b,stone,curb,soil)
    streetbed=b.finish('Street works / connected street bed and nine raised blocks')
    verge_trees(streetbed)
    b=Batch()
    rng=random.Random(2516)
    # Individually coursed warm granite and salvaged steel cartway in the market street.
    slate=[sett]+[mat('Fired setts '+str(i),c,.80,grain=.055) for i,c in enumerate(
        ((.309,.246,.184),(.252,.209,.165),(.29,.251,.20),(.276,.228,.177)))]
    for (x,h),(X,H) in zip(XS,XS[1:]):
        for row in range(20):
            y=-120+row*.4
            lo=x+h
            while lo<X-H-.06:
                w=min(X-H-lo,rng.choice((.64,.82,.99,1.16)) if lo>x+h else (.44+.16*(row%3)))
                b.face([(lo,y,-.129),(lo+w-.009,y,-.129),(lo+w-.009,y+.392,-.129),(lo,y+.392,-.129)],rng.choice(slate))
                lo+=w
        for offset in (-2.85,2.85):
            b.box(((x+h+X-H)/2,-116+offset,-.125),(X-H-x-h,.09,.014),brass)
    for x,h in XS[1:3]:
        for y,half in [(-52,7.3),(5,3.1),(-116,4)]:
            for s in (-1,1):
                for j in range(math.floor((h*2-.6)/.85)):
                    xx=x-h+.38+.85*j
                    b.box((xx,y+s*(half+4.15),-.1384),(.44,3.0,.0015),pale)
                for j in range(math.floor((half*2-.5)/.87)):
                    yy=y-half+.35+.87*j
                    b.box((x+s*(h+4.15),yy,-.1384),(3.0,.44,.0015),pale)
                # Tactile pavers are behind the sloping kerb, on both sides.
                for t in (-1,1):
                    for a in range(6):
                        for k in range(2):
                            px=x+t*(h+2.75+a*.49)
                            py=y+s*(half+1.55+.25*k)
                            b.box((px,py,-.011),(.47,.225,.022),yellow)
                            for di in (-.14,0,.14):
                                for dj in (-.058,.058):
                                    b.beam((px+di,py+dj,0),(px+di,py+dj,.004),.016,yellow,8)
    for x in range(-154,152,7):
        if any(abs(x-c)<w+9 for c,w in XS): continue
        for y in (-52.18,-51.82):
            b.box((x,y,-.1384),(6.89,.105,.0015),yellow)
        for y in (-55.55,-48.45):
            b.box((x,y,-.1384),(2.96,.106,.0015),pale)
    for x,h in XS[1:3]:
        for s in (-1,1):
            b.box((x+s*(h+7.55),-52+s*3.74,-.1384),(.29,6.75,.0015),pale)
    for y in range(-184,12,6):
        if any(abs(y-c)<w+7 for c,w in YS): continue
        b.box((40,y,-.1384),(.13,2.7,.0015),yellow)
    for x in range(-148,146,9):
        if any(abs(x-c)<w+6 for c,w in XS): continue
        for side in (-1,1):
            y=-52+side*7.12
            b.box((x,y,-.127),(.78,.245,.015),iron)
            for j in range(12):
                b.box((x-.36+j*.065,y,-.115),(.018,.224,.009),trim)
    b.finish('Street works / market setts, road markings, gratings and accessible crossings')
    furniture()


def furniture():
    b=Batch()
    metal=mat('Oiled graphite steel',(.087,.106,.101),.39,.59)
    alloy=mat('Satin metal edge',(.41,.414,.362),.34,.71)
    face=mat('Opal luminaire',(.94,.775,.504),.26,.12,emission=2.2)
    dark=mat('Bronze green street plates',(.029,.115,.099),.36,.56)
    pale=mat('Ivory enamel lettering',(.90,.846,.68),.48,emission=.12)
    wood=mat('Thermally aged oak',(.315,.186,.099),.58,grain=.053)
    for i,x in enumerate((-140,-112,-87,-47,-19,8,62,91,125)):
        for side in (-1,1):
            y=-52+side*8.65
            b.beam((x,y,0),(x,y,.34),.150,alloy,14)
            b.beam((x,y,.34),(x,y,6.5),.091,metal,14)
            b.beam((x,y,6.28),(x,y-side*1.42,6.69),.054,metal)
            b.box((x,y-side*1.53,6.65),(.32,.88,.105),metal)
            b.box((x,y-side*1.53,6.583),(.23,.73,.035),face)
    # Across street names can be read from both approaches.
    for x in (-72,40):
        for side in (-1,1):
            xx=x+side*(8.14 if x==40 else 5.1)
            yy=-52+side*8.44
            b.beam((xx,yy,-.04),(xx,yy,4.75),.073,metal,12)
            for z,zh,en,axis in ((4.32,'汇业大道','HUIYE AVENUE',0),
                                   (3.73,'桥港路' if x==40 else '公所街','QIAOGANG RD' if x==40 else 'EXCHANGE ST',1)):
                tx,ty=(xx+side*1.07,yy) if axis==0 else (xx,yy+side*1.07)
                b.box((tx,ty,z),(2.04 if axis==0 else .09,.09 if axis==0 else 2.04,.53),dark)
                b.beam((xx,yy,z),(tx,ty,z),.029,metal)
                for s in (-1,1):
                    normal=((0,s,0) if axis==0 else (s,0,0))
                    dx,dy=normal[:2]
                    at=(tx+dx*.050,ty+dy*.050)
                    label('Enamel / '+zh,zh,(*at,z+.07),.70,normal,pale)
                    label('Enamel / '+en,en,(*at,z-.128),.244,normal,pale)
            # Hooded signal lenses orient toward each stream. The through avenue has green.
            for axis,live in ((0,2),(1,0)):
                dx,dy=((side,0) if axis==0 else (0,-side))
                cx,cy=xx+dx*.19,yy+dy*.19
                b.box((cx,cy,3.12),(.27,.27,.86),metal)
                for j,col in enumerate(((.88,.064,.025),(.92,.46,.053),(.055,.71,.325))):
                    rgb=col if j==live else tuple(v*.12 for v in col)
                    lamp=mat('Traffic lens '+str((j,j==live)),rgb,.24,.11,emission=1.8 if j==live else 0)
                    z=3.40-j*.255
                    b.beam((cx+dx*.13,cy+dy*.13,z),(cx+dx*.16,cy+dy*.16,z),.102,lamp,16)
                    b.box((cx+dx*.19,cy+dy*.19,z+.112),(.23,.23,.027),metal)
    # Low benches and mature trees stay in the furniture strip, leaving a clear shopfront walk.
    originals=[o for o in bpy.data.objects if o.name.startswith('Square / serviceberry ') and o.type=='MESH']
    for i,(x,y) in enumerate([(x,y) for y in (-61.9,-42.1) for x in (-141,-105,-88,-38,-10,16,70,96,132)]
                   +[(x,-121.75) for x in (-125,-88,-44,-13,14,76,104,128)]
                   +[(x,-110) for x in (-95,83,123)]):
        if y==-42.1 and -38<=x<=-10: continue
        b.box((x,y,.013),(2.46,1.53,.033),metal)
        b.box((x,y,.041),(2.32,1.40,.032),mat('Tree trench mulch',(.078,.057,.037),.91,grain=.074))
        for off in (-1,1):
            for j in range(7):
                xx=x+off*(.38+j*.112)
                b.box((xx,y,.073),(.034,1.34,.034),alloy)
        if originals:
            ob=bpy.data.objects.new('Avenue / multi-stem street tree',originals[i%len(originals)].data)
            section().objects.link(ob)
            scale=1.05+(i%4)*.09
            ob.matrix_world=survey_matrix(x,y,.044,i*2.38) @ Matrix.Diagonal((scale,scale,scale*1.18,1))
        if i%3==0:
            bx=x+2.78
            for dx in (-.74,.74):
                b.box((bx+dx,y,.24),(.13,.44,.45),metal)
            for j in range(5):
                b.box((bx,y-.22+j*.108,.475),(2.08,.092,.065),wood)
    b.finish('Municipal fittings / avenue lanterns, signals, seats and tree trenches')
    from river_ward.market_street import furniture as market_furniture
    market_furniture()
