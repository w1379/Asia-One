"""V2 north transfer equipment. Apply to an open V1 master with build().

The gallery is modeled in local metres. The continuous guide and its reaction
frames live in the stationary north bulkhead system, with true camera parallax.
Reference: ESA ISS Cupola / forged frames, handrails, tethers and foot restraints.
"""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Matrix, Vector


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from exterior import MeshBatch

X=Vector((1,0,0))
Y=Vector((0,1,0))
Z=Vector((0,0,1))
TAU=math.tau
LABEL='V2 | North transfer / working hardware'


def group(name,parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def finish(batch,name,collection,parent,bevel=0):
    o=batch.make(name,collection,bevel)
    if bevel:
        o.modifiers[0].segments=3
    o.parent=parent
    return o


def box(b,center,dim,mat):
    b.box(Vector(center),X*dim[0]/2,Y*dim[1]/2,Z*dim[2]/2,mat)


def solid(b,outline,v,mat):
    pts=[Vector(p) for p in outline]
    k=len(pts)
    b.append(pts+[p+Vector(v) for p in pts],
             [tuple(range(k-1,-1,-1)),tuple(range(k,k*2))]+
             [(j,(j+1)%k,k+(j+1)%k,k+j) for j in range(k)],mat)


def turned(b,a,e,radii,mats,sides=24):
    """Turn successive metal, gasket, and washer sections on a common spindle."""
    a,e=Vector(a),Vector(e)
    v=(e-a).normalized()
    ref=Z if abs(v.z)<.9 else Y
    u=v.cross(ref).normalized()
    w=v.cross(u)
    for j,((t,r),(t2,r2)) in enumerate(zip(radii,radii[1:])):
        m=mats[j] if isinstance(mats,(tuple,list)) else mats
        row=[u*math.cos(i*TAU/sides)+w*math.sin(i*TAU/sides) for i in range(sides)]
        p0=a.lerp(e,t)
        p1=a.lerp(e,t2)
        b.append([p0+p*r for p in row]+[p1+p*r2 for p in row],
                 [tuple(range(sides-1,-1,-1)),tuple(range(sides,sides*2))]+
                 [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)],m)


def sleeve(b,a,e,r,m,sides=16):
    turned(b,a,e,[(0,r),(1,r)],m,sides)


def pipe(b,points,r,mat,sides=12):
    for p,q in zip(points,points[1:]):
        sleeve(b,p,q,r,mat,sides)


def strap(b,points,width,side,mat):
    d=Vector(side).normalized()*width/2
    vs=[]
    for p in points:
        vs.extend([Vector(p)-d,Vector(p)+d])
    b.append(vs,[(j,j+1,j+3,j+2) for j in range(0,len(vs)-2,2)],mat)


def coating(name,rgb,metal,rough,grain=0,emission=0):
    m=bpy.data.materials.new('V2 North / '+name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    tr=m.node_tree
    p=next(n for n in tr.nodes if n.type=='BSDF_PRINCIPLED')
    p.location=(420,100)
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    if emission:
        p.inputs['Emission Color'].default_value=(*rgb,1)
        p.inputs['Emission Strength'].default_value=emission
    if grain:
        co=tr.nodes.new('ShaderNodeTexCoord');co.location=(-730,0)
        noise=tr.nodes.new('ShaderNodeTexNoise');noise.location=(-470,180)
        noise.inputs['Scale'].default_value=grain
        noise.inputs['Detail'].default_value=3.7
        tr.links.new(co.outputs['Object'],noise.inputs[0])
        palette=tr.nodes.new('ShaderNodeValToRGB');palette.location=(-170,200)
        palette.color_ramp.elements[0].position=.20
        palette.color_ramp.elements[0].color=(*(v*.67 for v in rgb),1)
        palette.color_ramp.elements[1].position=.79
        palette.color_ramp.elements[1].color=(*(min(v*1.18,1.) for v in rgb),1)
        tr.links.new(noise.outputs[0],palette.inputs[0])
        tr.links.new(palette.outputs[0],p.inputs['Base Color'])
        roughness=tr.nodes.new('ShaderNodeMapRange');roughness.location=(18,-65)
        roughness.inputs['To Min'].default_value=max(.06,rough-.18)
        roughness.inputs['To Max'].default_value=min(.91,rough+.17)
        tr.links.new(noise.outputs[0],roughness.inputs[0])
        tr.links.new(roughness.outputs[0],p.inputs['Roughness'])
        micro=tr.nodes.new('ShaderNodeTexNoise');micro.location=(-470,-85)
        micro.inputs['Scale'].default_value=83
        micro.inputs['Detail'].default_value=2.4
        tr.links.new(co.outputs['Object'],micro.inputs[0])
        bump=tr.nodes.new('ShaderNodeBump');bump.location=(170,-220)
        bump.inputs['Strength'].default_value=.20
        bump.inputs['Distance'].default_value=.0000012
        tr.links.new(micro.outputs[0],bump.inputs['Height'])
        tr.links.new(bump.outputs[0],p.inputs['Normal'])
    return m


def build():
    if LABEL in bpy.data.collections:
        return bpy.data.collections[LABEL]
    sc=bpy.context.scene
    main=next(c for c in sc.collection.children if 'Axial elevator' in c.name)
    lift=next(o for o in main.all_objects if o.name.startswith('LIFT | Terminal origin'))
    gallery=group(LABEL,main)
    castings=group('Cast portal and docking assemblies',gallery)
    fixtures=group('Cabin seats and translation equipment',gallery)
    deck=group('Serviceable attachment floor',gallery)
    guide=group('North disc / structural guide and brackets',gallery)
    cast=coating('Graphite / phosphated casting',(.074,.104,.109),.63,.44,4.2)
    edge=coating('Machined aluminium contact face',(.42,.46,.43),.79,.32,7.)
    blue=coating('Weathered teal ceramic enamel',(.055,.112,.111),.41,.36,4.8)
    slate=coating('Secondary galvanized members',(.193,.225,.225),.67,.44,5.)
    black=coating('Cable jacket and panel seal',(.016,.024,.024),.08,.58,7.)
    soot=coating('Blackened equipment pocket',(.022,.032,.036),.34,.51,3.9)
    oxid=coating('Muted orange safety coat',(.356,.126,.048),.32,.42,3.8)
    brass=coating('Warm brass contact',(.38,.269,.13),.67,.34,5.)
    fabric=coating('Woven passenger restraint',(.193,.117,.060),.03,.76,21.)
    seat=coating('Deep marine seat shell',(.047,.088,.101),.17,.55,7.)
    cloth=coating('Sage upholstery',(.116,.177,.174),.04,.76,26.)
    cream=coating('Warm silicone legend',(.73,.741,.65),.08,.55,0,.29)
    status=coating('Soft green indicator',(.26,.68,.53),.12,.32,0,1.2)
    signal=coating('Low amber practical',(.84,.38,.111),.09,.30,0,.75)
    local=MeshBatch(); faces=MeshBatch(); seals=MeshBatch(); metal=MeshBatch()
    bolted=MeshBatch(); cab=MeshBatch(); cabin_grip=MeshBatch(); engraved=MeshBatch()

    # The pressure hoop runs outside the sealed bow glazing. Its long radiused
    # top turns into the roof frame and has replaceable gasket and bearing strips.
    def hoop(x,yoffset,base_width):
        yz=[(8.21, .075), (8.12,.23),(8.04,.48),(8.,.77),(8.,3.17)]
        for j in range(1,17):
            q=(math.pi/2)*j/16
            yz.append((8.0+1.23*(1-math.cos(q)),3.17+1.23*math.sin(q)))
        yz+= [(9.50,4.42),(10.16,4.42),(10.91,4.34),(11.60,4.31)]
        for dx,dep,normalmin,normalmax,where,mat in [
                (0,base_width,-.14,.145,local,cast),
                (-base_width*.50,.051,-.145,.152,faces,edge),
                (base_width*.50,.054,-.162,.146,faces,slate),
                (-base_width*.50-.027,.009,-.078,.058,seals,blue),
                (0,base_width*.63,-.179,-.149,seals,black)]:
            verts=[]
            for i,(y,z) in enumerate(yz):
                v=Vector(yz[min(i+1,len(yz)-1)])-Vector(yz[max(0,i-1)])
                n=Vector((-v.y,v.x)).normalized()
                for sx,dist in ((-1,normalmin),(1,normalmin),(1,normalmax),(-1,normalmax)):
                    verts.append((x+dx+sx*dep/2,y+yoffset+n.x*dist,z+n.y*dist))
            f=[(3,2,1,0),tuple(range(len(verts)-4,len(verts)))]
            for j in range(len(yz)-1):
                for k in range(4):
                    a=4*j+k
                    b=4*j+(k+1)%4
                    f.append((a,b,b+4,a+4))
            where.append(verts,f,mat)
        for z in (.59,1.83,3.03):
            y=8.0+yoffset
            a=(x-base_width*.5-.123,y,z);b=(x-base_width*.5+.005,y,z)
            turned(metal,a,b,[(0,.105),(.10,.118),(.23,.134),(.37,.132),
                              (.44,.151),(.84,.151),(1,.129)],[edge,edge,black,cast,slate,edge],24)
            sleeve(bolted,(a[0]-.010,y,z),(a[0]+.002,y,z),.071,soot,6)
            sleeve(bolted,(a[0]-.013,y,z),(a[0]+.003,y,z),.036,brass,6)
        box(local,(x,8.25+yoffset,.13),(base_width+.39,.84,.21),cast)
        box(faces,(x,8.25+yoffset,.235),(base_width+.30,.72,.045),slate)
        for dx in (-.27,.27):
            for dy in (-.25,.25):
                sleeve(bolted,(x+dx,8.25+yoffset+dy,.239),(x+dx,8.25+yoffset+dy,.285),.044,edge,6)

    hoop(10.55,.29,.48)
    hoop(6.46,.11,.32)
    # The circular closing drive links the front hoop to a hydraulic snubber.
    pa=(9.66,8.15,.21);pb=(10.47,8.15,1.73)
    turned(metal,pa,pb,[(0,.10),(.07,.16),(.14,.17),(.29,.119),(.61,.119),
                        (.64,.143),(.69,.145),(.71,.081),(.93,.081),(.98,.115),(1,.104)],
                      [cast,edge,cast,blue,brass,edge,soot,edge,slate,cast])
    for turn,x in enumerate((9.78,9.88)):
        pipe(seals,[(x,8.20,.36),(x-.22,8.16,.24),(x-.31,8.14,.20),
                    (x-.34,8.12,.13),(x-.31,8.08,.075),(x-.24,8.02,.045),
                    (x-.11,7.95,.045)],.028 if turn==0 else .022,black)
    # Removable fascia and an amber-lit service socket on the operating pedestal.
    for z in (.34,1.94):
        box(local,(11.54,8.15,z),(.36,.36,.48),cast)
        box(faces,(11.54,7.958,z),(.285,.032,.412),blue)
        for dx in (-.104,.104):
            for dz in (-.154,.154):
                sleeve(bolted,(11.54+dx,7.939,z+dz),(11.54+dx,7.950,z+dz),.014,edge,6)
    for z in (1.47,1.55,1.63,1.71):
        box(seals,(11.55,8.047,z),(.18,.015,.028),black)
    for dx in (-.055,.055):
        sleeve(engraved,(11.54+dx,7.926,1.99),(11.54+dx,7.944,1.99),.027,status,16)

    # Side-facing cup seats at the curved end make the transparent lift read as a
    # passenger car. The upper clamshell is a formed loft, with a real lap buckle.
    for x in (6.42,7.54,8.66,9.78):
        yc=10.29 if x<9 else 10.59
        loft=[(.62,.29,-.16),(.73,.38,-.13),(.88,.345,-.047),
              (1.22,.32,.073),(1.60,.28,.177),(1.72,.16,.20)]
        pts=[]
        for z,half,shift in loft:
            for seg in range(11):
                k=seg/5-1
                pts.append((x+half*k,yc+shift-.12*k*k,z-.025*k*k))
        ff=[(j*11+i,j*11+i+1,(j+1)*11+i+1,(j+1)*11+i) for j in range(len(loft)-1) for i in range(10)]
        cab.append(pts,ff,cloth)
        back=[(p[0],p[1]+.080,p[2]) for p in pts]
        cab.append(back,[tuple(reversed(f)) for f in ff],seat)
        for j in range(len(loft)-1):
            for i in (0,10):
                k=j*11+i
                cab.append([pts[k],back[k],back[k+11],pts[k+11]],[(0,1,2,3)],edge)
        box(cab,(x,yc-.13,.70),(.70,.64,.16),seat)
        box(cab,(x,yc-.22,.797),(.65,.48,.065),cloth)
        box(cab,(x,yc+.03,.55),(.245,.25,.27),slate)
        box(cab,(x,yc-.21,.39),(.50,.56,.095),soot)
        for sign in (-1,1):
            web=[(x+sign*.22,yc+.121,1.60),(x+sign*.208,yc+.014,1.39),
                 (x+sign*.137,yc-.126,1.06),(x+sign*.04,yc-.224,.817)]
            strap(cabin_grip,web,.065,X,fabric)
            bath=[(x+sign*.33,yc-.11,.85),(x+sign*.38,yc-.14,.978),
                  (x+sign*.385,yc-.34,1.02),(x+sign*.38,yc-.53,.975),
                  (x+sign*.335,yc-.50,.818)]
            pipe(cabin_grip,bath,.025,edge)
        box(cabin_grip,(x,yc-.236,.844),(.145,.058,.137),edge)
        box(cabin_grip,(x,yc-.269,.85),(.079,.017,.07),oxid)
    # Fold-flat D handles and metallic child-clear corner guards on glazing bays.
    for x in (5.12,8.29,9.55):
        yy=8.438+(max(x-8.6,0))*.29
        for z in (1.0,1.67):
            box(metal,(x,yy,z),(.161,.064,.116),slate)
        coords=[(x,yy-.01,1.01),(x,yy-.145,1.03),(x,yy-.194,1.095),
                (x,yy-.202,1.19),(x,yy-.202,1.48),(x,yy-.179,1.586),
                (x,yy-.121,1.65),(x,yy,1.66)]
        pipe(cabin_grip,coords,.029,edge,16)
        sleeve(cabin_grip,coords[3],coords[4],.039,oxid,18)
    # A built-in communicator replaces decorative blocks on the old viewing lectern.
    # Its metal bridge, mesh loudspeaker, and two large switches are modeled in section.
    box(local,(8.12,4.22,.42),(.36,.31,.49),cast)
    box(metal,(8.025,4.008,.41),(.235,.062,.38),edge)
    for k in range(6):
        box(seals,(8.018,3.968,.295+k*.040),(.147,.018,.017),soot)
    for x,z in ((8.015,1.155),(8.198,1.197)):
        sleeve(metal,(x,3.93,z),(x,3.93,z+.016),.071,slate)
        sleeve(engraved,(x,3.93,z+.016),(x,3.93,z+.032),.047,signal if x<8.1 else status)
    # Keep the existing deck legend completely beside the new continuous tracks.
    for ob in main.all_objects:
        if ob.name in ('Legend | AXIS TRANSFER','Legend | N  /  01'):
            ob.location.y-=2.06
    # Two recessed linear restraint tracks are flush to the deck. Repeating hard
    # points include keyholes, removable cleats, and tie-downs, not painted stripes.
    for y in (1.92,3.12):
        box(seals,(1.02,y,.018),(11.5,.128,.025),black)
        for offset in (-.047,.047):
            box(metal,(1.02,y+offset,.026),(11.48,.024,.027),slate)
        for j in range(61):
            xx=-4.54+j*.1843
            sleeve(seals,(xx,y,.026),(xx,y,.032),.034,black,14)
            if j%5==1:
                box(metal,(xx,y,.036),(.085,.073,.011),edge)
                sleeve(seals,(xx,y,.040),(xx,y,.046),.018,black,6)
    for x,y in ((5.0,1.92),(6.35,3.12),(8.89,4.89),(10.34,3.86)):
        box(local,(x,y,.029),(.302,.188,.048),cast)
        ring=[(x-.10,y,.05),(x-.10,y,.104),(x-.065,y,.135),
              (x+.064,y,.135),(x+.1,y,.103),(x+.1,y,.050)]
        pipe(metal,ring,.017,edge,14)
    # The occupied heel anchors and one empty pair beside the rail are real
    # soft stirrups fixed to a keyed footplate, as in a crew observation station.
    for cx,cy in ((10.75,3.33),(8.19,1.79)):
        theta=math.atan2(-9.,7.)
        xx=Vector((math.cos(theta),math.sin(theta),0))
        yy=Vector((-math.sin(theta),math.cos(theta),0))
        origin=Vector((cx,cy,.012))
        footpoint=lambda x,y,z: origin+x*xx+y*yy+z*Z
        for side in (-1,1):
            heel=-.021 if side<0 else -.121
            pos=footpoint(heel,side*.105,0)
            local.box(pos,xx*.20,yy*.093,Z*.012,soot)
            path=[footpoint(heel+.053,side*.105+t,z) for t,z in (
                  (-.097,.021),(-.094,.062),(-.071,.111),(-.030,.136),
                  (.027,.141),(.068,.113),(.096,.061),(.098,.021))]
            strap(cabin_grip,path,.045,xx,fabric)
            for edgepos in (-.096,.096):
                pos=footpoint(heel+.053,side*.105+edgepos,.035)
                metal.box(pos,xx*.039,yy*.022,Z*.019,slate)
    for y in (4.6,7.3):
        for x in (0.,6.):
            for off in (-.64,.64):
                box(seals,(x+off,y,.035),(.084,.40,.023),soot)
                for dx in (-.025,.025):
                    box(metal,(x+off+dx,y,.051),(.014,.24,.023),edge)

    # The actual fall-arrest rail has shouldered wheel castings, splice plates
    # and coated hold sections at every second bay along the tapered public edge.
    a=Vector((6.,-.8,0));e=Vector((15.,6.2,0));direction=(e-a).normalized()
    n=Vector((-direction.y,direction.x,0))
    for j in range(6):
        p=a.lerp(e,j/5)+.13*n
        box(metal,(p.x,p.y,.058),(.235,.175,.057),slate)
        for dx in (-.071,.071):
            for dy in (-.044,.044):
                sleeve(bolted,(p.x+dx,p.y+dy,.087),(p.x+dx,p.y+dy,.111),.022,edge,6)
        for zz in (.53,1.096):
            turned(metal,p+Z*(zz-.069),p+Z*(zz+.072),
                   [(0,.041),(.12,.063),(.27,.074),(.44,.068),(.76,.069),(1,.046)],
                   [edge,slate,cast,blue,edge],20)
        if j in (1,3):
            pp=p+direction*.64+Z*1.159-.045*n
            sleeve(cabin_grip,pp-direction*.12,pp+direction*.12,.052,oxid,20)
    # A slim replaceable header plate is aligned to the forward glazing rather
    # than to the camera. Its actual inscription identifies the north transfer.
    box(local,(7.69,8.394,3.865),(2.94,.126,.322),cast)
    box(faces,(7.69,8.317,3.866),(2.83,.033,.264),blue)
    for dx in (-1.30,1.30):
        for dz in (-.076,.076):
            sleeve(bolted,(7.69+dx,8.296,3.866+dz),(7.69+dx,8.308,3.866+dz),.018,edge,6)
    for k in range(23):
        for j in range(2):
            sleeve(seals,(6.32+k*.124,8.446,3.554+j*.044),
                   (6.32+k*.124,8.449,3.554+j*.044),.0105 if j else .006,soot,8)
    def label(text,width,location):
        curves=bpy.data.curves.new('Transfer engraved legend','FONT')
        curves.body=text;curves.size=.17;curves.space_character=1.15
        curves.resolution_u=4;curves.align_x='CENTER';curves.align_y='CENTER'
        curves.materials.append(cream)
        font=HERE.parents[1]/'media'/'fonts'/'NotoSansSC-VF.ttf'
        if font.exists():
            curves.font=bpy.data.fonts.load(str(font),check_existing=True)
        else:
            curves.body='N01   /   AXIAL TRANSFER'
        txt=bpy.data.objects.new('Engraving source',curves)
        fixtures.objects.link(txt)
        bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(txt.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o=bpy.data.objects.new('Public wayfinding / Axial transfer',me)
        fixtures.objects.link(o);o.parent=lift;o.location=location
        o.rotation_euler=(math.pi/2,0,0)
        extents=[v.co.x for v in me.vertices]
        if extents:
            s=width/(max(extents)-min(extents));o.scale=(s,s,s)
        bpy.data.objects.remove(txt,do_unlink=True);bpy.data.curves.remove(curves)
    label('轴心换乘   /   NORTH  01',2.19,(7.69,8.290,3.862))
    finish(local,'Pressure-hoop forgings, dock sockets and intercom casing',castings,lift,.019)
    finish(faces,'Machined hoop shoulders and replaceable cover plates',castings,lift,.008)
    finish(seals,'Glazing gaskets, protected conduits and recessed tracks',deck,lift,.0035)
    finish(metal,'Service fittings, translation rails and floor hardware',fixtures,lift,.004)
    finish(bolted,'Threaded fasteners and dark recessed bolt drives',fixtures,lift,.0013)
    finish(cab,'Four formed pressure-car seats / shell, backing and pedestal',fixtures,lift,.016)
    finish(cabin_grip,'Chair restraints, buckles and fixed translation handles',fixtures,lift,.003)
    finish(engraved,'Status lights and contact switches',fixtures,lift,.002)

    # Aged, dark anti-slip deck material provides local roughness at human scale.
    floor=next(o for o in main.all_objects if o.name.startswith('Gallery | pressure deck'))
    for i,material in enumerate(list(floor.data.materials)):
        if 'Deck ceramic' in material.name:
            value=.101+.0064*(i%4)
            floor.data.materials[i]=coating('Deck traction surface / bay '+str(i),
                                            (value*.86,value*.91,value),.46,.53,3.6)
    # A guide visible during the radial ascent sits about 40 m cityward of
    # the north face. Two continuous railheads, plus slower-spaced dark anchors,
    # give sustained parallax without a train of bright flashing sleepers.
    world=bpy.data.objects.new('North disc outward guide / metre coordinates',None)
    guide.objects.link(world)
    world.scale=(.001,)*3
    truss=MeshBatch(); ties=MeshBatch(); runner=MeshBatch()
    def railpos(z,xo=0,yo=0):
        return Vector((118.+xo,.07894*z+22.25+yo,z))
    for xx,yy in ((0,0),(1.36,1.83),(-1.78,.61)):
        sleeve(truss,railpos(-3972,xx,yy),railpos(4,xx,yy),.46 if not xx else .31,cast,12)
    sleeve(runner,railpos(-3972,-.39,-.28),railpos(4,-.39,-.28),.139,slate,12)
    sleeve(runner,railpos(-3972,.04,-.56),railpos(4,.04,-.56),.122,edge,12)
    for z in range(-3880,2,260):
        p=railpos(z)
        # Diagonal anchor brackets return to end-wall hardpoints and keep a low
        # luminance. Their corners pass over multiple frames at ascent speed.
        for h in (-1,1):
            end=Vector((48,p.y+2.2+h*.07894*24,z+h*24.0))
            truss.strip(p,end,2.1,2.0,Y,cast)
            po=railpos(z+h*9.,1.4,1.7)
            truss.strip(po,end+Vector((0,1.1,0)),1.24,1.1,Y,slate)
        for h in (-2.0,2.):
            sleeve(ties,railpos(z+h-1.15),railpos(z+h+1.15),.59,blue,12)
    for z in range(-3940,8,39):
        p=railpos(z)
        for xx,yy in ((1.36,1.83),(-1.78,.61)):
            truss.strip(railpos(z+9,xx,yy),p,.152,.172,Y,cast)
            truss.strip(railpos(z-9,xx,yy),p,.152,.172,Y,cast)
    finish(truss,'Continuous 3.98 km reaction guide and north pressure-wall cantilevers',guide,world)
    finish(runner,'Twin polished wheel running surfaces',guide,world)
    finish(ties,'Heavy clamp housings at pressure-wall ribs',guide,world)
    # Fixed lights under the pressure arch reveal the cabin hardware at dusk.
    for x,y,z,tgt,power,colour in [(9.6,9.69,3.72,(8.3,10.18,.86),.00030,(1.,.74,.48)),
                                (10.0,6.7,3.16,(10.4,8.35,1.55),.00019,(.67,.82,.95))]:
        data=bpy.data.lights.new('North lift / safety work light','AREA')
        data.shape='DISK';data.size=1.15;data.energy=power;data.color=colour
        lamp=bpy.data.objects.new('North lift / safety work light',data)
        fixtures.objects.link(lamp)
        lamp.parent=lift;lamp.location=(x,y,z)
        lamp.rotation_euler=(Vector(tgt)-lamp.location).to_track_quat('-Z','Y').to_euler()
    gallery['Engineering reference']='ESA ISS Cupola: forged and machined structure, restraint tracks and handholds. https://www.esa.int/Science_Exploration/Human_and_Robotic_Exploration/International_Space_Station/Cupola'
    return gallery
