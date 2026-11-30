"""Working masonry quays below the North Bund walk, with living shore between."""
from bisect import bisect_right
from functools import lru_cache
from math import atan2, ceil, cos, floor, hypot, pi, sin, tau
from random import Random

import bmesh
import bpy

from river_ward.common import Batch, HEIGHT, S0, X0, far, label, mat, point, section
from river_ward.waterfront import palette
from river_ward.water_surface import WATER_OBJECT


REACHES=((-308,-156),(-112,-92),(-32,23),(55,82),(143,320))
FERRY=(-264,-228)
TREAD=.455
RISERS=11
LOW=-3.15
FACE=-.70


def dry_bank(x):
    return any(lo<x<hi for lo,hi in REACHES)


def clear_superseded_slope():
    # Retain the old bolstered path, the backshore and all planted islands.
    # Only the marsh sheeting and its reed roots in front of the masonry cut
    # are superseded. A connected stem is removed with its leaves.
    for name in ('North shore / planted shelves at reservoir waterline',
                 'North shore / emergent reeds and flowering sedges'):
        obj=bpy.data.objects[name]
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        def location(v):
            wp=obj.matrix_world@v
            x=(wp.x-X0)*1000
            y=4000*((atan2(wp.z,wp.y)-S0/4+pi)%(2*pi)-pi)
            return x,y-far(x)
        if 'shelves' in name:
            selected=[]
            for f in bm.faces:
                x,d=location(f.calc_center_median())
                if dry_bank(x) and -11.6<d<6.25:
                    selected.append(f)
            bmesh.ops.delete(bm,geom=selected,context='FACES')
        else:
            selected=set()
            for v in bm.verts:
                x,d=location(v.co)
                if dry_bank(x) and -10.7<d<5.94:
                    selected.add(v)
            queue=list(selected)
            while queue:
                v=queue.pop()
                for edge in v.link_edges:
                    other=edge.other_vert(v)
                    if other not in selected:
                        selected.add(other)
                        queue.append(other)
            bmesh.ops.delete(bm,geom=list(selected),context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


def paving_survey():
    obj=next(o for o in bpy.context.scene.objects if o.name.startswith('Luyin / contoured reservoir'))
    inv=obj.matrix_world.inverted()
    def path_hit(x,d):
        y=far(x)+d
        a=inv@point(x,y,1)
        dr=inv@point(x,y,-7)-a
        ok,q,_,idx=obj.ray_cast(a,dr.normalized(),distance=dr.length)
        if not ok or 'granite path' not in obj.data.materials[obj.data.polygons[idx].material_index].name:
            return None
        pos=obj.matrix_world@q
        return 4000-HEIGHT-1000*hypot(pos.y,pos.z)
    @lru_cache(maxsize=8192)
    def survey(x):
        lo,hi=-8.0,5.5
        if path_hit(x,hi) is None:
            raise ValueError(f'North Bund paving boundary missing at {x:.1f} m')
        for _ in range(13):
            mid=(lo+hi)/2
            if path_hit(x,mid) is None:
                lo=mid
            else:
                hi=mid
        return hi-shore_adjustment(x),path_hit(x,hi+.04)
    return survey


@lru_cache(maxsize=1)
def actual_waterline():
    water=bpy.data.objects[WATER_OBJECT]
    peaks={}
    for v in water.data.vertices:
        q=water.matrix_world@v.co
        x=round((q.x-X0)*1000,3)
        y=4000*((atan2(q.z,q.y)-S0/4+pi)%(2*pi)-pi)
        peaks[x]=max(peaks.get(x,-1e8),y)
    stations=sorted(peaks)
    return stations,[peaks[s] for s in stations]


@lru_cache(maxsize=8192)
def shore_adjustment(x):
    # The water mesh retains a 4 m notch at the western intake. Follow the
    # actual surveyed water edge there, with the old granite walk fixed inland.
    coords,bank=actual_waterline()
    i=bisect_right(coords,x)-1
    a,c=coords[i:i+2]
    edge=bank[i]+(bank[i+1]-bank[i])*(x-a)/(c-a)
    return min(-.30,edge-far(x)-.18)-FACE


def pt(x,d,z):
    return x,far(x)+d+shore_adjustment(x),z


def strip(b,a,c,left,right,za,zc,material):
    b.face([pt(a,left,za),pt(c,left,zc),pt(c,right,zc),pt(a,right,za)],material)


def column(b,x,d,z,height,r0,r1,key,n=12):
    # Conical castings give the working bollards a rounded foot and a head
    # that projects over the rope. Their bases bolt to the stone header.
    rings=[[pt(x+radius*cos(2*pi*i/n),d+radius*sin(2*pi*i/n),zz)
            for i in range(n)] for radius,zz in ((r0,z),(r1,z+height))]
    b.solid(rings[0]+rings[1],[tuple(reversed(range(n))),tuple(range(n,2*n)),
             *[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]],key)


def bollard(b,x,d,z,p):
    for h,height,r0,r1 in ((0,.055,.262,.258),(.055,.095,.218,.128),
                           (.15,.206,.126,.131),(.356,.071,.195,.190),(.427,.038,.190,.137)):
        column(b,x,d,z+h,height,r0,r1,p['iron'])
    for s in (-1,1):
        for t in (-1,1):
            column(b,x+s*.146,d+t*.145,z+.05,.036,.027,.027,p['bronze'],6)


def lamp(b,x,z,p):
    offset=FACE-.39
    b.beam(pt(x,FACE+.15,z+.01),pt(x,offset,z+.10),.042,p['bronze'],8)
    b.box(pt(x,offset,z+.072),(.28,.18,.145),p['iron'])
    b.box(pt(x,offset,z-.006),(.18,.13,.024),p['lamp'])
    source=point(*pt(x,offset-.025,z-.035))
    target=point(*pt(x,FACE-.01,z-1.24))
    light=bpy.data.lights.new('North Bund / shaded quay sconce','AREA')
    light.energy,light.shape,light.size=.000089,'DISK',.00021
    light.color=(1,.68,.43)
    ob=bpy.data.objects.new(light.name,light)
    section().objects.link(ob)
    ob.location=source
    ob.rotation_euler=(target-source).to_track_quat('-Z','Y').to_euler()
    ob.visible_volume_scatter=False


def ferry_level(x,high):
    if not FERRY[0]<x<FERRY[1]:
        return high
    run=min(x-FERRY[0],FERRY[1]-x)
    step=min(RISERS,int(run/TREAD)+1)
    return high+(LOW-high)*step/RISERS


def cap_and_ferry(b,lo,hi,p,survey):
    joints={lo,hi,*[lo+i*1.58 for i in range(1,ceil((hi-lo)/1.58))]}
    if lo<FERRY[0]<hi:
        for i in range(RISERS+1):
            joints.update((FERRY[0]+i*TREAD,FERRY[1]-i*TREAD))
    marks=sorted(joints)
    for a,c in zip(marks,marks[1:]):
        mid=(a+c)/2
        de,ha=survey(a)
        df,hc=survey(c)
        za,zc=ferry_level(mid,ha),ferry_level(mid,hc)
        apron=FERRY[0]<mid<FERRY[1]
        # Keep the public surface intact, including its actual surveyed edge.
        # At the ferry the yard drops parallel to the shore within the apron.
        rim_a,rim_c=(de-.22,df-.22) if apron else (de+.012,df+.012)
        b.face((pt(a,FACE-.045,za-.011),pt(c,FACE-.045,zc-.011),
                pt(c,rim_c,zc-.01),pt(a,rim_a,za-.01)),p['cap'])
        strip(b,a+.004,c-.004,FACE-.078,FACE+.45,za+.015,zc+.015,p['lip'])
        b.face((pt(a,FACE-.078,za-.13),pt(c,FACE-.078,zc-.13),
                pt(c,FACE-.078,zc+.015),pt(a,FACE-.078,za+.015)),p['lip'])
        if apron:
            b.face((pt(a,rim_a,za-.06),pt(c,rim_c,zc-.06),
                    pt(c,rim_c,hc-.02),pt(a,rim_a,ha-.02)),p['grey'])
            b.face((pt(a,rim_a,ha-.006),pt(c,rim_c,hc-.006),
                    pt(c,df+.012,hc-.006),pt(a,de+.012,ha-.006)),p['cap'])
            for j in range(3):
                u,v=j/3,(j+1)/3
                ll=FACE+.47
                b.face((pt(a+.005,ll+.012+(rim_a-ll)*u,za-.003),
                        pt(c-.005,ll+.012+(rim_c-ll)*u,zc-.003),
                        pt(c-.005,ll-.010+(rim_c-ll)*v,zc-.003),
                        pt(a+.005,ll-.010+(rim_a-ll)*v,za-.003)),p['tread'])
        if FERRY[0]-.001<=a<=FERRY[1]+.001:
            before=ferry_level(a-.001,ha)
            after=ferry_level(a+.001,ha)
            if abs(before-after)>.06:
                b.face((pt(a,FACE-.078,min(before,after)-.03),pt(a,de-.21,min(before,after)-.03),
                        pt(a,de-.21,max(before,after)),pt(a,FACE-.078,max(before,after))),p['grey'])
    if not lo<FERRY[0]<hi:
        return
    for x in (-257,-247,-236):
        bollard(b,x,FACE+.43,LOW+.012,p)
        # Standing timber wales with rubber nose strips keep hulls clear
        # of the sill; the actual water sits at -4.50 m.
        for dx in (-.28,.28):
            b.box(pt(x+dx,FACE-.14,-4.03),(.20,.24,1.97),p['timber'])
            b.box(pt(x+dx,FACE-.275,-4.04),(.144,.10,1.57),p['iron'])
    for x in (FERRY[0]-.1,FERRY[1]+.1):
        edge,high=survey(x)
        column(b,x,edge-.44,high,.97,.041,.041,p['bronze'],8)
    # A real pontoon-boat landing is at the previous rowing club. This
    # stone berth instead has its own enamel ferry stop and marked height staff.
    x=-229.2
    edge,high=survey(x)
    b.box(pt(x,edge-.41,high+.86),(.085,.084,1.72),p['iron'])
    b.box(pt(x,edge-.41,high+2.02),(1.55,.10,.63),p['blue'])
    label('北埠石阶 / ferry stop','北 埠 渡 口',pt(x,edge-.469,high+2.10),.228,(0,-1,0),p['letter'])
    label('北埠石阶 / small','NORTH LANDING',pt(x,edge-.470,high+1.87),.083,(0,-1,0),p['letter'])


def gauge(b,x,top,p):
    z=-4.55
    b.box(pt(x,FACE-.041,(top+z)/2),(.21,.06,top-z),p['letter'])
    for j in range(int((top-z)*10)):
        width=.15 if j%5==0 else .080
        b.box(pt(x-.10+width*.5,FACE-.08,z+.1*j), (width,.025,.035),p['blue'])


def wall(b,lo,hi,p,survey,rng):
    # Separate the emerged, splash-wet and submerged stone courses. Real
    # staggered block edges pick up grazes from the small shielded lamps.
    for row in range(9):
        bot=-4.91+row*.43
        x=lo
        while x<hi-.008:
            span=rng.uniform(1.15,2.12)*(.68 if x==lo and row%2 else 1)
            end=min(hi,x+span)
            a,c=x+.008,end-.008
            if c<=a:
                break
            mid=(a+c)/2
            _,ground=survey(mid)
            top=min(bot+.414,ferry_level(mid,ground)-.074)
            if top>bot+.012:
                offset=FACE+rng.uniform(.003,.030)
                waterdark=p['wet'] if row<2 else p['splash'] if row==2 else rng.choice(p['stone'])
                b.face((pt(a,offset,bot),pt(c,offset,bot),pt(c,offset,top),pt(a,offset,top)),waterdark)
            x=end
    # An unbroken mortar bed behind the headers closes fine construction gaps.
    for i in range(ceil((hi-lo)/.52)):
        a=lo+i*.52
        c=min(hi,a+.52)
        _,z=survey((a+c)/2)
        top=ferry_level((a+c)/2,z)-.05
        b.face((pt(a,FACE+.05,-5),pt(c,FACE+.05,-5),pt(c,FACE+.05,top),pt(a,FACE+.05,top)),p['mortar'])
    for x in (lo,hi):
        edge,h=survey(x)
        b.face((pt(x,FACE,-4.88),pt(x,edge,-4.88),pt(x,edge,h-.03),pt(x,FACE,h-.03)),p['grey'])


def marsh_bed():
    """Water-level staining and pockets of fine sediment follow measured grade."""
    m=mat('North estuary / tidal shingle, silt and bank turf',(.085,.081,.066),.84)
    nt=m.node_tree
    shader=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    position=nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    def noise(scale,detail):
        n=nt.nodes.new('ShaderNodeTexNoise')
        nt.links.new(position,n.inputs[0])
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        return n.outputs['Fac']
    def arithmetic(op,a,b):
        n=nt.nodes.new('ShaderNodeMath')
        n.operation=op
        for inp,src in zip(n.inputs,(a,b)):
            if isinstance(src,(int,float)):
                inp.default_value=src
            else:
                nt.links.new(src,inp)
        return n.outputs[0]
    attr=nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name='Bund marsh elevation'
    estuary=noise(282,2.8)
    chipped=noise(11700,2.1)
    altitude=arithmetic('ADD',attr.outputs['Fac'],arithmetic('MULTIPLY',estuary,1.16))
    height=arithmetic('MULTIPLY',arithmetic('ADD',altitude,4.03),.312)
    color=nt.nodes.new('ShaderNodeValToRGB')
    cr=color.color_ramp
    for j,(t,rgb) in enumerate(((0,(.037,.042,.039)),(.16,(.049,.048,.042)),
              (.34,(.099,.095,.076)),(.54,(.100,.086,.064)),
              (.72,(.068,.074,.049)),(1,(.098,.097,.064)))):
        e=cr.elements[j] if j<2 else cr.elements.new(t)
        e.position=t
        e.color=(*rgb,1)
    nt.links.new(height,color.inputs['Fac'])
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.54
    nt.links.new(color.outputs['Color'],mix.inputs[1])
    nt.links.new(arithmetic('ADD',.35,arithmetic('MULTIPLY',chipped,1.32)),mix.inputs[2])
    nt.links.new(mix.outputs[0],shader.inputs['Base Color'])
    nt.links.new(arithmetic('MINIMUM',.93,arithmetic('ADD',.43,arithmetic('MULTIPLY',height,.58))),
                 shader.inputs['Roughness'])
    bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.000015
    bump.inputs['Strength'].default_value=.36
    nt.links.new(chipped,bump.inputs['Height'])
    nt.links.new(bump.outputs[0],shader.inputs['Normal'])
    return m


def paint_existing_shelf():
    shore=bpy.data.objects['North shore / planted shelves at reservoir waterline']
    mesh=shore.data
    band=mesh.attributes.new(name='Bund marsh elevation',type='FLOAT',domain='POINT')
    heights=[]
    distances=[]
    for v in mesh.vertices:
        wp=shore.matrix_world@v.co
        x=(wp.x-X0)*1000
        y=4000*((atan2(wp.z,wp.y)-S0/4+pi)%(2*pi)-pi)
        heights.append(4000-HEIGHT-1000*hypot(wp.y,wp.z))
        distances.append(y-far(x))
    band.data.foreach_set('value',heights)
    idx=len(mesh.materials)
    mesh.materials.append(marsh_bed())
    for f in mesh.polygons:
        if all(distances[j]<6.25 for j in f.vertices):
            f.material_index=idx
    mesh.update()
    # This lookup omits the plants, gangway, water surface and backshore.
    inv=shore.matrix_world.inverted()
    def height(x,y):
        a=inv@point(x,y,.5)
        line=inv@point(x,y,-8)-a
        ok,co,_,_=shore.ray_cast(a,line.normalized(),distance=line.length)
        if not ok:
            return None
        q=shore.matrix_world@co
        return 4000-HEIGHT-1000*hypot(q.y,q.z)
    return height


def rubble(b,rng,x,y,z,radius,p):
    rx=radius*rng.uniform(.82,1.24)
    ry=radius*rng.uniform(.57,.89)
    rz=radius*rng.uniform(.35,.78)
    angle=rng.uniform(0,tau)
    cap=[]
    n=rng.randrange(6,10)
    for j in range(n):
        a=(j+rng.uniform(-.20,.20))*tau/n
        k=rng.uniform(.78,1.14)
        dx,dy=rx*k*cos(a),ry*k*sin(a)
        cap.append((dx*cos(angle)-dy*sin(angle),dx*sin(angle)+dy*cos(angle),rng.uniform(-.13,.13)))
    verts=[]
    for scale,lev,dx,dy in ((.82,-.49,-.03,.08),(1.04,.06,0,0),(.66,.65,.12,-.03),(.26,.82,.21,-.07)):
        verts.extend((x+u*scale+rx*dx,y+v*scale+ry*dy,z+rz*(lev+h)) for u,v,h in cap)
    loops=[tuple(range(3*n,4*n))]
    loops.extend((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j) for k in range(3) for j in range(n))
    b.solid(verts,loops,rng.choice(p['damp'] if z<-3.91 else p['shingle']))


def reed_clump(b,rng,x,y,z,wide,tall,p):
    """Fine sulphur-brown seedheads and ribbon leaves lean over the damp sill."""
    for j in range(rng.randrange(12,24)):
        a=rng.uniform(0,tau)
        reach=rng.random()**.5*wide
        u,v=x+cos(a)*reach,y+sin(a)*reach
        h=tall*rng.uniform(.43,1.12)
        bend=h*rng.uniform(.12,.47)
        mid=(u+.29*bend,v-.16*bend,z+h*.58)
        tip=(u+bend,v-.47*bend,z+h)
        if j%3==0:
            b.beam((u,v,z-.16*h),mid,.012,p['stem'],4)
            b.beam(mid,tip,.008,p['stem'],4)
            b.beam(tip,(tip[0]+.09*h,tip[1]-.02*h,tip[2]+.14*h),.025,p['heads'],5)
        for k in range(3):
            ang=a+k*2.05+rng.uniform(-.26,.26)
            length=h*rng.uniform(.41,.92)
            end=(u+cos(ang)*length*.78+.13*bend,v+sin(ang)*length*.78,z+length*.68)
            mx,my=u+cos(ang)*length*.34,v+sin(ang)*length*.34
            w=rng.uniform(.015,.034)
            rise=z+length*.74
            b.face(((u,v,z-.09*h),(mx+w*sin(ang),my-w*cos(ang),rise),end,
                    (mx-w*sin(ang),my+w*cos(ang),rise)),rng.choice(p['leaf']))


def gangway_clear(x,y):
    a,b=(-86,far(-86)+4.5),(-67,far(-67)-24)
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=min(1,max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return hypot(x-a[0]-dx*t,y-a[1]-dy*t)>3.3


def wing(b,p,edge,sign,run,grade,rng):
    """Lower a short swept, coursed wing from the cap into a broken stone toe."""
    edgeheight=paving_survey()(edge)[1]
    def face_point(t):
        x=edge+sign*run*t
        return pt(x,FACE+1.52*t*t-.35*sin(pi*t),0)[:2]
    cells=[]
    for j in range(9):
        t=j/8
        xx,yy=face_point(t)
        terrain=grade(xx,yy-.24)
        if terrain is None:
            terrain=-3.58
        top=max(terrain+.09,terrain+(edgeheight-terrain)*(1-t**.73))
        cells.append((xx,yy,terrain,top))
    for j,(a,c) in enumerate(zip(cells,cells[1:])):
        if not gangway_clear(a[0],a[1]):
            continue
        width=.51-.16*j/8
        for course in range(7):
            h=-4.25+course*.433
            za,zc=min(a[3],h+.414),min(c[3],h+.414)
            if max(za,zc)<=h+.02 or min(h+.42-a[2],h+.42-c[2])<-.04:
                continue
            b.face(((a[0],a[1],min(h,za)),(c[0],c[1],min(h,zc)),
                    (c[0],c[1],zc),(a[0],a[1],za)),rng.choice(p['shingle']))
        b.face(((a[0],a[1]-.025,a[3]),(c[0],c[1]-.025,c[3]),
                (c[0],c[1]+width,c[3]-.025),(a[0],a[1]+width,a[3]-.025)),p['copestone'])
        b.face(((a[0],a[1]+width,a[2]-.15),(c[0],c[1]+width,c[2]-.15),
                (c[0],c[1]+width,c[3]-.025),(a[0],a[1]+width,a[3]-.025)),p['damp'][2])


def finish_margins():
    """Give the protected shore pockets their low-order geology and planting."""
    object_name='North Bund / marsh pockets, rubble revetment and returning stone wings'
    existing=bpy.context.scene.objects.get(object_name)
    if existing:
        return existing
    section('北埠水线 / Working river wall')
    grade=paint_existing_shelf()
    p={
        'damp':[mat('Reservoir margin / wet stone '+str(i),c,.49,grain=.067)
            for i,c in enumerate(((.071,.073,.063),(.094,.087,.068),(.061,.070,.066),(.112,.101,.080)))],
        'shingle':[mat('Reservoir margin / tumbled stone '+str(i),c,.83,grain=.073)
            for i,c in enumerate(((.172,.161,.133),(.204,.194,.159),(.138,.143,.127),(.220,.195,.146),(.151,.146,.129)))],
        'copestone':mat('Reservoir margin / worn wing coping',(.270,.256,.215),.80,grain=.08),
        'leaf':[mat('Reservoir margin / water grass blade '+str(i),c,.84)
            for i,c in enumerate(((.137,.129,.071),(.184,.142,.081),(.176,.162,.093),(.082,.102,.062),(.235,.199,.124)))],
        'stem':mat('Reservoir margin / straw culms',(.220,.183,.103),.82),
        'heads':mat('Reservoir margin / ripened panicle',(.263,.219,.140),.79),
    }
    b=Batch()
    rng=Random(53788)
    boulder_count=grass_count=0
    for lo,hi in ((-156,-112),(-92,-32),(82,143)):
        for edge,sign in ((lo,1),(hi,-1)):
            run=5.2 if edge==-92 else 7.8
            wing(b,p,edge,sign,run,grade,rng)
        # Tumbled rock travels a few metres beyond each returning wing.
        # Smaller pockets of shingle and reed also interrupt the long slope.
        length=hi-lo
        for _ in range(round(length*7.5)):
            xx=rng.uniform(lo+.16,hi-.16)
            d=rng.uniform(-7.,3.11)
            yy=far(xx)+d
            edge_dist=min(xx-lo,hi-xx)
            wave=.43+.39*sin(xx*.36+1.1)+.16*sin(xx*.76)
            if rng.random()>max(1-edge_dist/11,wave):
                continue
            zz=grade(xx,yy)
            if zz is None or zz< -4.63 or zz> -1.75 or not gangway_clear(xx,yy):
                continue
            size=rng.uniform(.18,.60)
            if edge_dist<7 and rng.random()<.38:
                size*=1.83
            rubble(b,rng,xx,yy,zz-.068,size,p)
            boulder_count+=1
        for _ in range(round(length*1.7)):
            xx=rng.uniform(lo+1.4,hi-1.4)
            d=rng.uniform(-4.3,2.13)
            yy=far(xx)+d
            if (sin(xx*.37+.5)+.6*sin(xx*.57+d*.41)<-.20 or
                    min(xx-lo,hi-xx)<4.2 or not gangway_clear(xx,yy)):
                continue
            zz=grade(xx,yy)
            if zz is None or zz< -4.39 or zz> -2.0:
                continue
            reed_clump(b,rng,xx,yy,zz,rng.uniform(.34,.79),rng.uniform(.45,.99),p)
            grass_count+=1
    obj=b.finish(object_name)
    obj['Boulders'],obj['Marsh clumps']=boulder_count,grass_count
    return obj


def build():
    section('北埠水线 / Working river wall')
    actual_waterline.cache_clear()
    shore_adjustment.cache_clear()
    clear_superseded_slope()
    p=palette()
    p.update({
        'stone':[mat('North river wall / quarry variation '+str(i),c,.82,grain=.12) for i,c in enumerate(
                 ((.255,.258,.227),(.294,.287,.244),(.301,.310,.277),
                  (.239,.251,.243),(.345,.337,.274),(.332,.310,.261)))],
        'grey':mat('North river wall / pitched stone',(.224,.230,.211),.83,grain=.08),
        'mortar':mat('North river wall / recessed joints',(.129,.136,.121),.91,grain=.047),
        'wet':mat('North river wall / soaked foot',(.104,.126,.116),.48,grain=.080),
        'splash':mat('North river wall / damp splash course',(.17,.196,.173),.60,grain=.092),
        'cap':mat('North river wall / rough apron slabs',(.336,.332,.294),.79,grain=.08),
        'lip':mat('North river wall / rounded grey-green granite coping',(.38,.389,.342),.71,grain=.085),
        'tread':mat('North river wall / ribbed landing flags',(.305,.323,.304),.79,grain=.054),
        'iron':mat('North river wall / tarred iron',(.043,.052,.053),.52,.37,grain=.075),
        'timber':mat('North river wall / tide-dark timber',(.153,.113,.073),.72,grain=.09),
        'blue':mat('North river wall / navy enamel',(.044,.091,.117),.41,.29),
        'lamp':mat('North river wall / warm shielded lens',(1,.78,.49),.51,emission=1.46),
        'letter':mat('North river wall / enamel numerals',(.742,.74,.624),.57),
    })
    survey=paving_survey()
    result=[]
    rng=Random(31559)
    for i,(lo,hi) in enumerate(REACHES):
        b=Batch()
        cap_and_ferry(b,lo,hi,p,survey)
        wall(b,lo,hi,p,survey,rng)
        for j,x in enumerate(range(lo+6,hi-3,15)):
            if FERRY[0]-2<x<FERRY[1]+2:
                continue
            _,z=survey(x)
            bollard(b,x,FACE+.45,z+.015,p)
            if j%2==0:
                lamp(b,x+1.13,z-.23,p)
        if hi-lo>40:
            gauge(b,hi-3,survey(hi-3)[1]-.31,p)
        obj=b.finish('North Bund waterline / '+('west ferry embankment','rowing club upstream',
                     'western bridge abutment','east landing','eastern merchants quay')[i])
        obj['Naval stone reach x m']=(lo,hi)
        result.append(obj)
    finish_margins()
    print('NORTH BUND QUAYS',len(result),'stone reaches;',sum(b-a for a,b in REACHES),'m along survey x',flush=True)
    return result
