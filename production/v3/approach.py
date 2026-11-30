"""North terminal / approach of the 32 m passenger tender, Edition III.

The small craft retains its true dimensions. The last part of the fixed-length
shot compresses travel time, carrying it to a real location under the north
port. Animation is authored in the existing 1–108, 24 fps exterior segment.
"""
import bisect
import math
from pathlib import Path
import random

import bpy
from mathutils import Matrix, Quaternion, Vector

V=Vector
TAU=math.tau
NAME='E.5 | North Terminal passenger tender'
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1))


def material(label, color, metal, rough, emit=0., fleck=.0):
    m=bpy.data.materials.new('Tender / '+label);m.diffuse_color=(*color,1);m.use_nodes=True
    g=m.node_tree;bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    for n,val in (('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*color,1)),('Emission Strength',emit)):
        bs.inputs[n].default_value=val
    if fleck:
        uv=g.nodes.new('ShaderNodeTexCoord');noise=g.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=4.6;noise.inputs['Detail'].default_value=3
        g.links.new(uv.outputs['Object'],noise.inputs[0])
        ramp=g.nodes.new('ShaderNodeValToRGB')
        for e,val in zip(ramp.color_ramp.elements,(-fleck,fleck)):
            e.color=(*(max(0,min(1.,c*(1.+val))) for c in color),1)
        g.links.new(noise.outputs['Fac'],ramp.inputs[0]);g.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    return m


class Skin:
    def __init__(self):
        self.v=[];self.f=[];self.mi=[];self.mat=[];self.smooth=[]
    def faces(self,points,faces,mat,smooth=False):
        k=len(self.v);self.v.extend(points)
        if mat not in self.mat:self.mat.append(mat)
        mi=self.mat.index(mat)
        for f in faces:
            self.f.append(tuple(k+j for j in f));self.mi.append(mi);self.smooth.append(smooth)
    def face(self,p,mat):
        self.faces(p,[tuple(range(len(p)))],mat)
    def box(self,centre,a,b,c,mat):
        vs=[centre+a*i+b*j+c*k for i,j,k in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        self.faces(vs,((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),mat)
    def tube(self,a,b,ra,mat,rb=None,n=14):
        a=V(a);b=V(b);d=(b-a).normalized();r=d.cross(Z if abs(d.z)<.91 else Y).normalized();u=d.cross(r)
        rb=ra if rb is None else rb
        ring=[r*math.cos(TAU*j/n)+u*math.sin(TAU*j/n) for j in range(n)]
        self.faces([a+ra*e for e in ring]+[b+rb*e for e in ring],
                   [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))],mat)
    def ring_x(self,x,cy,cz,rad,section,m,steps=48):
        v=[];f=[]
        for j in range(steps):
            d=Y*math.cos(TAU*j/steps)+Z*math.sin(TAU*j/steps)
            for k in range(6):
                v.append(V((x,cy,cz))+d*(rad+section*math.cos(TAU*k/6))+X*(section*math.sin(TAU*k/6)))
        for j in range(steps):
            for k in range(6):f.append((j*6+k,((j+1)%steps)*6+k,((j+1)%steps)*6+(k+1)%6,j*6+(k+1)%6))
        self.faces(v,f,m,True)
    def finish(self,name,col,root):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f)
        for m in self.mat:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.mi);me.polygons.foreach_set('use_smooth',self.smooth);me.update()
        o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=root
        return o


def apply(scene):
    if bpy.data.collections.get(NAME):return
    family=next(c for c in scene.collection.children if c.get('shot_family')=='EXTERIOR')
    col=bpy.data.collections.new(NAME);family.children.link(col)
    root=bpy.data.objects.new('Passenger tender L-217 / 32 metre rigid hull, northbound transfer',None)
    col.objects.link(root);root.empty_display_size=.01;root.scale=(.001,)*3
    for o in list(bpy.data.objects):
        if o.name.startswith(('Crossing civilian runabout','E | Inspection lamp from','Outbound runabout')):
            # Per-shot visibility animates the original objects, so also retire
            # their ray visibility inside the working third edition.
            o.hide_render=True
            if o.type=='LIGHT':o.data.energy=0.
            else:
                for p in ('visible_camera','visible_diffuse','visible_glossy','visible_shadow'):
                    if hasattr(o,p):setattr(o,p,False)
    metal=material('Metallic titanium rails',(.46,.483,.502),.69,.31,.035,.16)
    pearl=material('Moonstone ceramic top coat',(.49,.535,.525),.35,.38,.028,.18)
    plate=material('Eggshell alloy access doors',(.36,.413,.418),.46,.43,.029,.20)
    warm=material('Warm titanium service collar',(.50,.42,.326),.56,.40,.045,.12)
    belly=material('Blue slate thermal blankets',(.117,.174,.195),.46,.51,.05,.18)
    dark=material('Carbon ceramic pressure seals',(.029,.042,.050),.42,.45,.045,.14)
    oxide=material('Burnt orange enamel',(.72,.255,.077),.31,.40,.065,.12)
    ink=material('Port Authority hull ink',(.043,.084,.104),.23,.49,.065)
    visor=material('Laminated petrol-blue glazing',(.059,.139,.170),.63,.19,.14,.13)
    interior=[material('Cabin glass / '+n,c,.32,.25,e) for n,c,e in [
        ('indirect tungsten',(.41,.256,.15),.65),('pale reading light',(.235,.340,.337),.43),
        ('unoccupied',(.106,.196,.203),.29),('amber shade',(.385,.286,.164),.44)]]
    cham=material('Ivory porcelain boarding lights',(.91,.77,.51),.1,.27,2.1)
    cryo=material('Active ion plates',(.44,.79,1.),.18,.24,2.85)
    red=material('Red port navigation diode',(1.,.065,.035),.1,.25,1.8)
    teal=material('Starboard navigation diode',(.045,.69,.58),.1,.25,1.7)
    shell=Skin();frames=Skin();plant=Skin();glazing=Skin();mark=Skin()
    # Principal hull. The wide shoulder and flatter belly house a single cabin
    # deck, behind a smoothly bevelled, shallow wedge-shaped pilot's canopy.
    nodes=[(-14.25,3.39,2.18,.07),(-13.65,4.18,2.64,.06),(-11.6,4.38,2.84,.08),
           (-8.,4.47,2.92,.09),(-3.,4.49,3.00,.11),(3.0,4.38,2.97,.13),
           (7.05,4.08,2.87,.16),(9.9,3.59,2.59,.11),(12.55,2.85,2.15,-.06),
           (14.64,1.74,1.51,-.24),(15.64,.64,.65,-.37),(15.84,.16,.26,-.39)]
    xs=[k[0] for k in nodes]
    def radii(x):
        i=max(0,min(len(xs)-2,bisect.bisect_right(xs,x)-1));a,b=nodes[i:i+2]
        t=max(0.,min(1.,(x-a[0])/(b[0]-a[0])))
        return [a[k]+(b[k]-a[k])*t for k in (1,2,3)]
    def pos(x,angle,off=0):
        w,h,z=radii(x)
        c=math.cos(angle);s=math.sin(angle)
        def sub(v):return math.copysign(abs(v)**.73,v)
        return V((x,(w+off)*sub(c),z+(h+off)*sub(s)))
    def surf(dst,x1,x2,a,b,off,mat,sub=3):
        pts=[pos(x,a+(b-a)*q/sub,off) for x in (x1,x2) for q in range(sub+1)]
        k=sub+1
        dst.faces(pts,[(q,q+1,k+q+1,k+q) for q in range(sub)],mat,True)
    rng=random.Random(21788);plates=(pearl,pearl,pearl,plate,pearl,plate)
    for j in range(40):
        a=TAU*j/40;b=TAU*(j+1)/40
        for k in range(len(xs)-1):surf(shell,xs[k],xs[k+1],a,b,0,dark,1)
        s=math.sin((a+b)/2)
        x=-14.24
        while x<15.815:
            width=rng.uniform(1.45,3.80) if s<.80 else rng.uniform(2.6,4.60)
            end=min(15.82,x+width)
            if end-x>.07:
                for left,right in zip([x+.018]+[v for v in xs if x+.018<v<end-.018],[v for v in xs if x+.018<v<end-.018]+[end-.018]):
                    shade=rng.choice(plates) if s>-.23 else (belly if s<-.50 else plate)
                    surf(shell,left,right,a+.003,b-.003,.023,shade,2)
            x=end
    for xe in (xs[0],xs[-1]):
        shell.face([pos(xe,TAU*j/48) for j in (reversed(range(48)) if xe==xs[-1] else range(48))],dark)
    # Raised, continuous sash around the cabin. Independent room panes have
    # lips, mullions, blind positions and small clocked boarding lights.
    def angles(sign,a,b):return (a,b) if sign==1 else (math.pi-b,math.pi-a)
    for sign in (-1,1):
        def band(dst,x1,x2,a,b,off,mat):surf(dst,x1,x2,*angles(sign,a,b),off,mat,4)
        band(frames,-10.35,7.62,-.045,.647,.085,ink)
        band(mark,-11.12,9.0,-.115,-.067,.103,oxide)
        for j in range(13):
            x=-9.84+1.31*j; end=x+1.06
            band(frames,x-.06,end+.06,.083,.55,.107,metal)
            band(glazing,x,end,.095,.537,.118,interior[(j+int(sign==1)*2)%len(interior)])
            band(glazing,x,end,.42+.027*(j%3),.535,.129,visor)
            band(frames,x+.715,x+.748,.087,.53,.134,ink)
            if j%4!=1:band(mark,x+.11,end-.12,.113,.137,.14,cham)
        # Forward wrap visor made of four slightly angled laminated lights.
        for j,(x,end) in enumerate(((7.8,9.05),(9.16,10.37),(10.50,11.66),(11.8,12.81))):
            band(frames,x-.06,end+.06,.12,1.11,.085,dark)
            band(glazing,x,end,.145,1.08,.110,visor)
            band(glazing,x+.05,end-.05,.91,1.0,.12,metal if j==0 else belly)
        # External pressure-equalisation hatch and rescue access handles.
        for x in (-10.9,5.78):
            band(frames,x-.41,x+.41,-.80,.08,.12,warm)
            band(mark,x-.29,x+.29,-.616,-.52,.14,oxide)
            p=pos(x,*angles(sign,-.25,-.25)[:1],.17)
            frames.box(p,X*.19,Y*.032,Z*.035,ink)
        band(mark,-13.0,-11.52,.30,.44,.103,oxide)
        for x in (-13.27,-6.06,-.04,6.38,12.74):
            band(mark,x,x+.16,-.154,-.10,.13,cham)
    # Reinforced dorsal docking ring, central safety covers and bolted hatches.
    for x in (-8.08,-3.4,2.8):
        _,h,z=radii(x)
        base=V((x,0,z+h+.015))
        plant.tube(base,base+Z*.12,1.00,dark,n=24);plant.tube(base+Z*.12,base+Z*.2,.93,plate,n=24)
        for j in range(8):
            p=base+.73*(X*math.cos(TAU*j/8)+Y*math.sin(TAU*j/8))
            plant.tube(p+Z*.20,p+Z*.235,.047,warm,n=8)
    # Independently removable shoulder and engine cassettes. Nacelles have
    # rolled fairings, a cooling grid, plumbing, petalled nozzle and recessed throat.
    for sign in (-1,1):
        cy=sign*4.47;cz=-1.00
        def pod(x,ang,ry,rz):return V((x,cy+ry*math.cos(ang),cz+rz*math.sin(ang)))
        sections=[(-15.70,1.61,1.56),(-15.12,1.80,1.67),(-13.71,1.91,1.78),(-9.12,1.86,1.75),
                  (-6.71,1.73,1.61),(-3.06,1.46,1.37),(-1.15,.88,.93),(-.22,.18,.32)]
        for k,(s1,s2) in enumerate(zip(sections,sections[1:])):
            for j in range(22):
                a=TAU*j/22;b=TAU*(j+1)/22
                mat=(dark if k==0 else (warm if k==1 else rng.choice((pearl,pearl,plate,metal)) if math.sin((a+b)/2)>-.22 else belly))
                plant.faces([pod(s1[0],a,*s1[1:]),pod(s1[0],b,*s1[1:]),pod(s2[0],b,*s2[1:]),pod(s2[0],a,*s2[1:])],[(0,1,2,3)],mat,True)
        # Open annulus: actual solid casing lip and tapered nozzle wall, dark
        # behind the unlit raised iris, with a small blue discharge at its centre.
        for j in range(44):
            a=TAU*j/44;b=TAU*(j+1)/44
            p=lambda x,r,t:V((x,cy+r*math.cos(t),cz+r*math.sin(t)))
            plant.face([p(-15.70,1.62,a),p(-15.70,1.62,b),p(-15.95,1.26,b),p(-15.95,1.26,a)],metal if j%5 else warm)
            plant.face([p(-15.95,1.26,a),p(-15.95,1.26,b),p(-14.31,.72,b),p(-14.31,.72,a)],dark if j%7 else belly)
            if j%2==0:
                plant.face([p(-15.94,1.42,a),p(-15.94,1.42,b),p(-15.60,1.52,b),p(-15.60,1.52,a)],dark)
        plant.tube(V((-14.30,cy,cz)),V((-14.34,cy,cz)),.74,dark,n=48)
        plant.tube(V((-14.348,cy,cz)),V((-14.352,cy,cz)),.432,cryo,n=40)
        for off in (-.23,0,.23):
            half=math.sqrt(.39**2-off**2)
            plant.box(V((-14.365,cy+off,cz)),X*.012,Y*.020,Z*half,belly)
            plant.box(V((-14.365,cy,cz+off)),X*.012,Y*half,Z*.019,belly)
        for radius,t,m in ((.57,.062,cryo),(.34,.036,metal),(1.28,.056,warm),(1.63,.047,plate)):
            plant.ring_x(-14.38 if radius<1.0 else -15.80,cy,cz,radius,t,m)
        for j in range(13):
            xx=-12.9+j*.47
            plant.box(V((xx,cy+sign*.21,cz+1.70)),X*.165,Y*.80,Z*.062,dark)
            plant.box(V((xx+.057,cy+sign*.21,cz+1.78)),X*.044,Y*.82,Z*.042,metal)
        for shift in (-.47,.47):
            a=V((-13.1,cy+shift,cz+1.52));b=V((-7.1,cy+shift,cz+1.52))
            plant.tube(a,b,.053,warm,n=10)
        for x in (-11.7,-8.4):
            v=V((x,cy+sign*1.78,cz+.16));plant.box(v,X*.60,Y*.07,Z*.25,dark)
            plant.box(v+Y*(sign*.09),X*.45,Y*.046,Z*.14,oxide)
        plant.box(V((-13.9,cy+sign*1.22,cz+.65)),X*.23,Y*.33,Z*.12,red if sign>0 else teal)
        # The stepped cooling cassettes, service lines and folded feet
        # sit below the pressure deck, where an orbital bus can be maintained.
        exposure=sign*Y
        def bay(x,h,angle):
            return pos(x,angle if sign==1 else math.pi-angle,.060)+exposure*h
        for x in (-5.9,-3.8,-1.7,.40):
            v=bay(x,.07,-.40)
            plant.box(v,X*.91,Y*.13,Z*.43,ink)
            plant.box(v+exposure*.16,X*.81,Y*.06,Z*.34,belly)
            for j in range(8):
                plant.box(v+exposure*.232+X*(-.64+j*.18),X*.028,Y*.025,Z*.27,metal)
        for offset in (-.15,.12):
            A=bay(1.7,.10,-.45)+Z*offset;B=bay(4.04,.10,-.45)+Z*offset
            plant.tube(A,B,.091,warm,n=10);plant.tube(A-X*.13,A,.14,dark,n=10)
        for x in (-4.55,-.63,4.77):
            anchor=bay(x,.079,-.66)
            for j in (-1,1):
                tip=anchor+exposure*.52+X*(j*.64)-Z*.20
                plant.tube(anchor+X*(j*.30)+Z*.20,tip,.053,metal,n=8)
                plant.tube(tip,anchor+X*(j*.95)-Z*.28,.048,ink,n=8)
        for x in (-8.7,-4.7,-.7,3.3):
            p=bay(x,.09,-.14);q=bay(x+2.78,.09,-.14)
            plant.tube(p,q,.038,metal,n=8)
            for t in (.03,.49,.96):
                mid=p.lerp(q,t);plant.tube(mid-exposure*.11,mid,.055,ink,n=8)
        # Lateral reaction control quads cant away from the passenger cabin.
        for x in (-12.5,8.7):
            a=pos(x,0 if sign==1 else math.pi,.11)+Z*(-.73)
            plant.box(a,X*.80,Y*.20,Z*.40,dark)
            for dx in (-.39,.39):
                v=a+X*dx+Y*(sign*.22);d=(sign*Y+.27*Z+dx*.43*X).normalized()
                plant.tube(v,v+d*.22,.15,metal,.21,n=12);plant.tube(v+d*.224,v+d*.230,.154,dark,n=12)
    # Rear airlock between cassettes is operational cargo access, in its own bay.
    for x,r,m in ((-14.31,1.83,dark),(-14.38,1.60,metal),(-14.42,1.48,ink)):
        plant.tube(V((x+.09,0,.21)),V((x,0,.21)),r,m,n=40)
    plant.ring_x(-14.47,0,.21,1.34,.09,warm)
    for y in (-.53,.53):
        plant.box(V((-14.55,y,.22)),X*.10,Y*.44,Z*.83,plate)
        plant.box(V((-14.66,y,.54)),X*.016,Y*.27,Z*.21,visor)
    for i in range(15):
        a=TAU*i/15;p=V((-14.50,1.66*math.cos(a),.21+1.66*math.sin(a)))
        plant.tube(p,p-X*.06,.057,oxide if i%4==0 else metal,n=9)
    # Physical identification, legible on the close pass. Keep lettering as
    # native glyph mesh so an unpacked project needs no separate font for playback.
    def text_at(label,body,location,width,right,up,mat):
        txt=bpy.data.curves.new(label,'FONT');txt.body=body;txt.align_x='CENTER';txt.align_y='CENTER';txt.size=1;txt.resolution_u=4
        ff=Path(__file__).resolve().parents[2]/'media/fonts/NotoSansJP-Bold.ttf'
        if ff.is_file():txt.font=bpy.data.fonts.load(str(ff),check_existing=True)
        txt.materials.append(mat);ob=bpy.data.objects.new(label,txt);col.objects.link(ob)
        dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        p=bpy.data.objects.new(label+' / painted legend',me);col.objects.link(p);p.parent=root
        ext=[v.co.x for v in me.vertices];scale=width/max(.001,max(ext)-min(ext))
        p.scale=(scale,)*3;p.location=location;p.rotation_euler=Matrix((right,up,right.cross(up))).transposed().to_euler()
        bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(txt);return p
    extra=[]
    for sign in (-1,1):
        # Labels sit on the upper shoulder; their normal shares the local
        # pressure-skin slope, so the graphic catches the same raking light.
        a=.82 if sign==1 else math.pi-.82
        P=pos(-2.6,a,.099)
        right=X if sign==-1 else -X
        up=(pos(-2.6,a+.015*sign)-pos(-2.6,a-.015*sign)).normalized()
        extra.append(text_at('L-217 / shoulder '+str(sign),'L 217',P,2.38,right,up,belly))
    extra.append(text_at('Tail departure number','217',V((-14.59,0,1.85)),.87,-Y,Z,pearl))
    meshes=[b.finish('L-217 / '+s,col,root) for b,s in ((shell,'pressure shell and individual skin panels'),(frames,'window frames, sills and pressure doors'),
            (glazing,'glazing and individual cabin lights'),(plant,'twin propulsion modules and service access'),(mark,'operator markings and boarding lamps'))]+extra
    lighting=bpy.data.collections.get('E.4 | Exterior lighting receivers')
    if lighting:
        for o in meshes:lighting.objects.link(o)
    # Additional close daylight comes from the escort vessel and the port, with
    # isolation to the tender keeping the daylight off Jupiter and the interior.
    receivers=bpy.data.collections.new('E.6 | L-217 illumination receivers');family.children.link(receivers)
    for o in meshes:receivers.objects.link(o)
    def soft(name,position,aim,diam,power,color):
        ld=bpy.data.lights.new('Tender light / '+name,'AREA');ld.shape='DISK';ld.size=diam*1000.;ld.energy=power;ld.color=color
        o=bpy.data.objects.new(ld.name,ld);col.objects.link(o);o.parent=root;o.location=position
        o.rotation_euler=(V(aim)-V(position)).to_track_quat('-Z','Y').to_euler();o.light_linking.receiver_collection=receivers
        return o
    soft('port-side working spill',(-15,22,16),(-1,0,.2),.018,.0051,(.85,.91,1.))
    soft('amber reflected engine service deck',(-15,10,-11),(-5,0,-1),.015,.0030,(1.,.56,.28))
    # Linked broad sources also serve the city-shell photographic exposure.
    for name,factor in (('E | Reflected light from port',1.40),('E | Low returning light',1.28),('E | Warm grazing',1.12)):
        light=next((l for l in bpy.data.lights if l.name.startswith(name)),None)
        if light:light.energy*=factor
    old=scene.frame_current
    # The compositor's distance veil belongs to the pressurised habitat.
    # Hold the zero factor through the outgoing shot. A 24 -> 60 fps retime
    # otherwise evaluates intermediate Bezier values on two exterior frames.
    tree=scene.compositing_node_group
    scene.frame_set(108)
    gain=next(n for n in tree.nodes if n.type=='MATH' and n.operation=='MULTIPLY')
    strength=gain.inputs[1]
    strength.default_value=0.
    strength.keyframe_insert(data_path='default_value',frame=108,group='Interior air')
    action=tree.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            if strip.type!='KEYFRAME':continue
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    if curve.data_path!=strength.path_from_id('default_value'):continue
                    for key in curve.keyframe_points:
                        if abs(key.co.x-108)<.001:key.interpolation='CONSTANT'
                    curve.update()
    cam=next(o for o in bpy.data.objects if o.type=='CAMERA' and o.name.startswith('E |'))
    scene.frame_set(1)
    # Author new native camera movement. Maintain the upper left negative space
    # for titles while the city lies on the opposite diagonal to the shuttle.
    cam.animation_data_clear();cam.data.animation_data_clear()
    def camera(t):
        eye=V((-31.75,-48.52,19.51))+V((.83,.94,-.47))*t
        focus=V((18.18,-.22,.96))+V((-.76,.0,.05))*t
        look=(focus-eye).normalized();rot=look.to_track_quat('-Z','Y')
        return eye,rot,look,rot@X,rot@Y
    for frame in range(1,109):
        t=(frame-1)/107
        eye,q,fw,rt,up=camera(t);cam.location=eye;cam.rotation_euler=q.to_euler()
        cam.data.lens=46.2+1.85*t
        cam.keyframe_insert(data_path='location',frame=frame);cam.keyframe_insert(data_path='rotation_euler',frame=frame)
        cam.data.keyframe_insert(data_path='lens',frame=frame)
    eye0,q0,F,R,U=camera(0)
    source=eye0+F*.081+R*.022-U*.0034
    # Centre of the marked 2.53 km radius hardstand on the northern apron:
    # spoke 14 / first of three bays. The ship centre remains safely above
    # the deck as the hull goes subpixel at the end of this shot.
    angle=14*TAU/32+.049+(108-58)*.0020631
    dock=V((-.122,2.53*math.cos(angle),2.53*math.sin(angle)))
    def smooth(t):
        t=max(0.,min(1.,t));return t*t*(3-2*t)
    def route(t):
        eye,q,fw,rt,up=camera(t);difference=dock-eye
        depth_at_dock=difference.dot(fw)
        width=36./(46.2+1.85*t);height=width*1440/3440
        su=.50+difference.dot(rt)/(depth_at_dock*width)
        sv=.50+difference.dot(up)/(depth_at_dock*height)
        # The first part of the pass is a normal coast. The remote leg
        # compresses transfer time without scaling the physical hull.
        depth=.085+.132*t+.44*t*t+(depth_at_dock-.657)*t**11
        u=su+(.851-su)*(1-t)**2.04
        v=sv+(.265-sv)*(1-t)+.004*math.sin(math.pi*t)
        return eye+depth*(fw+rt*((u-.50)*width)+up*((v-.50)*height))
    for f in range(1,109):
        t=(f-1)/107;P=route(t);eye,_,fw,rt,up=camera(t)
        # A coasting tender can align with the port independently
        # of the relative speed of the escort camera vehicle.
        north=(dock-eye).normalized()
        establish=(fw-rt*1.18-up*.085).normalized()
        forward=establish.lerp(north,smooth(t/.76)).normalized()
        roll=math.radians(-9.+6.*smooth(t*2.))
        top=Quaternion(forward,roll)@up
        side=top.cross(forward).normalized();top=forward.cross(side).normalized()
        root.location=P;root.rotation_mode='QUATERNION'
        rot=Matrix((forward,side,top)).transposed().to_quaternion()
        if f>1 and rot.dot(last)<0:rot.negate()
        last=rot.copy();root.rotation_quaternion=rot
        root.keyframe_insert(data_path='location',frame=f,group='North terminal approach')
        root.keyframe_insert(data_path='rotation_quaternion',frame=f,group='North terminal approach')
    root['Length metres']=31.8;root['Maximum beam metres']=12.8;root['True scale']=True
    root['Flight']='The near pass plays near real time. The remote leg is time-compressed within the same shot to reach the northern terminal at frame 108.'
    root['Berth coordinate km']=tuple(dock)
    # The new collections are part of the same existing exterior cutaway family.
    # A fallback gate keeps the flight unseen when viewing the complete timeline.
    for o in meshes+[o for o in col.objects if o.type=='LIGHT']:
        for f,hidden in ((1,False),(108,False),(109,True),(720,True)):
            o.hide_render=hidden;o.keyframe_insert(data_path='hide_render',frame=f,group='Exterior cutaway')
    scene.frame_set(old)
    print('TENDER / 31.8 m passenger flight, frames 1 to 108, surveyed northern berth.',flush=True)
    return root
