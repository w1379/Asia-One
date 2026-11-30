"""Assemble Bunker Era 11 / Asia One. Run from Blender 5.2 background mode."""
import os
import sys
from pathlib import Path
from math import sin, cos, pi, tau
import random
import bpy
import math
from mathutils import Vector

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "production"))
from city import build_city
from lift import build_lift
from exterior import build_exterior
from nightfall import build_nightfall
from overlook import build_overlook
from quay_detail import build_quay_detail

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "亚洲一号  ·  Bunker Era 11"
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1000.
sc.unit_settings.length_unit='KILOMETERS'
sc.world = bpy.data.worlds.new("Space • starlight floor")
sc.world.color=(.001,.0014,.0022)
sc.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.002,.003,.004,1)

def group(name):
    g=bpy.data.collections.new(name)
    sc.collection.children.link(g)
    return g

def obj(name,data,g):
    ob=bpy.data.objects.new(name,data)
    g.objects.link(ob)
    return ob

def surface(name,c,metal=0.,rough=.5,lum=0.):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    for k,v in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',rough),
                ('Emission Color',(*c,1)),('Emission Strength',lum)]:
        p.inputs[k].default_value=v
    return m

def meshobj(name,vertices,faces,mats,ids,g):
    m=bpy.data.meshes.new(name)
    m.from_pydata(vertices,[],faces)
    m.update()
    o=obj(name,m,g)
    for mat in mats: m.materials.append(mat)
    if ids: m.polygons.foreach_set("material_index",ids)
    return o

def point(name,xyz,power,color,radius,group):
    l=bpy.data.lights.new(name,"POINT")
    l.energy=power
    l.shadow_soft_size=radius
    l.color=color
    o=obj(name,l,group)
    o.location=xyz
    return o

def anim(prop,channel,points):
    for f,value in points:
        setattr(prop,channel,value)
        prop.keyframe_insert(data_path=channel,frame=f)

def camera(name,loc,direction,lens):
    d=bpy.data.cameras.new(name)
    d.lens=lens
    d.sensor_width=36
    d.clip_start=.00022
    d.clip_end=120.
    c=obj(name,d,cameras)
    c.location=loc
    c.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
    return c

def camkey(c,f,loc,look,lens=None,roll=0):
    c.location=loc
    q=Vector(look).to_track_quat('-Z','Y')
    from mathutils import Quaternion
    q=q @ Quaternion((0,0,1),roll)
    c.rotation_euler=q.to_euler()
    c.keyframe_insert(data_path='location',frame=f)
    c.keyframe_insert(data_path='rotation_euler',frame=f)
    if lens:
        c.data.lens=lens
        c.data.keyframe_insert(data_path='lens',frame=f)

build_city()
build_nightfall()
build_quay_detail()
# The water holds the opposite shore's low evening light. Short capillary waves
# travel a few metres during the shot while the larger reservoir stays calm.
water=bpy.data.materials.get('City / Reservoir / low wind')
if water:
    tree=water.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.inputs['IOR'].default_value=1.333
    bs.inputs['Metallic'].default_value=.08
    bs.inputs['Roughness'].default_value=.123
    bs.inputs['Coat Weight'].default_value=.23
    bs.inputs['Coat Roughness'].default_value=.105
    tex=next(n for n in tree.nodes if n.bl_idname=='ShaderNodeTexNoise')
    parent=tex.inputs['Vector'].links[0].from_socket
    drift=tree.nodes.new('ShaderNodeVectorMath');drift.operation='ADD'
    tree.links.new(parent,drift.inputs[0]);tree.links.new(drift.outputs[0],tex.inputs['Vector'])
    for f,y in [(1,0.),(576,.0084)]:
        drift.inputs[1].default_value=(y*.53,y,0)
        drift.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    bump=next(n for n in tree.nodes if n.bl_idname=='ShaderNodeBump')
    bump.inputs['Distance'].default_value=.00069
    bump.inputs['Strength'].default_value=.46
lift=build_lift()
lift.location.x=.056
for light in bpy.data.lights:
    if light.name.startswith('Practical'): light.energy*=.115
ext=build_exterior()
exterior_root=next((c for c in sc.collection.children if ext.name in c.all_objects),None)
if exterior_root: exterior_root['shot_family']='EXTERIOR'
ship=next(c for c in bpy.data.collections if c.name.startswith('E.1 | Asia One'))
shell_parts=list(ship.objects)
spin=obj("Habitat rotation  |  1 g at 4 km",None,ship)
spin['period_seconds']=2*pi/math.sqrt(9.80665/4000.)
for part in shell_parts:
    if part.parent is None: part.parent=spin
spin.driver_add('rotation_euler',0).driver.expression='(min(frame,120)-64)*0.0020631'
structure=group("03  |  Pressure bulkheads, transit spokes & south station")
air=group("05  |  Zero-g cloud axis")
lamps=group("06  |  Fusion suns and city light")
cameras=group("07  |  Original camera negative")
crossing=build_overlook()

# The north end carries the elevator rails; the south is a closed pressure wall,
# with a recessed thrust-bearing hub, heat shield petals and concentric decks.
rng=random.Random(101)
plates=[surface('Bulkhead / '+str(i),c,.55,.43,.025) for i,c in enumerate([
    (.16,.185,.20),(.24,.255,.25),(.12,.153,.171),(.27,.27,.24),(.085,.11,.13)])]
fixture=surface("South / utility lamps",(.87,.52,.27),.15,.43,1.60)
blue=surface("Endcap / civic white strip",(.39,.56,.69),.15,.43,1.12)
for end,sign,label in [(0,1,"North / transfer disc"),(45,-1,"South / propulsion bulkhead")]:
    vs,fs,mi=[],[],[]
    def face(pts,idx):
        base=len(vs)
        vs.extend(pts)
        fs.append(tuple(range(base,base+len(pts))))
        mi.append(idx)
    def wedge(x,r,a):
        return (x,r*cos(a),r*sin(a))
    def segment(x,r1,r2,a,b,m):
        face([wedge(x,r1,a),wedge(x,r2,a),wedge(x,r2,b),wedge(x,r1,b)],m)
    for ring in range(23):
        r1=.014+ring*4.01/23
        r2=r1+4.01/23
        n=96 if ring>11 else (64 if ring>4 else 40)
        for i in range(n):
            a=(i+.35*(ring%2))*tau/n
            b=a+tau/n
            x=end+sign*(.008+(.04 if ring in (3,8,16) else .0))
            segment(x,r1+.002,r2,a+.001,b-.001,rng.choices([0,1,2,3,4],[51,5,37,2,5])[0])
            if (i+ring)%3 and ring in (3,8,9,14,16,20,22):
                segment(x+sign*.001,r2-.009,r2-.006,a+.004,b-.005,5 if ring%2 else 6)
            if i%3==0 and ring>2:
                segment(x+sign*.001,r1+.009,r2-.018,a+.0005,a+.0025,1)
    for i in range(16 if end else 20):
        a=i*tau/(16 if end else 20)-pi/2
        for dt,r1,r2,idx,width in [(0,.12,4,4,.005),(.0015,.16,3.98,1,.002),(-.003,.45,3.96,6,.00045)]:
            face([wedge(end+.055*sign,r1,a+dt-width),wedge(end+.055*sign,r2,a+dt-width),
                  wedge(end+.055*sign,r2,a+dt+width),wedge(end+.055*sign,r1,a+dt+width)],idx)
    if end:
        for ring, rad in enumerate((.32,.51,.78,1.22,1.74,2.18,2.68,3.18,3.81)):
            n=int(rad*44)+14
            for j in range(n):
                a=tau*j/n
                x=end-.066-(.07 if ring<3 else 0.)
                # Segmented light galleries and radial equipment on the sealed south wall.
                segment(x,rad-.018,rad+.018,a+.003,a+tau/n-.003,4)
                if (j+2*ring)%9 not in (0,1) and (ring in (2,5,7) or j%3==0):
                    segment(x-.004,rad-.006,rad+.003,a+.006,a+tau/n*(.77 if ring%2 else .48),5 if ring in (2,5,7) else 6)
                if j%7==1:
                    segment(x-.002,rad+.022,rad+.082,a+.010,a+tau/n*.60,1)
    face([wedge(end,4.08,i*tau/192) for i in range(192)],4)
    meshobj(label,vs,fs,plates+[fixture,blue],mi,structure)
point('South transfer halls / indirect silver',(43.9,1.1,1.35),125,(.52,.69,.89),1.2,lamps)
point('South transfer halls / indirect sodium',(44.0,-1.1,-1.25),95,(.97,.55,.25),1.0,lamps)

# An extended, silver photosphere. The point sources and photosphere have
# separately timed values so twilight reads on both an industrial roof and the eye.
for i,x in enumerate((12.5,22.5,32.5)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=80,ring_count=48,radius=.125,location=(x,0,0))
    ball=bpy.context.object
    ball.name=f"Fusion {i+1}  |  photosphere"
    for g in list(ball.users_collection): g.objects.unlink(ball)
    lamps.objects.link(ball)
    for poly in ball.data.polygons: poly.use_smooth=True
    m=surface('Fusion photosphere '+str(i+1),(.74,.83,.96),.08,.52,.0)
    nd=m.node_tree.nodes; lk=m.node_tree.links
    bs=nd.get('Principled BSDF')
    layer=nd.new("ShaderNodeLayerWeight")
    ramp=nd.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=(.40,.48,.61,1)
    ramp.color_ramp.elements[1].color=(.94,.97,1,1)
    lk.new(layer.outputs["Facing"],ramp.inputs[0])
    lk.new(ramp.outputs[0],bs.inputs["Base Color"])
    noise=nd.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=7
    noise.inputs['Detail'].default_value=4
    mult=nd.new('ShaderNodeMath'); mult.operation='MULTIPLY_ADD'
    lk.new(noise.outputs['Fac'],mult.inputs[0]); mult.inputs[1].default_value=.87; mult.inputs[2].default_value=1.13
    edge=nd.new('ShaderNodeMath');edge.operation='MULTIPLY_ADD'
    lk.new(layer.outputs['Facing'],edge.inputs[0])
    edge.inputs[1].default_value=-.46;edge.inputs[2].default_value=1.17
    limb=nd.new('ShaderNodeMath');limb.operation='MULTIPLY'
    lk.new(mult.outputs[0],limb.inputs[0]);lk.new(edge.outputs[0],limb.inputs[1])
    lk.new(limb.outputs[0],bs.inputs['Emission Strength'])
    col=bs.inputs['Emission Color']
    for f,color in [(1,(1,.22,.055,1)),(248,(1,.22,.055,1)),(384,(.70,.80,.94,1)),(576,(.70,.80,.94,1))]:
        col.default_value=color;col.keyframe_insert(data_path='default_value',frame=f)
    ball.data.materials.append(m)
    sun=point('Fusion '+str(i+1)+' | light', (x,0,0),160,(.70,.82,1.),.145,lamps)
    ball.visible_shadow=False
    sun.visible_volume_scatter=False
    anim(sun.data,'energy',[(1,530.),(248,530.),(384,25.),(576,25.)])
    anim(sun.data,'color',[(1,(1,.51,.24)),(248,(1,.51,.24)),(384,(.66,.79,1)),(576,(.66,.79,1))])

# Bounce from many square kilometres of occupied surface and public utility lamps.
for k,(x,r,a,pwr,color) in enumerate([
    (1.45,1.7,-1.15,190,(.42,.65,.88)),(3.9,1.5,2.5,220,(.45,.62,.82)),
    (6.0,1.8,-1.86,230,(.98,.60,.35)),(8.5,2.2,.45,145,(.87,.62,.4)),
    (15.5,2.3,1.21,210,(.54,.72,.90)),(19.,2.0,-2.,125,(.92,.52,.30)),
    (26.7,2.0,2.9,145,(.94,.55,.31)),(30.,2.2,-.71,160,(.40,.64,.87)),
    (37.,1.1,1.8,240,(.92,.61,.38)),(43,1.2,-.1,210,(.49,.70,.89))]):
    bounce=point('District skylight / %02d'%k,(x,r*cos(a),r*sin(a)),pwr*.10,color,.9,lamps)
    bounce.visible_volume_scatter=False

bpy.ops.object.volume_import(filepath=str(BASE/'media'/'axial_condensate.vdb'))
cl=bpy.context.object
cl.name="Weightless condensate  |  45 km, braided wind shear"
for g in list(cl.users_collection): g.objects.unlink(cl)
air.objects.link(cl)
mat=bpy.data.materials.new("Condensate  |  multiple-scattering approximation")
mat.use_nodes=True
n=mat.node_tree.nodes;n.clear()
l=mat.node_tree.links
out=n.new('ShaderNodeOutputMaterial')
p=n.new('ShaderNodeVolumePrincipled')
p.inputs['Color'].default_value=(.36,.44,.52,1)
p.inputs['Anisotropy'].default_value=.24
p.inputs['Density'].default_value=.86
p.inputs['Emission Color'].default_value=(.68,.78,.90,1)
for f,c in [(1,(1.,.72,.43,1)),(248,(1.,.72,.43,1)),(384,(.68,.78,.90,1)),(576,(.68,.78,.90,1))]:
    p.inputs['Emission Color'].default_value=c
    p.inputs['Emission Color'].keyframe_insert(data_path='default_value',frame=f)
d=n.new('ShaderNodeAttribute');d.attribute_name='inscatter'
mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=1.62
l.new(d.outputs['Fac'],mul.inputs[0]);l.new(mul.outputs[0],p.inputs['Emission Strength'])
l.new(p.outputs['Volume'],out.inputs['Volume'])
cl.data.materials.append(mat)

hero=camera("A | The weightless city",(.056,-.035,.014),(1,.07,.035),21)
camkey(hero,385,(.0478,-.0365,.01395),(1,.17,-.055),21,-.019)
camkey(hero,576,(.0546,-.0353,.0132),(1,.067,-.012),20,-.005)
quay=camera("B | Water at dusk",(4.72,-.0453,-3.9929),(1,.47,.11),19)
camkey(quay,121,(4.823,-.0453,-3.99265),(1,.39,.224),19,-.004)
camkey(quay,264,(4.830,-.0449,-3.99265),(1,.49,.195),20,.0)
rise=camera("C | Ascent up the northern disc",(.14,-.035,-1.8),(1,.12,.15),25)
camkey(rise,265,(.081,-.24,-2.65),(1,.48,.41),24,-.047)
camkey(rise,384,(.081,-.10,-1.03),(1,.21,.17),24,-.018)
oblique=camera("D | Longitudinal cloud study",(3.4,-2.5,-1.12),(1,.29,.19),32)
oblique.rotation_euler.rotate_axis('Z',-.10)
poster=camera("P | Printed one sheet",(.0472,-.0369,.0142),(1,.105,.053),19.5)
poster.data.sensor_fit='HORIZONTAL'

# Exterior action stays clear of the inhabited wall; a small orbit supplies parallax.
eloc=ext.location.copy()
original=ext.rotation_euler.to_quaternion()@Vector((0,0,-1))
target=eloc+original*(Vector((18,0,0))-eloc).length
for f,offset in [(1,Vector((-.9,-1.25,.58))),(120,Vector((.68,.68,-.29)))]:
    pos=eloc+offset
    camkey(ext,f,pos,target-pos,ext.data.lens)

sc.frame_start=1;sc.frame_end=576;sc.render.fps=24
for f,c,name in [(1,ext,'I   •   Jovian umbra'),(121,quay,'II   •   The waterfront'),
                (265,rise,'III   •   Radial ascent'),(385,hero,'IV   •   The axis')]:
    sc.timeline_markers.new(name,frame=f).camera=c
sc.render.engine='CYCLES'
from cycles_device import activate
activate(sc)
sc.cycles.samples=96
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
sc.cycles.transmission_bounces=3;sc.cycles.volume_bounces=1
sc.cycles.volume_step_rate=1.4
sc.render.resolution_x=4096;sc.render.resolution_y=1906
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='16'
sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'

# Distance diffusion and optical bloom are native compositor nodes.
sc.view_layers[0].use_pass_mist=True
sc.world.mist_settings.start=.4;sc.world.mist_settings.depth=38;sc.world.mist_settings.falloff='LINEAR'
nt=bpy.data.node_groups.new('Negative  /  binocular atmospheric extinction','CompositorNodeTree')
sc.compositing_node_group=nt
nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
nodes=nt.nodes;links=nt.links
rl=nodes.new('CompositorNodeRLayers');rl.location=(-640,160)
amt=nodes.new('ShaderNodeMath');amt.operation='MULTIPLY';amt.inputs[1].default_value=.34;amt.location=(-430,-70)
fall=nodes.new('ShaderNodeMath');fall.operation='POWER';fall.inputs[1].default_value=.84
links.new(rl.outputs['Mist'],fall.inputs[0]);links.new(fall.outputs[0],amt.inputs[0])
mix=nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.location=(-185,150)
fac=next(s for s in mix.inputs if s.name=='Factor' and s.enabled)
inputs=[s for s in mix.inputs if s.name in ('A','B') and s.enabled]
links.new(amt.outputs[0],fac);links.new(rl.outputs['Image'],inputs[0])
for f,ink in [(1,(.118,.096,.079,1)),(248,(.118,.096,.079,1)),(384,(.043,.069,.102,1)),(576,(.043,.069,.102,1))]:
    inputs[1].default_value=ink;inputs[1].keyframe_insert(data_path='default_value',frame=f)
gl=nodes.new('CompositorNodeGlare');gl.inputs['Type'].default_value='Fog Glow';gl.location=(65,150)
gl.inputs['Threshold'].default_value=1.4
gl.inputs['Strength'].default_value=.17
links.new(next(s for s in mix.outputs if s.enabled),gl.inputs['Image'])
comp=nodes.new('NodeGroupOutput');comp.location=(330,150)
links.new(gl.outputs['Image'],comp.inputs['Image'])
# The space shot has no terrestrial atmospheric falloff.
for f,val in [(1,0.),(120,0.),(121,.54),(576,.54)]:
    amt.inputs[1].default_value=val;amt.inputs[1].keyframe_insert(data_path='default_value',frame=f)
if exterior_root:
    for collection in sc.collection.children:
        if collection.name.startswith('07  |'): continue
        for element in list(collection.all_objects):
            if element.type in ('EMPTY','CAMERA'): continue
            anim(element,'hide_render',[(1,collection!=exterior_root),(120,collection!=exterior_root),
                                         (121,collection==exterior_root),(576,collection==exterior_root)])
audio=bpy.path.abspath(str(BASE/'audio'/'master.wav'))
strip=None
if Path(audio).exists():
    strip=sc.sequence_editor_create().strips.new_sound('Beyond These Walls  /  Final theatrical mix',audio,1,1)
    sc.render.use_sequencer=False
sc.frame_set(499);sc.camera=hero
sc.render.filepath='//../masters/frame_'
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.clip_start=.0003;a.spaces.active.clip_end=500
        a.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
sc['Geography']='X 0 → 45 km, north transfer disc to south thrusters. Physical internal diameter 8 km.'
sc['Camera negative']='24 fps / 576 frames / 2.15:1. Frame 499 opens on the north transfer gallery.'
sc['Soundtrack']='Beyond These Walls — Scott Buckley / CC BY 4.0. Edited excerpt. www.scottbuckley.com.au'
guide=bpy.data.texts.new("开始阅读  |  Scene notes")
guide.write("""亚洲一号   /   ASIA ONE
刘慈欣《三体Ⅲ·死神永生》第四部「掩体纪元11年，掩体世界」的独立视觉创作。

这是共转坐标系中的摄影场景，1 Blender 单位为 1 公里。圆筒沿 X 轴从北端 0 公里延至南端 45 公里，内半径 4 公里。Fusion 1、2、3 的 X 坐标为 12.5、22.5、32.5 公里。太阳及市政灯亮度随时间线变化。北端近轴观看时前方太阳会遮挡后方两颗。

时间线 24 fps。1—120 木星背面，121—264 水岸，265—384 上升，385—576 轴心。打开时位于 499 帧。F12 渲染当前帧。「D | Longitudinal cloud study」和「F | The high crossing」是另设的平面摄影机。要渲染这些机位，可以在该帧的时间标记绑定相机，或使用项目附带的 render.py。

按城市功能和里程分组。建筑批次为普通网格，编辑模式下将指针停在建筑面上并按 L，可选中连通部分。市政照明节点组内的 Night exposure 控制灯海。云轴是有 density 与 inscatter 两个字段的 OpenVDB，可在体积材质中重调。轴心电梯是本地以米建模的父级组合。提供 audio/master.wav 时，音序列保存立体声总混。模型、材质、摄影机、照明、合成与时间线均可编辑。

配乐 Beyond These Walls / Scott Buckley / CC BY 4.0，使用经剪辑与混音的片段。木星云图 NASA/JPL/Space Science Institute，Cassini PIA07782。完整来源与许可证见工程 README 和 audio/CREDITS.md。
""")
(BASE/'scenes').mkdir(exist_ok=True)
name=os.environ.get('ASIA_BLEND','Asia One.blend')
if Path(name).name!=name or not name.endswith('.blend'):
    raise ValueError('ASIA_BLEND must be a .blend filename under scenes/')
path=str(BASE/'scenes'/name)
bpy.ops.file.pack_all()
cl.data.filepath="//../media/axial_condensate.vdb"
if strip is not None: strip.sound.filepath="//../audio/master.wav"
bpy.ops.wm.save_as_mainfile(filepath=path,compress=True,relative_remap=False)
print('SAVED',path,flush=True)
