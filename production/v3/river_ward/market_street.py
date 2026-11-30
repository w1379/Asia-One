"""The lunch terrace, staffed press kiosk and civic exhibition graphics."""
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from river_ward.common import Batch, ROOT, label, mat, section, survey_matrix


def print_panel(art,center,width,height,normal):
    """A sheet with UVs independent of its placement on a curved street."""
    name='South Bank print / '+art
    m=bpy.data.materials.get(name)
    if not m:
        m=mat('Ink on cotton paper / '+art,(.65,.60,.49),.66)
        m.name=name
        nt=m.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        image=bpy.data.images.load(str(ROOT/'media/v3/river_ward'/(art+'.png')),check_existing=True)
        image.pack()
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.image=image
        nt.links.new(tex.outputs[0],bs.inputs['Base Color'])
    mesh=bpy.data.meshes.new('Paper / '+art)
    mesh.from_pydata([(-width/2,-height/2,0),(width/2,-height/2,0),
                      (width/2,height/2,0),(-width/2,height/2,0)],[],[(0,1,2,3)])
    uv=mesh.uv_layers.new()
    for slot,pos in zip(uv.uv,((0,0),(1,0),(1,1),(0,1))):
        slot.vector=pos
    mesh.materials.append(m)
    ob=bpy.data.objects.new('Printed matter / '+art,mesh)
    section().objects.link(ob)
    n=Vector(normal).normalized()
    r=Vector((0,0,1)).cross(n).normalized()
    ob.matrix_world=survey_matrix(*center)@Matrix((r,n.cross(r),n)).transposed().to_4x4()


def furniture():
    p={k:mat('Street trade / '+k,c,r,m) for k,c,r,m in [
        ('sill',(.39,.367,.298),.72,.13),('press green',(.035,.129,.098),.40,.39),
        ('brass',(.487,.306,.140),.32,.67),('dark',(.049,.054,.050),.50,.39),
        ('ivory',(.79,.741,.61),.60,.05),('oak',(.42,.264,.123),.59,.06),
        ('tile',(.39,.135,.068),.36,.24),('linen',(.82,.73,.49),.84,.02),
        ('oxblood',(.41,.080,.043),.65,.02)]}
    green=p['press green']
    b=Batch()
    x,y=-45.9,-118.8
    # A postwar news kiosk with a folding counter and a sheltered side rack.
    for h,w,d,size,m in [(-.09,4.64,1.98,.075,p['sill']),(-.023,4.42,1.87,.08,p['dark']),
                         (2.64,4.69,2.06,.22,green),
                         (2.783,4.85,2.21,.095,p['brass']),(2.854,4.63,2.10,.09,green)]:
        b.box((x,y,h),(w,d,size),m)
    # Raised-panel joinery and moisture-resistant bronze thresholds.
    b.box((x,y+.899,.426),(4.40,.056,.82),green)
    b.box((x-.53,y-.899,.426),(3.34,.056,.82),green)
    for dx in (-2.17,2.17):
        b.box((x+dx,y,.426),(.058,1.82,.82),green)
    for side in (-1,1):
        mid=x if side==1 else x-.53
        span=4.4 if side==1 else 3.34
        for h in (.05,.66,.79):
            b.box((mid,y+side*.949,h),(span,.052,.060),p['brass'])
        for j in range(9):
            if side==-1 and j>=7:
                continue
            b.box((x-2.03+j*.51,y+side*.957,.40),(.037,.043,.54),p['brass'])
        for dx in (-2.13,1.21,2.13):
            b.box((x+dx,y+side*.891,1.71),(.104,.105,1.91),green)
    for dx in (-2.15,2.15):
        b.box((x+dx,y,1.72),(.106,1.76,1.86),green)
    b.box((x-.53,y-.89,1.71),(3.34,.075,1.80),p['oak'])
    b.box((x-.42,y+.95,.877),(3.53,.57,.092),p['oak'])
    for j in range(11):
        b.box((x-1.95+j*.309,y-.81,1.64),(.061,.09,1.69),p['brass'])
    # Goods sit on the shelves, with prices and two current cover designs facing out.
    for k in range(2):
        z=1.24+k*.62
        b.box((x-.44,y-.61,z-.29),(3.13,.41,.063),p['brass'])
        for j in range(6):
            xx=x-1.77+j*.52
            b.box((xx,y-.55,z),(.39,.18,.52),p['ivory'])
            print_panel('evening-post' if (j+k)%3 else 'exchange',
                        (xx,y-.449,z),.35,.48,(0,1,0))
    # The end bay carries the large exhibition bill to visitors approaching from the west.
    b.box((x-2.227,y,1.585),(.066,1.108,1.65),p['brass'])
    print_panel('exchange',(x-2.265,y,1.585),1.01,1.53,(-1,0,0))
    print_panel('evening-post',(x+2.212,y,1.64),.88,1.33,(1,0,0))
    label('Press kiosk / masthead','绿 荫 报 刊',(x,y+1.04,2.638),.54,(0,1,0),p['ivory'])
    for dx in (-1.76,1.00):
        b.beam((x+dx,y+.86,1.85),(x+dx,y+1.48,2.29),.025,p['brass'])
    b.face([(x-2.17,y+.90,2.58),(x+1.39,y+.90,2.58),(x+1.39,y+1.61,2.27),
            (x-2.17,y+1.61,2.27)],p['linen'])
    for j in range(12):
        xj=x-2.17+j*.2967
        if j%2:
            b.face([(xj,y+.9,2.585),(xj+.296,y+.9,2.585),(xj+.296,y+1.61,2.273),
                    (xj,y+1.61,2.273)],p['oxblood'])
        b.box((xj+.148,y+1.61,2.223),(.295,.018,.095),p['oxblood'] if j%2 else p['linen'])
    b.finish('市集里 / Press kiosk with shelves, brass rails and striped canopy')
    b=Batch()
    for i,xx in enumerate((-34,-29,-13,-8)):
        yy=-118.5
        b.beam((xx,yy,-.128),(xx,yy,-.067),.311,p['dark'],24)
        b.beam((xx,yy,-.078),(xx,yy,.58),.059,p['brass'],12)
        b.beam((xx,yy,.55),(xx,yy,.615),.544,p['tile'],32)
        for side in (-1,1):
            cx=xx+.91*side
            for a in (-1,1):
                for c in (-1,1):
                    b.beam((cx+a*.235,yy+c*.213,-.129),(cx+a*.16,yy+c*.17,.308),.021,green,8)
            b.beam((cx,yy,.288),(cx,yy,.330),.235,p['oak'],24)
            for c in (-1,1):
                b.beam((cx+side*.158,yy+c*.167,.296),(cx+side*.234,yy+c*.191,.675),.020,green)
            b.box((cx+side*.231,yy,.626),(.052,.398,.099),p['oak'])
        if i in (0,3):
            # A half-open canvas sunshade fastened over the table, eight separate gores.
            b.beam((xx,yy,.592),(xx,yy,2.515),.026,p['brass'],10)
            for j in range(8):
                a,c=math.tau*j/8,math.tau*(j+1)/8
                pt=lambda ang,r,h:(xx+r*math.cos(ang),yy+r*math.sin(ang),h)
                tip=(xx,yy,2.57)
                e,f=pt(a,1.28,2.16),pt(c,1.28,2.16)
                peak=pt((a+c)/2,.65,2.43)
                canvas=p['linen'] if j%2 else p['oxblood']
                b.face((tip,e,peak),canvas)
                b.face((e,f,peak),canvas)
                b.face((f,tip,peak),canvas)
                b.face((e,f,(f[0],f[1],2.053),(e[0],e[1],2.053)),canvas)
                b.beam((xx,yy,2.48),e,.013,p['brass'])
        # Coffee cups, a folded bill and a small carafe.
        for delta in (-.28,.26):
            b.beam((xx+delta,yy+.12,.614),(xx+delta,yy+.12,.626),.092,p['ivory'],18)
            b.beam((xx+delta,yy+.12,.626),(xx+delta,yy+.12,.716),.053,p['ivory'],16)
            b.beam((xx+delta,yy+.12,.716),(xx+delta,yy+.12,.717),.045,p['dark'],16)
        b.box((xx+.1,yy-.22,.619),(.13,.176,.01),p['ivory'])
    for center in (-31.5,-10.5):
        for xj in (-3.99,3.99):
            x=center+xj
            yy=-120.49
            b.box((x,yy,.22),(.90,.63,.68),green)
            b.box((x,yy,.575),(.95,.67,.058),p['brass'])
            b.box((x,yy,.606),(.81,.52,.025),p['dark'])
            for j in range(47):
                t=j*2.399
                dx,dy=.32*math.cos(t)*(j%6+1)/6,.23*math.sin(t)*(j%5+1)/5
                a=(x+dx*.66,yy+dy*.66,.614)
                e=(x+dx*1.44,yy+dy*1.42,.78+(j%7)*.046)
                b.face((a,(x+dx-.03,yy+dy,.75),e,(x+dx+.028,yy+dy,.769)),green)
    b.finish('市集里 / Trading-floor lunch terrace, café tables and canvas parasols')
    print_panel('circular',(-27.67,-41.19,1.64),.93,1.39,(0,-1,0))
    # Small paired cotton banners advertise one exhibition along its actual approach.
    for xx in (-90,-49,-17,11,93):
        for yy in ((-42.60,) if xx in (-49,-17) else (-61.28,)):
            b=Batch()
            b.beam((xx,yy,0),(xx,yy,5.05),.073,green,12)
            side=-1
            for h in (2.82,4.85):
                b.beam((xx,yy,h),(xx,yy+side*1.32,h),.036,p['brass'])
            b.box((xx,yy+side*.685,3.835),(.040,1.19,1.95),p['linen'])
            for n in (-1,1):
                print_panel('exchange',(xx+n*.023,yy+side*.685,3.835),1.16,1.90,(n,0,0))
            b.finish('汇业大道 / Archive exhibition banner')
