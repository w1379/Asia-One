"""A transit bridge above the north shore. Local architectural dimensions are in metres."""
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from exterior import MeshBatch


CAMERA = "F | The high crossing"


def build_overlook():
    previous = bpy.data.objects.get(CAMERA)
    if previous:
        return previous
    scene = bpy.context.scene
    group = bpy.data.collections.new("08  |  North Ring crossing / elevated bus interchange")
    scene.collection.children.link(group)
    geo = bpy.data.collections.new("F.1 | Walkway, canopy and transit architecture")
    vehicle = bpy.data.collections.new("F.2 | Local northbound bus and passengers")
    rig = bpy.data.collections.new("F.3 | Station lighting and camera")
    for child in (geo, vehicle, rig):
        group.children.link(child)
    # At 200 m above the city, a steel skybridge links the upper public transport floors.
    theta = -2.2
    X = Vector((1, 0, 0))
    U = Vector((0, -math.cos(theta), -math.sin(theta)))
    T = Vector((0, -math.sin(theta), math.cos(theta)))
    eye = X*3.40 - U*3.80
    fraction=.798
    F = X*fraction + T*math.sqrt(1-fraction**2)
    R = F.cross(U).normalized()
    H = (F-.405*R).normalized()
    A = H.cross(U).normalized()
    def w(x,y,z):
        return eye+.001*(x*A+y*H+z*U)
    def box(batch,x,y,z,width,length,height,mat):
        batch.box(w(x,y,z),.0005*width*A,.0005*length*H,.0005*height*U,mat)
    def beam(batch,p,q,width,height,normal,mat):
        batch.strip(w(*p),w(*q),.001*width,.001*height,normal,mat)
    def quad(batch,points,mat):
        batch.append([w(*p) for p in points], [(0,1,2,3)], mat)
    def mat(n,c,m=.1,r=.5,emit=0,coat=0,detail=False):
        p=bpy.data.materials.new('F / '+n)
        p.diffuse_color=(*c,1)
        p.use_nodes=True
        g=p.node_tree
        b=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
        for s,v in [('Base Color',(*c,1)),('Metallic',m),('Roughness',r),
                    ('Coat Weight',coat),('Emission Color',(*c,1)),('Emission Strength',emit)]:
            b.inputs[s].default_value=v
        if detail:
            noise=g.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=1650.
            noise.inputs['Detail'].default_value=3
            pos=g.nodes.new('ShaderNodeNewGeometry')
            g.links.new(pos.outputs['Position'],noise.inputs['Vector'])
            rgb=g.nodes.new('ShaderNodeValToRGB')
            rgb.color_ramp.elements[0].color=(*(v*.63 for v in c),1)
            rgb.color_ramp.elements[1].color=(*(min(1,v*1.20) for v in c),1)
            g.links.new(noise.outputs[0],rgb.inputs[0])
            g.links.new(rgb.outputs[0],b.inputs['Base Color'])
            bump=g.nodes.new('ShaderNodeBump')
            bump.inputs['Distance'].default_value=.000008
            bump.inputs['Strength'].default_value=.21
            g.links.new(noise.outputs[0],bump.inputs['Height'])
            g.links.new(bump.outputs[0],b.inputs['Normal'])
        return p
    graphite=mat('Graphite gasket and tread',(.025,.035,.043),.32,.55)
    slate=mat('Anodized blue-grey beams',(.10,.136,.142),.56,.38,detail=True)
    silver=mat('Worn aluminium',(.39,.415,.406),.67,.35,detail=True)
    warm=mat('Warm grey roof pan',(.36,.333,.276),.42,.49,detail=True)
    olive=mat('Desaturated green enamel',(.096,.168,.151),.43,.34,coat=.22)
    pale=mat('Ivory ceramic',(.57,.56,.47),.21,.46,detail=True)
    rose=mat('Burnt sienna service coat',(.31,.104,.049),.21,.47)
    amber=mat('Ochre edge paint',(.51,.28,.065),.17,.54)
    pavement=mat('Rough mineral commuter paving',(.20,.215,.207),.05,.67,detail=True)
    pale_pave=mat('Alternate paving',(.235,.239,.219),.06,.68,detail=True)
    asphalt=mat('Asphalt busway',(.075,.081,.083),.08,.72,detail=True)
    ivory=mat('Wayfinding text',(.78,.77,.64),.09,.43,.24)
    frosted=mat('Warm opal diffuser',(1.0,.61,.32),.10,.30,2.4)
    cooler=mat('Blue-grey channel lighting',(.45,.73,.87),.09,.33,1.75)
    diode=mat('Bus stop lamps',(.98,.12,.037),.15,.33,2.6)
    glass=mat('Smoky laminated bus glazing',(.038,.103,.115),.51,.15,.10,.30)
    rubber=mat('Rubber and black edge seals',(.016,.022,.022),.08,.68)
    graphite_skin=mat('Translucent underbody grille',(.036,.045,.045),.36,.45)
    wood=mat('Oiled bench timber',(.233,.132,.069),.08,.58,detail=True)
    enamel=mat('Transit wayfinding green',(.048,.109,.098),.19,.42,detail=True)
    shell=MeshBatch()
    architect=MeshBatch()
    detail=MeshBatch()
    stations=MeshBatch()
    site=MeshBatch()
    lights=MeshBatch()
    bus=MeshBatch()
    people=MeshBatch()
    # Platform, two-way service lane, and a continuous paired box girder.
    box(shell,-3.25,15,-2.12,9.25,90.,1.12,slate)
    box(shell,-6.6,15,-1.60,3.5,90.,.11,asphalt)
    for i in range(76):
        yy=-30+i*1.20
        for j in range(6):
            xx=-4.28+j*.94
            box(detail,xx,yy,-1.545,.927,1.185,.042,pale_pave if (i+2*j)%11==2 else pavement)
    for xx in (-7.96,.93):
        box(shell,xx,15,-3.0,.55,89.,1.72,graphite)
        box(shell,xx,15,-3.80,.86,89.,.14,silver)
    for yy in range(-28,58,5):
        beam(architect,(-7.94,yy,-3.72),(1.10,yy+4.0,-2.02),.26,.24,H,slate)
        box(architect,-3.20,yy,-3.35,8.5,.33,.45,slate)
    for yy in range(-28,60,5):
        box(detail,-6.6,yy,-1.535,.11,2.3,.02,ivory)
    # Tactile paving, a glazed wind break below the rail, and a rounded handrail.
    box(detail,.71,15.,-1.512,.315,89.5,.036,amber)
    for idx in range(190):
        yy=-30+idx*.45
        for dx in (-.085,0,.085):
            box(detail,.71+dx,yy,-1.487,.035,.095,.011,amber)
    box(architect,1.36,15.,-.52,.068,89.9,.082,silver)
    box(architect,1.37,15.,-1.23,.045,89.9,.051,slate)
    for idx in range(38):
        yy=-29.9+idx*2.4
        box(detail,1.36,yy,-.968,.034,.079,1.05,slate)
        box(detail,1.345,yy,-.51,.095,.14,.034,silver)
        for zz in (-.75,-.96,-1.16):
            box(detail,1.359,yy+1.2,zz,.018,2.36,.022,slate)
    # A light, tapered sawtooth canopy. Its outer edge ends just above the boarding strip.
    for i in range(21):
        yy=-23.+i*3.67
        for j in range(5):
            xx=-7.8+j*1.50
            z=2.67-.055*abs(xx+2.7)
            box(shell,xx,yy,z,1.49,3.63,.115,warm if (i+j)%4 else silver)
            # Perforated cassette soffits and open shadow joints.
            box(shell,xx,yy,z-.088,1.32,3.48,.046,slate if j==0 else warm)
        box(architect,-4.8,yy,2.50,7.9,.10,.22,graphite)
        if i%2==0:
            box(lights,-1.58,yy,2.46,.08,3.20,.035,frosted)
    for xx in (-8.35,-.89):
        box(shell,xx,13.2,2.58,.19,77.7,.42,slate)
        box(shell,xx,13.2,2.80,.235,77.7,.043,silver)
        box(shell,xx,13.2,2.41,.25,77.7,.074,warm)
    for yy in range(-24,53,3):
        # Replaceable fascia covers and the exposed shadow line below the gutter.
        box(detail,-.783,yy,2.67,.026,2.955,.165,silver)
        for dy in (-1.34,1.34):
            box(detail,-.765,yy+dy,2.68,.012,.044,.045,graphite)
    for xx in (-2.73,-2.64,-3.49):
        box(architect,xx,13.0,2.40,.031,75.6,.029,graphite)
    for yy in range(-24,51,2):
        for xx in (-2.73,-2.64):
            box(detail,xx,yy,2.387,.041,.092,.040,silver)
    # An exposed Warren girder above the roof is structurally continuous.
    box(architect,-3.1,13.0,3.59,.27,78.0,.22,slate)
    for i in range(19):
        yy=-24+i*4.10
        beam(architect,(-3.10,yy,2.66),(-3.10,yy+2.05,3.59),.105,.14,A,silver)
        beam(architect,(-3.10,yy+2.05,3.59),(-3.10,yy+4.10,2.66),.105,.14,A,slate)
    # Paired leaning columns have bolt plates and dark recessed rubber bases.
    for yy in (-17,-4.8,7.2,19.2,31.2,43.2,50.7):
        for xx in (-7.65,-1.67):
            box(architect,xx,yy,-1.46,.59,.68,.12,graphite)
            for ey in (-1,1):
                beam(architect,(xx,yy,-1.46),(xx-.18,yy+ey*.91,2.54),.112,.19,A,silver)
                beam(architect,(xx-.18,yy+ey*.84,2.27),(xx-.74,yy+ey*1.36,2.50),.080,.14,H,slate)
            for dx in (-.19,.19):
                for dy in (-.23,.23):
                    box(detail,xx+dx,yy+dy,-1.39,.063,.066,.046,silver)
    # This road bridge shares two rooftop transfer halls and a deep intermediate support.
    for yy in (-21,51):
        box(site,-4.3,yy,-99.,12.5,11.,189.,slate)
        box(site,-4.3,yy,-9.1,16.6,17.2,10.8,silver)
        for k in range(5):
            box(site,-4.3,yy,-6.0-k*1.5,16.9,17.3,.15,graphite)
        for dx in (-1,1):
            beam(site,(-4.3+dx*3,yy,-52.),(-4.3+dx*6.0,yy+4.8,-4.0),.72,.44,H,warm)
    # Bus shelters, benches and a commuter information totem.
    for yy in (10.4,23.8,41.7):
        for ey in (-1.05,1.05):
            box(stations,-2.83,yy+ey,-1.25,.56,.10,.52,slate)
        for k in range(6):
            box(stations,-3.11+k*.102,yy,-.99,.087,2.75,.075,wood)
        box(stations,-3.22,yy,-.70,.085,2.77,.28,wood)
    for yy in (17.15,38.6):
        box(stations,-.88,yy,-.39,.41,.30,2.28,olive)
        box(stations,-.88,yy,.78,.48,.39,.06,warm)
        box(lights,-.88,yy-.156,.23,.270,.012,.43,cooler)
        for k in range(5):
            box(stations,-.89,yy-.169,.335-k*.054,.16,.015,.014,ivory)
    # Suspension rods, double-sided real station identifier and a small route diagram inset.
    sign_x,sign_y,sign_z=-2.62,13.5,1.07
    box(stations,sign_x,sign_y,sign_z,4.35,.21,1.10,graphite)
    box(stations,sign_x,sign_y-.113,sign_z,4.27,.045,1.035,enamel)
    box(stations,sign_x+.07,sign_y-.14,sign_z-.33,3.81,.028,.044,amber)
    for dx in (-1.62,1.62):
        box(architect,sign_x+dx,sign_y,2.10,.057,.057,.97,slate)
    def lettering(caption, fallback,xx,yy,zz,size):
        curve=bpy.data.curves.new('North Ring / lettering','FONT')
        f=Path(__file__).resolve().parents[1]/'media/fonts/NotoSansSC-VF.ttf'
        font=bpy.data.fonts.load(str(f),check_existing=True)
        curve.body=caption if font else fallback
        if font:
            curve.font=font
        curve.align_x='LEFT'
        curve.align_y='CENTER'
        curve.size=size*.001
        curve.resolution_u=5
        curve.materials.append(ivory)
        txt=bpy.data.objects.new('Letter forms',curve)
        geo.objects.link(txt)
        txt.location=w(xx,yy,zz)
        txt.rotation_euler=Matrix((A,U,-H)).transposed().to_euler()
        bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(txt.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        obj=bpy.data.objects.new('Station identifier / '+fallback,me)
        geo.objects.link(obj)
        obj.matrix_world=txt.matrix_world.copy()
        bpy.data.objects.remove(txt,do_unlink=True)
        bpy.data.curves.remove(curve)
    lettering('北环换乘桥','North Ring',sign_x+.00,sign_y-.154,sign_z+.15,.68)
    lettering('NORTH RING  /  PLATFORM 2','NORTH RING  /  PLATFORM 2',
              sign_x+.02,sign_y-.155,sign_z-.17,.285)
    # Fitted enamel edges, fasteners, and an illuminated platform-side wayfinding pin.
    for xx in (sign_x-2.02,sign_x+2.02):
        for zz in (sign_z-.44,sign_z+.44):
            box(stations,xx,sign_y-.148,zz,.041,.017,.041,silver)
    for j in range(3):
        box(stations,-1.74,7.2,-.19+j*.10,.16,.20,.032,amber)
    # A single roadgoing low-floor bus. Side panels, rubber seals, wheel hubs, doors and
    # interior furniture remain individually editable mesh components.
    bx,by=-6.18,27.7
    box(bus,bx,by,-.40,2.52,12.10,1.58,olive)
    box(bus,bx,by,.70,2.43,11.93,1.25,graphite_skin)
    box(bus,bx,by,1.38,2.48,11.77,.19,pale)
    box(bus,bx,by+.90,1.57,1.65,4.,.25,slate)
    for ds in (-1,1):
        sx=bx+ds*1.252
        box(bus,sx,by,-.31,.027,11.95,.17,warm)
        box(bus,sx,by,.019,.042,11.85,.064,amber)
        for k in range(11):
            y=by-5.45+k*1.066
            box(bus,sx,y,.69,.051,.988,1.09,glass)
            if k%4==1:
                box(bus,sx+ds*.032,y,.41,.021,.89,.033,ivory)
        for y in (by-3.70,by+3.69):
            center=w(sx,y,-.988)
            for width,rad,m in ((.29,.53,rubber),(.345,.34,graphite),(.37,.245,silver),(.385,.101,olive)):
                v=[]
                for side in (-1,1):
                    v.extend(center+A*(side*width*.0005)+.001*rad*(H*math.cos(k*math.tau/28)+U*math.sin(k*math.tau/28)) for k in range(28))
                f=[tuple(range(27,-1,-1)),tuple(range(28,56))]
                f.extend((k,(k+1)%28,(k+1)%28+28,k+28) for k in range(28))
                bus.append(v,f,m)
    # Rubber-edged front / rear windscreens and useful, localized navigation lights.
    for side in (-1,1):
        yy=by+side*6.04
        box(bus,bx,yy,.66,2.25,.08,1.11,glass)
        box(bus,bx,yy,1.15,1.65,.105,.22,graphite)
        for dx in (-1,1):
            box(bus,bx+dx*.91,yy+side*.07,-.37,.39,.05,.17,diode if side<0 else cooler)
        for k in range(7):
            box(bus,bx-.66+.071*k,yy+side*.056,1.13,.037,.010,.049,frosted)
    for j in (3,7):
        y=by-5.45+j*1.066
        box(bus,bx+1.291,y,-.13,.053,.94,1.95,graphite)
        for dy in (-.22,.22):
            box(bus,bx+1.326,y+dy,.16,.033,.40,1.15,glass)
        box(bus,bx+1.354,y,-.48,.018,.024,.86,amber)
    # Small passengers in everyday coats. Keep silhouette geometry away from the close rail.
    skin=mat('Faces in station light',(.40,.255,.168),.02,.57)
    hair=mat('Passenger hair',(.040,.035,.028),.03,.72)
    blue=mat('Blue work jacket',(.073,.118,.174),0,.70)
    def rings(xx,yy,levels,mat,steps=12):
        vs=[]
        for zz,wx,wy,dx,dy in levels:
            for n in range(steps):
                a=math.tau*n/steps
                vs.append(w(xx+dx+wx*math.cos(a),yy+dy+wy*math.sin(a),zz))
        fs=[tuple(range(steps-1,-1,-1)),tuple((len(levels)-1)*steps+i for i in range(steps))]
        for n in range(len(levels)-1):
            for j in range(steps):
                k=(j+1)%steps
                fs.append((n*steps+j,n*steps+k,(n+1)*steps+k,(n+1)*steps+j))
        people.append(vs,fs,mat)
    for idx,(xx,yy,coat) in enumerate(((-2.8,32.,blue),(-3.7,35.3,rose),(-3.21,35.8,olive))):
        for dx in (-.10,.10):
            rings(xx+dx,yy,[(-1.42,.060,.063,0,0),(-1.12,.066,.08,0,.01),
                              (-.77,.096,.093,0,0)],graphite)
            box(people,xx+dx,yy+.043,-1.47,.155,.27,.12,rubber)
        rings(xx,yy,[(-.82,.188,.127,0,0),(-.61,.16,.109,0,0),
                     (-.38,.20,.129,0,.005),(-.29,.217,.12,0,0),(-.25,.090,.095,0,.014)],coat)
        for dx in (-1,1):
            rings(xx,yy,[(-.78,.044,.047,dx*.235,.04),(-.57,.054,.063,dx*.242,.005),
                         (-.33,.079,.083,dx*.172,0)],coat)
        rings(xx,yy,[(-.245,.050,.067,0,.007),(-.19,.092,.101,0,0),
                     (-.09,.11,.113,0,.004),(-.022,.091,.089,0,0),(.017,.051,.054,0,-.005)],skin)
        rings(xx,yy,[(-.104,.111,.115,0,-.011),(-.02,.108,.112,0,-.013),
                     (.022,.077,.087,0,-.012),(.041,.034,.045,0,-.016)],hair)
    shell.make('Platform pans and roof cassettes',geo,.000009)
    architect.make('Load paths / exposed cross-girders, columns and handrail',geo,.000010)
    detail.make('Public deck / expansion joints, rail posts and tactile paving',geo,.000004)
    stations.make('Passenger facilities / route board, benches and fare readers',geo,.000006)
    site.make('Reinforced lift towers & anchor halls',geo)
    lights.make('Undercanopy lighting & fare reader screens',geo)
    bus.make('North Ring bus / enamel bodywork, wheels and passenger doors',vehicle,.000005)
    people.make('Three waiting residents',vehicle,.000009)
    # Actual luminaires keep the human-scale foreground readable through the dawn/dusk grades.
    def area(name,xx,yy,zz,pow,c,size,direction):
        lamp=bpy.data.lights.new('F / '+name,'AREA')
        lamp.shape='DISK'
        lamp.size=.001*size
        lamp.energy=pow
        lamp.color=c
        o=bpy.data.objects.new('F / '+name,lamp)
        rig.objects.link(o)
        o.location=w(xx,yy,zz)
        o.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    for yy in (-3.4,6.8,16.1,27.7,41.3):
        area('Warm boarding light',-2.7,yy,2.38,.00042,(1,.63,.33),2.45,-U)
    area('Sign front light',.7,9.2,1.85,.00030,(.68,.81,.90),1.6,(-H*.15-A*.35-U*.18+H).normalized())
    area('Bus headlight return',-.1,20.6,.1,.0005,(.76,.85,1.0),2.3,(-A+H*.7).normalized())
    data=bpy.data.cameras.new(CAMERA)
    data.lens=23
    data.clip_start=.00017
    data.clip_end=115.
    data.passepartout_alpha=.96
    cam=bpy.data.objects.new(CAMERA,data)
    rig.objects.link(cam)
    view=(F+.183*U).normalized()
    right=F.cross(U).normalized()
    cam.matrix_world=Matrix((right,right.cross(view).normalized(),-view)).transposed().to_4x4()
    cam.location=eye
    cam['Site']='North Ring upper platform, about 200 m above the cylinder wall.'
    return cam


if __name__=='__main__':
    sc=bpy.context.scene
    sc.frame_set(int(os.environ.get('ASIA_F_FRAME','460')))
    for marker in sc.timeline_markers:
        marker.camera=None
    sc.camera=build_overlook()
    for c in sc.collection.children:
        if c.get('shot_family')=='EXTERIOR':
            c.hide_render=True
    width=int(os.environ.get('ASIA_F_WIDTH','1080'))
    sc.render.resolution_x=width
    sc.render.resolution_y=2*round(width/4.30)
    sc.render.resolution_percentage=100
    sc.render.image_settings.color_depth='8'
    sc.cycles.samples=int(os.environ.get('ASIA_F_SAMPLES','10'))
    sc.cycles.use_denoising=True
    from cycles_device import activate
    activate(sc)
    sc.render.image_settings.file_format='PNG'
    default=str(Path(__file__).resolve().parent.parent/'proofs'/'f_crossing_01.png')
    sc.render.filepath=os.environ.get('ASIA_F_PROOF',default)
    bpy.ops.render.render(write_still=True)
