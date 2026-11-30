"""Luyin Reservoir | passenger landing, inhabited shoreline, public bath and boat sheds.

Civil details are original. Split-level shore circulation references the architects'
Minsheng Wharf project, https://www.alya.cn/file/20220502230323691.pdf .
Local construction dimensions below are metres from X=4.826 km.
"""


def build():
    import bpy
    import bmesh
    import math
    import random
    from mathutils import Vector, Matrix

    name="V2 / Luyin public waterfront"
    if bpy.data.collections.get(name):
        return bpy.data.collections[name]
    group=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    group["architectural_reference"]="Atelier Liu Yuyang Architects, Minsheng Wharf Waterfront (2017–19). Layered public paths, steps down to water and industrial fabric."
    origin=(4.826,0,-4)
    root=bpy.data.objects.new("Waterfront / metric survey datum",None)
    group.objects.link(root);root.location=origin;root.scale=(.001,)*3
    rng=random.Random(82117)
    def shore(x):
        return -35+12*math.sin((4.826+x/1000-4.6)*4.2)
    def opposite(x):
        X=4.826+x/1000
        span=max(0,min(1,(X-3.80)/.40))*max(0,min(1,(6.57-X)/.58))
        return shore(x)+23+span*(340+75*math.sin((X-4.30)*2.8))
    def wrap(p):
        x,y,z=p
        return (x,(4000-z)*math.sin(y/4000),4000-(4000-z)*math.cos(y/4000))
    mats=[]
    def mat(n,c,metal=0,rough=.52,e=0,grit=False):
        m=bpy.data.materials.new("LUYIN 02 / "+n);m.diffuse_color=(*c,1);m.use_nodes=True
        nt=m.node_tree;nt.nodes.clear()
        b=nt.nodes.new("ShaderNodeBsdfPrincipled");out=nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(b.outputs[0],out.inputs[0])
        for k,v in (("Base Color",(*c,1)),("Metallic",metal),("Roughness",rough),
                    ("Emission Color",(*c,1)),("Emission Strength",e)):
            b.inputs[k].default_value=v
        if grit:
            nt=m.node_tree;tc=nt.nodes.new("ShaderNodeTexCoord")
            noise=nt.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=2.6;noise.inputs["Detail"].default_value=3
            nt.links.new(tc.outputs["Object"],noise.inputs[0])
            ramp=nt.nodes.new("ShaderNodeValToRGB")
            for stop,mult in zip(ramp.color_ramp.elements,[.69,1.19]):
                stop.color=tuple(min(1,val*mult) for val in c)+(1,)
            nt.links.new(noise.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],b.inputs["Base Color"])
            roughness=nt.nodes.new("ShaderNodeMapRange")
            roughness.inputs["To Min"].default_value=max(.06,rough-.13)
            roughness.inputs["To Max"].default_value=min(.95,rough+.12)
            nt.links.new(noise.outputs[0],roughness.inputs[0]);nt.links.new(roughness.outputs[0],b.inputs["Roughness"])
        mats.append(m);return len(mats)-1
    paving=[mat("wet-cut promenade granite %02d"%i,(v*.86,v*.98,v),.12,.44,0,True) for i,v in enumerate([.245,.265,.278,.292,.305,.32,.336])]
    dark=mat("oxidized gunmetal",(.040,.062,.064),.68,.37,0,True)
    aluminium=mat("bead-blasted silver",(.46,.52,.52),.72,.32)
    basalt=mat("dressed basalt",(.102,.132,.144),.08,.5,0,True)
    shell=mat("bone-grey ceramic",(.66,.64,.55),.31,.39,0,True)
    brick=mat("baked river brick",(.35,.139,.076),.03,.69,0,True)
    soffit=mat("oiled cedar coffers",(.32,.177,.09),.11,.54,0,True)
    timber=mat("weathered hardwood nosing",(.295,.199,.129),.16,.48,0,True)
    brass=mat("bronze public hardware",(.52,.347,.130),.78,.31,0,True)
    jade=mat("enamel / ferryman teal",(.041,.181,.185),.44,.37,0,True)
    rust=mat("orange anti-slip enamel",(.68,.199,.058),.29,.45)
    warm=mat("gold opal glass",(.96,.49,.185),.12,.30,2.0)
    white=mat("milk glass lantern",(.88,.846,.677),.09,.31,3.4)
    shade=mat("glazing / blue-green reflections",(.08,.183,.203),.69,.17,.045)
    letters=mat("silkscreen parchment",(.871,.838,.650),.05,.46,.42)
    black=mat("black boat rubber",(.018,.025,.025),.06,.65)
    glow=mat("occupied interior windows",(.690,.375,.169),.26,.29,1.0)
    pots=mat("pale fired porcelain",(.71,.706,.596),.11,.38)
    foliage=[mat("sedges and flooded grasses %d"%i,c,0,.75,.045) for i,c in enumerate([(.172,.257,.093),(.237,.302,.129),(.135,.215,.114),(.382,.342,.163)])]

    class Batch:
        def __init__(self,label):
            self.label=label;self.v=[];self.f=[];self.mi=[]
        def add(self,pts,polys,m):
            i=len(self.v);self.v.extend(wrap(p) for p in pts)
            self.f.extend(tuple(i+k for k in f) for f in polys);self.mi.extend([m]*len(polys))
        def face(self,pts,m):
            self.add(pts,[range(len(pts))],m)
        def done(self):
            if not self.f:return
            mesh=bpy.data.meshes.new("Luyin / "+self.label);mesh.from_pydata(self.v,[],self.f)
            used=list(dict.fromkeys(self.mi));remap={m:i for i,m in enumerate(used)}
            for m in used:mesh.materials.append(mats[m])
            mesh.polygons.foreach_set("material_index",[remap[m] for m in self.mi]);mesh.update()
            obj=bpy.data.objects.new("Luyin 02 / "+self.label,mesh);group.objects.link(obj);obj.parent=root
            return obj
    def solid(b,plan,z0,z1,m):
        n=len(plan);pts=[(x,y,z) for z in (z0,z1) for x,y in plan]
        sides=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        b.add(pts,sides,m)
    def box(b,x,y,z,X,Y,Z,m,cut=0):
        c=min(cut,(X-x)*.475,(Y-y)*.475)
        plan=([(x+c,y),(X-c,y),(X,y+c),(X,Y-c),(X-c,Y),(x+c,Y),(x,Y-c),(x,y+c)]
              if c>.001 else [(x,y),(X,y),(X,Y),(x,Y)])
        solid(b,plan,z,Z,m)
    def rod(b,one,two,w,m,n=8,w2=None):
        a,d=Vector(one),Vector(two);axis=(d-a).normalized()
        ref=Vector((0,0,1)) if abs(axis.z)<.91 else Vector((0,1,0))
        u=axis.cross(ref).normalized();v=axis.cross(u)
        circles=[u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n) for i in range(n)]
        points=[a+e*w for e in circles]+[d+e*(w if w2 is None else w2) for e in circles]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        b.add(points,faces,m)
    def beam(b,one,two,w,h,m):
        a,d=Vector(one),Vector(two);axis=(d-a).normalized();ref=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))
        u=axis.cross(ref).normalized()*w*.5;v=axis.cross(u).normalized()*h*.5
        vs=[-u-v,u-v,u+v,-u+v]
        b.add([a+i for i in vs]+[d+i for i in vs],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def strip(b,x,X,y,wide,z,m):
        b.face([(x,shore(x)+y,z),(X,shore(X)+y,z),(X,shore(X)+y+wide,z),(x,shore(x)+y+wide,z)],m)
    def light(n,pos,target,size,power,col):
        q=bpy.data.lights.new("Luyin / "+n,"AREA");q.energy=power;q.shape="DISK";q.size=size;q.color=col
        o=bpy.data.objects.new(q.name,q);group.objects.link(o);o.parent=root;o.location=wrap(pos)
        o.rotation_euler=(Vector(wrap(target))-Vector(wrap(pos))).to_track_quat("-Z","Y").to_euler()
        o.visible_volume_scatter=False
    def label(n,body,where,size,m,normal):
        data=bpy.data.curves.new(n,"FONT")
        try:
            fontname="NotoSansJP-Bold.ttf" if body.isascii() else "NotoSansSC-VF.ttf"
            from pathlib import Path
            font_path=Path(__file__).resolve().parents[2]/'media'/'fonts'/fontname
            ff=bpy.data.fonts.load(str(font_path),check_existing=True);data.font=ff
        except RuntimeError:ff=None
        data.body=body;data.size=size;data.align_x="CENTER";data.align_y="CENTER";data.resolution_u=5
        if not body.isascii():data.offset=.006*size
        data.materials.append(mats[m]);ob=bpy.data.objects.new(n,data);group.objects.link(ob)
        ob.parent=root;ob.location=wrap(where)
        front=Vector(normal).normalized();up=Vector((0,0,1));right=up.cross(front)
        ob.rotation_euler=Matrix((right,up,front)).transposed().to_euler()
        mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        p=bpy.data.objects.new("Luyin 02 / sign / "+n,mesh);group.objects.link(p);p.parent=root;p.matrix_basis=ob.matrix_basis.copy()
        bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(data)
        if ff and not ff.users:bpy.data.fonts.remove(ff)

    # B camera sits around X=4.826, Y=-45 m. The granite apron follows the true
    # circumference. Deliberately irregular course lengths avoid a tiled texture.
    pavement=Batch("hammered granite courses, drainage and brass seam marks")
    for row in range(28):
        off=-23.77+row*.84
        x=-41+(row%3)*.45
        while x<190:
            ln=rng.choice((1.10,1.31,1.47,1.76,1.97,2.08))
            strip(pavement,x,x+ln-.012,off,.831,5.174,paving[rng.choices(range(7),[4,10,18,26,23,14,5])[0]])
            x+=ln
    for x in range(-37,190,3):
        strip(pavement,x,x+2.99,-3.04,.305,5.186,basalt)
        strip(pavement,x,x+2.99,-3.05,.022,5.190,brass)
        strip(pavement,x,x+2.99,-20.89,.10,5.185,basalt)
        for j in range(13):
            a=x+j*.22
            strip(pavement,a,a+.105,-3.00,.225,5.189,dark)
    for i,x in enumerate(range(-28,174,14)):
        y=shore(x)-14.7
        box(pavement,x-.44,y-.30,5.175,x+.44,y+.30,5.196,basalt,.077)
        box(pavement,x-.409,y-.27,5.196,x+.409,y+.27,5.207,dark,.065)
        for j in range(7):
            beam(pavement,(x-.27,y-.177+j*.051,5.211),(x+.27,y-.177+j*.051,5.211),.012,.007,aluminium)
    # Ochre tactile ribs lead along the promenade, then turn to the passenger landing.
    guide=mat("ochre fired tactile pavers",(.47,.339,.164),.07,.59,0,True)
    for j in range(445):
        x=-38+j*.41
        strip(pavement,x,x+.398,-11.77,.405,5.19,guide)
        for k in range(4):
            strip(pavement,x+.038,x+.359,-11.735+.095*k,.027,5.198,timber)
    for j in range(23):
        x=23.2;y=shore(x)-11.36+j*.41
        box(pavement,x,y,5.18,x+.405,y+.397,5.191,guide)
        for k in range(4):
            box(pavement,x+.038+k*.095,y+.038,5.191,x+.065+k*.095,y+.359,5.199,timber)
    pavement.done()

    # Open the original 1.1-m barrier for the gangway; preserve the complete
    # promenade, its benches and the residents beyond this local reconstruction.
    source=bpy.data.objects.get("Luyin / shop windows, handrails, benches and residents")
    if source:
        bm=bmesh.new();bm.from_mesh(source.data)
        clip=[]
        for v in bm.verts:
            x=(v.co.x-4.826)*1000
            if -37<x<144:
                y=4000*math.atan2(v.co.y,-v.co.z)
                z=4000-1000*math.hypot(v.co.y,v.co.z)
                if abs(y-(shore(x)-1.2))<.30 and 5.30<z<6.65:clip.append(v)
        if clip:bmesh.ops.delete(bm,geom=clip,context='VERTS')
        bm.to_mesh(source.data);bm.free();source.data.update()
    railing=Batch("reservoir parapet, stainless cables and flood-wall cap")
    for i in range(80):
        x=-38+i*2.27;X=x+2.27
        if 20<x<27:continue
        y=shore(x)-1.24;Y=shore(X)-1.24
        rod(railing,(x,y,5.38),(x,y,6.58),.038,dark,10)
        box(railing,x-.09,y-.095,5.375,x+.09,y+.095,5.415,aluminium,.025)
        for k in range(4):
            h=5.56+k*.205;rod(railing,(x,y,h),(X,Y,h),.009,aluminium,6)
        beam(railing,(x,y,6.58),(X,Y,6.58),.099,.066,timber)
        if i%4==1:
            beam(railing,(x+.12,y+.05,5.36),(x+.95,y+.07,5.36),.063,.05,warm)
    railing.done()

    quay=Batch("split-level ferry landing and trussed approach")
    deck=Batch("landing boards, marine furniture and rescue equipment")
    roof=Batch("folded ferry canopy, gussets and timber soffit")
    # Approach descends gently from the quay to the passenger shelter; steps
    # descend separately to a 1.25-m-freeboard berth beside it.
    yb=shore(24)
    for j in range(28):
        t=j/28;y=yb-1.35+j*.48;z=5.29-1.18*t
        box(quay,20.35,y,z-.14,27.24,y+.47,z,basalt)
        if j%4==0:
            for x in (20.45,27.14):
                rod(quay,(x,y,z),(x,y,z+1.03),.038,dark)
    for x in (20.47,27.13):
        for off,rad,m in ((1.05,.042,timber),(.49,.022,aluminium)):
            rod(quay,(x,yb-1.35,5.29+off),(x,yb+12.1,4.11+off),rad,m,10)
    py=yb+11.0
    solid(quay,[(7,py),(46,py),(50,py+3.6),(50,py+9.2),(8,py+9.2),(5,py+6.8),(5,py+2.4)],3.60,4.11,basalt)
    for j in range(140):
        x=8+j*.27
        box(deck,x,py+.03,4.107,x+.261,py+9.0,4.147,timber)
    for x in (9,18,30,41,47):
        for yy in (py+.56,py+8.55):
            rod(quay,(x,yy,.45),(x,yy,3.7),.225,dark,12)
    # Two continuous folds, an eccentric valley gutter and exposed rafter ends.
    for a,d in [(8.5,31.8),(32.3,44.8)]:
        p0,p1,p2=py+.34,py+5.20,py+8.76
        for u,v,z1,z2 in [(p0,p1,8.11,7.33),(p1,p2,7.33,7.96)]:
            roof.face([(a,u,z1),(d,u,z1),(d,v,z2),(a,v,z2)],jade)
            roof.face([(a,v,z2-.14),(d,v,z2-.14),(d,u,z1-.14),(a,u,z1-.14)],soffit)
            beam(roof,(a,u,z1-.05),(d,u,z1-.05),.16,.25,aluminium)
            for x in [a+i*.73 for i in range(1,int((d-a)/.73))]:
                beam(roof,(x,u,z1-.18),(x,v,z2-.18),.060,.13,timber)
        for x in (a+.77,d-.77):
            rod(roof,(x,p1,4.14),(x,p1,7.23),.091,dark,12)
            for yy,zz in ((p0+.55,7.83),(p2-.48,7.73)):
                beam(roof,(x,p1,6.18),(x,yy,zz),.088,.118,aluminium)
            beam(roof,(x,p0,8.04),(x,p1,7.25),.14,.22,jade)
            beam(roof,(x,p1,7.25),(x,p2,7.88),.14,.22,jade)
        beam(roof,(a+.31,p1-.46,7.35),(d-.31,p1-.46,7.35),.105,.066,white)
    # Instrument panels, a readable station blade, segmented seats and rails.
    box(deck,9.3,py+2.0,4.15,9.99,py+4.45,6.83,jade,.08)
    box(deck,9.27,py+2.14,5.68,9.31,py+4.30,6.62,dark)
    label("service name","湖 滨 渡 口",(9.23,py+3.22,6.30),.39,letters,(-1,0,0))
    label("shuttle sign","LUYIN   /   02",(9.23,py+3.22,5.91),.202,letters,(-1,0,0))
    for x in (14,22,33,39):
        for j in range(4):
            box(deck,x,py+5.6+j*.127,4.57,x+3.15,py+5.70+j*.127,4.67,timber,.035)
        for xx in (x+.40,x+2.72):
            box(deck,xx-.055,py+5.65,4.14,xx+.055,py+6.05,4.59,dark)
    for j in range(10):
        box(quay,45.9+j*.49,py+1.1,2.13,46.42+j*.49,py+6.1,4.10-.192*j,basalt)
        box(deck,46.35+j*.49,py+1.21,4.101-.192*j,46.405+j*.49,py+5.99,4.119-.192*j,brass)
    box(quay,30,py+9.40,1.3,57,py+12.7,2.10,dark,.84)
    box(deck,30.1,py+9.49,2.10,56.9,py+12.60,2.17,timber,.80)
    for x in (31,38,50,55):
        box(deck,x-.18,py+12.43,2.17,x+.18,py+12.68,2.23,aluminium,.04)
        rod(deck,(x,py+12.55,2.21),(x,py+12.55,2.48),.076,dark,12)
        rod(deck,(x-.23,py+12.55,2.46),(x+.23,py+12.55,2.46),.072,dark,12)
    # A three-colour lifebuoy on the public handrail, mounted vertically.
    for j in range(40):
        a=j*math.tau/40;d=(j+1)*math.tau/40
        rod(deck,(20.41,yb+7.4+.36*math.cos(a),4.97+.36*math.sin(a)),
            (20.41,yb+7.4+.36*math.cos(d),4.97+.36*math.sin(d)),.074,shell if j%10<2 else rust,8)
    for b in (quay,deck,roof):b.done()

    # Double-sided enamel stop marker and a lit network map. This is on the
    # land side of the pier approach, at the standard accessible reading height.
    marker=Batch("passenger wayfinding / enamel route blade, relief map and timetable")
    mx,my=15.8,shore(15.8)-4.7
    facing=Vector((-.915,-.403,0)).normalized()
    right=Vector((-facing.y,facing.x,0))
    def sp(u,v,z):
        return (mx+right.x*u+facing.x*v,my+right.y*u+facing.y*v,z)
    def panel(u,v,z,U,V,Z,m):
        plan=[sp(u,v,z)[:2],sp(u,V,z)[:2],sp(U,V,z)[:2],sp(U,v,z)[:2]]
        solid(marker,plan,z,Z,m)
    panel(-.702,-.17,5.17,.702,.235,5.26,basalt)
    for u in (-.65,.65):
        rod(marker,sp(u,0,5.25),sp(u,0,8.63),.061,aluminium,12)
    panel(-.62,-.085,5.79,.62,.085,8.56,brass)
    panel(-.596,.087,5.84,.596,.113,8.51,jade)
    panel(-.60,.118,8.38,.60,.130,8.45,warm)
    panel(-.508,.116,6.25,.51,.135,7.44,shell)
    panel(-.49,.139,6.53,.486,.146,7.37,basalt)
    panel(-.47,.149,6.75,.46,.154,7.31,jade)
    for i,(u,z) in enumerate(((-.37,6.80),(-.17,6.89),(.02,6.89),(.18,7.11),(.35,7.19))):
        rod(marker,sp(u,.156,z),sp(u,.167,z),.037,letters,12)
        if i:
            beam(marker,sp(prev_u,.159,prev_z),sp(u,.159,z),.018,.018,letters)
        prev_u,prev_z=u,z
    for j in range(6):panel(-.38,.15,6.31+j*.033,.28-.04*(j%3),.153,6.320+j*.033,dark)
    label("boarding 02","02",sp(-.02,.135,8.09),.96,letters,facing)
    label("ferry timetable","湖滨渡口",sp(0,.14,7.65),.295,letters,facing)
    label("pier letterboard","LUYIN   FERRY",sp(.01,.14,5.98),.111,letters,facing)
    marker.done()
    light("cool reflected sign and stone",(10,-48,11.9),(17,-37.2,5.17),8.6,.00057,(.57,.77,1.0))

    # Small reservoir shuttle. Its hull has real transverse stations, chine,
    # waterline and rubbing strake; no external vehicle asset is needed.
    boat=Batch("reservoir electric shuttle / hull, wheelhouse, seats and fenders")
    cx,cy=68.7,py+24.2
    def hull_rings(stations):
        rows=[]
        for xx,beam_width,lift in stations:
            rows.append([(cx+xx,cy+k*beam_width,z+lift) for k,z in
                         [(-.97,2.23),(-1,1.75),(-.92,1.15),(-.61,.54),(.61,.54),(.92,1.15),(1,1.75),(.97,2.23)]])
        for a,b in zip(rows,rows[1:]):
            for j in range(7):boat.face([a[j],b[j],b[j+1],a[j+1]],shell if j in (0,6) else jade)
            boat.face([a[-1],b[-1],b[0],a[0]],basalt)
        boat.face(rows[-1],shell);boat.face(list(reversed(rows[0])),jade)
        for side,idx in ((-1,0),(1,7)):
            for a,b in zip(rows,rows[1:]):
                rod(boat,a[idx],b[idx],.068,black,8)
    hull_rings([(-11.1,.07,.35),(-9.5,1.29,.22),(-7.1,2.39,.05),(-3.9,2.58,0),
                (4.8,2.58,0),(8.8,2.37,0),(10.30,1.96,.07),(10.6,1.57,.12)])
    solid(boat,[(cx-7.14,cy-.86),(cx-5.88,cy-2.02),(cx+7.62,cy-2.02),
                (cx+8.60,cy-1.52),(cx+8.60,cy+1.52),(cx+7.62,cy+2.02),(cx-5.88,cy+2.02),(cx-7.14,cy+.86)],2.23,2.81,shell)
    for side in (-1,1):
        y=cy+side*1.99
        for j in range(7):
            x=cx-5.38+j*1.8
            box(boat,x,y-.030,2.85,x+1.63,y+.030,4.28,glow if j in (2,5) else shade,.025)
            box(boat,x-.092,y-.053,2.82,x+.015,y+.053,4.34,aluminium)
            if j in (1,3,5):
                box(boat,x+.22,y-side*.29-.03,3.91,x+1.33,y-side*.29+.03,4.05,warm)
            box(boat,x+.25,cy+side*1.24-.19,2.72,x+1.16,cy+side*1.24+.19,2.91,soffit,.075)
        for j in range(4):
            x=cx-5.5+j*3.8
            rod(boat,(x,y+side*.45,2.38),(x-.20,y+side*.57,1.62),.105,black,10)
    for side in (-1,1):
        boat.face([(cx-5.90,cy+2.0*side,2.82),(cx-7.16,cy+.86*side,2.82),
                   (cx-6.61,cy+.86*side,4.25),(cx-5.62,cy+1.99*side,4.28)],shade)
    boat.face([(cx-7.15,cy-.86,2.81),(cx-7.15,cy+.86,2.81),(cx-6.60,cy+.86,4.25),(cx-6.60,cy-.86,4.25)],shade)
    solid(boat,[(cx-6.8,cy-.94),(cx-5.76,cy-2.18),(cx+8.02,cy-2.18),
                (cx+8.75,cy-1.54),(cx+8.75,cy+1.54),(cx+8.02,cy+2.18),(cx-5.76,cy+2.18),(cx-6.8,cy+.94)],4.27,4.52,shell)
    for x in (cx-.7,cx+3.1):
        box(boat,x-.75,cy-.68,4.52,x+.75,cy+.68,4.83,jade,.14)
        for j in range(7):box(boat,x-.57,cy-.49+j*.15,4.83,x+.57,cy-.454+j*.15,4.85,dark)
    for yy in (-1.69,1.69):
        rod(boat,(cx-5.7,cy+yy,4.44),(cx-5.7,cy+yy,4.67),.054,aluminium)
        box(boat,cx-5.78,cy+yy-.10,4.63,cx-5.62,cy+yy+.10,4.75,warm,.04)
    for sy in (-1,1):
        for a,b in ((-5.5,-1.8),(-1.6,2.2),(2.4,6.2)):
            beam(boat,(cx+a,cy+sy*2.46,2.47),(cx+b,cy+sy*2.46,2.47),.075,.13,brass)
    # The helmsman's raised forward cabin clears the top of the quay wall.
    box(boat,cx-5.8,cy-1.62,4.51,cx-1.8,cy+1.62,4.79,shell,.33)
    box(boat,cx-5.60,cy-1.43,4.79,cx-1.92,cy+1.43,5.80,shade,.23)
    for side in (-1,1):
        for dx in (-5.27,-4.03,-2.62):
            box(boat,cx+dx,cy+side*1.42-.037,4.78,cx+dx+.075,cy+side*1.42+.037,5.83,aluminium)
        box(boat,cx-5.28,cy+side*1.44-.010,5.50,cx-2.34,cy+side*1.44+.010,5.64,glow)
    box(boat,cx-5.86,cy-1.66,5.80,cx-1.67,cy+1.66,5.99,shell,.29)
    rod(boat,(cx-1.98,cy,5.96),(cx-1.98,cy,7.27),.052,dark)
    rod(boat,(cx-1.98,cy-.58,6.77),(cx-1.98,cy+.58,6.77),.041,aluminium)
    rod(boat,(cx-1.98,cy,7.27),(cx-1.98,cy,7.42),.063,white)
    shuttle=boat.done()
    for f,ofs in ((1,(0,0,0)),(121,(0,0,.015)),(189,(3.5,.45,-.005)),(264,(7.7,1.1,.018)),(576,(7.7,1.1,.018))):
        shuttle.location=ofs;shuttle.keyframe_insert(data_path="location",frame=f)
    for x in (13,35):light("landing downwash",(x,py+4.6,7.1),(x,py+1.4,3.8),2.4,.0007,(1,.69,.43))
    light("shuttle berth reflection",(cx+2,cy-2.9,3.78),(cx,cy-5,.86),2.9,.00065,(.94,.69,.42))

    # The near market frontage is a setback roadside tea stall, leaving the
    # old plane tree and parked bicycle free on the public side of the path.
    shop=Batch("promenade tea counters, brick privacy screens and cedar seating")
    for x,width in ((49,11.6),(62.2,15.3),(79,9.8)):
        y=-56.5
        box(shop,x-1.12,y+.62,2.06,x+width+.89,shore(x)-23.1,5.155,paving[0],.40)
        for q in range(int(width/.69)):
            xx=x+.15+q*.69
            box(shop,xx,y+.72,5.155,xx+.677,shore(xx)-23.0,5.17,paving[3])
        box(shop,x,y-10.0,2.02,x+width,y+1,5.17,basalt,.36)
        box(shop,x+.33,y-7.2,5.17,x+width-.32,y-6.81,8.61,brick)
        box(shop,x+.35,y-6.9,5.17,x+.59,y-.95,8.61,brick)
        box(shop,x+width-.57,y-6.9,5.17,x+width-.36,y-.95,8.61,brick)
        box(shop,x,y-7.37,8.58,x+width,y+.76,8.77,aluminium,.18)
        box(shop,x,y-7.37,8.77,x+width,y+.76,8.95,jade,.18)
        box(shop,x+.72,y-1.85,5.17,x+width-.65,y-.74,6.16,soffit,.06)
        box(shop,x+.62,y-1.96,6.15,x+width-.55,y-.65,6.25,shell,.09)
        for q in range(5):
            xx=x+1.2+q*(width-2.4)/4
            rod(shop,(xx,y+.40,5.18),(xx,y+.40,8.59),.054,dark,10)
            lampy=y-2.01
            rod(shop,(xx,lampy,8.53),(xx,lampy,8.12),.012,dark,6)
            rod(shop,(xx,lampy,8.12),(xx,lampy,7.93),.135,white,12,.238)
        for q in range(int(width/.32)):
            xx=x+.18+q*.32
            box(shop,xx,y-.6,8.94,xx+.12,y+.78,9.02,soffit)
        for q in range(int((width-1.5)/.82)):
            xx=x+.70+q*.82
            depth=.49+.26*(1+math.sin(q*.47))
            shop.face([(xx,y+.47,8.56),(xx+.79,y+.47,8.56),(xx+.78,y+.49,8.56-depth),
                       (xx+.41,y+.56,8.49-depth),(xx+.02,y+.50,8.55-depth)],timber if q%5==1 else soffit)
        for q in range(9):
            xx=x+1+q*(width-2)/9
            rod(shop,(xx,y-1.29,6.25),(xx,y-1.29,6.40),.092,pots,12,.061)
        for t in range(5):
            xx=x+.82+t*(width-1.6)/5
            box(shop,xx,y-6.62,6.30,xx+1.30,y-6.10,6.42,timber)
            box(shop,xx,y-6.53,7.13,xx+1.30,y-6.1,7.23,timber)
            for level in (6.42,7.23):
                for k in range(4):
                    ix=xx+.12+k*.26
                    rod(shop,(ix,y-6.31,level),(ix,y-6.31,level+.32),.087,(rust,pots,jade,brass)[k],10,.072)
        light("tea stall lantern bounce",(x+width*.47,y-2.5,8.4),(x+width*.46,y,5.35),3.2,.0011,(1,.59,.32))
    label("tea station","茶   水   铺",(54.8,-55.72,8.78),.33,letters,(0,1,0))
    shop.done()

    garden=Batch("reed beds, ginkgo saplings, curbs and slatted garden seats")
    for i,(x,y,length) in enumerate([(14,-54.9,7),(27,-54.7,5.0),(38,-54.7,6),(97,-54,9),(126,-53,12)]):
        box(garden,x,y-2.3,2.05,x+length,y+.40,4.91,basalt,.31)
        box(garden,x+.12,y-2.20,4.90,x+length-.12,y+.25,4.99,soffit,.22)
        box(garden,x,y+.23,4.99,x+length,y+.54,5.48,basalt,.11)
        for j in range(4):
            box(garden,x+.08,y+.18+j*.095,5.47,x+length-.08,y+.26+j*.095,5.55,timber,.028)
        for _ in range(int(length*18)):
            xx=rng.uniform(x+.2,x+length-.2);yy=rng.uniform(y-2.04,y+.09);zz=4.99
            for j in range(rng.randrange(4,8)):
                a=rng.random()*math.tau;h=rng.uniform(.26,.83);dx,dy=math.cos(a),math.sin(a)
                garden.face([(xx-.015*dy,yy+.015*dx,zz),(xx+.015*dy,yy-.015*dx,zz),
                             (xx+dx*h*.27,yy+dy*h*.27,zz+h*.72),(xx+dx*h*.52,yy+dy*h*.52,zz+h)],rng.choice(foliage))
    garden.done()

    # Across the water: a 175-m row of six unequal boat sheds, a sawtooth public
    # hall and the stepped bank in front. This stops before the market at X=5.35.
    distant=Batch("opposite shore / boat workshops, public hall and bank stairs")
    for start,length,hgt,bays in ((-14,53,9.2,6),(46,33,7.7,5),(84,46,11.6,6),
                                  (147,74,15.8,8),(227,56,10.6,7),(300,68,12.2,8),(389,71,9.1,7)):
        yy=opposite(start+length*.5)
        for i in range(8):
            y=yy-7+i*1.39
            box(distant,start,y,.63,start+length,y+1.39,1.2+i*.42,(basalt,timber,basalt,basalt)[i%4])
        y=yy+7.8
        box(distant,start,y,2,start+length,y+18.6,4.27,basalt)
        box(distant,start+.3,y+14.1,4.23,start+length-.3,y+17.9,hgt+1.0,brick)
        box(distant,start,y+.3,4.26,start+.52,y+17.6,hgt+.24,shell)
        box(distant,start+length-.52,y+.3,4.26,start+length,y+17.6,hgt+.24,shell)
        bay=length/bays
        for i in range(bays):
            x=start+i*bay
            box(distant,x+.10,y+.55,4.24,x+.49,y+13.0,hgt+.04,dark)
            for j in range(3):
                xx=x+.56+j*(bay-.65)/3
                pane_m=(glow,warm,shade,shade,glow,shell)[(i*5+j+start)%6]
                box(distant,xx,y+.78,4.73,xx+(bay-.8)/3,y+.88,hgt-.5,pane_m)
                box(distant,xx+.27,y+3.23,4.67,xx+.43,y+3.54,hgt-.45,brick)
                for k in range(3):
                    pos=xx+.14+k*(bay-.9)/9
                    box(distant,pos,y+.63,4.70,pos+.092,y+.84,hgt-.45,aluminium)
            beam(distant,(x+.46,y+.66,hgt-2.2),(x+bay-.30,y+.66,hgt-2.2),.13,.20,dark)
            beam(distant,(x,y-.60,4.54),(x+bay,y-.60,4.54),.36,.26,timber)
            # The north-light monitors expose a glazed vertical clerestory.
            roofz=hgt+.36
            distant.face([(x,y-.65,roofz),(x+bay-.10,y-.65,roofz+2.1),
                          (x+bay-.10,y+18.7,roofz+2.1),(x,y+18.7,roofz)],jade if i%3 else aluminium)
            distant.face([(x+bay-.10,y-.65,roofz),(x+bay-.10,y+18.7,roofz),
                          (x+bay-.10,y+18.7,roofz+2.1),(x+bay-.10,y-.65,roofz+2.1)],shade)
            for side in (y-.65,y+18.7):
                beam(distant,(x,side,roofz),(x+bay-.10,side,roofz+2.1),.15,.34,shell)
            for k in (1,2):
                rod(distant,(x+bay*k/3,y-.55,3.99),(x+bay*k/3,y-.55,4.68),.051,dark,7)
            if i%2==1:
                beam(distant,(x+.67,y+.4,hgt-.38),(x+bay-.7,y+.40,hgt-.38),.14,.19,warm)
        if hgt>14:
            for k in range(3):
                x=start+5+k*23
                box(distant,x,y+16.6,hgt,x+2.2,y+18.4,hgt+9.5,brick)
                box(distant,x-.14,y+16.44,hgt+9.1,x+2.34,y+18.55,hgt+9.68,aluminium)
    # Working maintenance derricks mark the civic boatyard against the dense city beyond.
    for x,H in ((290,23.4),(409,29.6)):
        y=opposite(x)-.6
        for dx in (-4.2,4.2):
            beam(distant,(x+dx,y-3.5,4.2),(x+dx*.63,y,H-4),.51,.65,rust)
            beam(distant,(x+dx,y+4.3,4.2),(x+dx*.63,y,H-4),.51,.65,rust)
            beam(distant,(x+dx*.84,y-1.9,H*.45),(x+dx*.84,y+2.51,H*.45),.33,.38,dark)
        box(distant,x-3.9,y-2.8,H-4.3,x+3.9,y+3.0,H-3.36,basalt)
        box(distant,x-2.18,y-.46,H-3.35,x+.12,y+2.40,H-.40,jade,.23)
        box(distant,x-2.20,y-.52,H-2.61,x+.07,y-.43,H-.80,glow)
        a=Vector((x,y+.7,H-3.27));z=Vector((x+12.6,y-23.8,H+10.3))
        side=Vector((1.39,.735,0))
        for off in (-1.,1.):
            beam(distant,a+side*off,z+side*off*.63,.29,.33,rust)
            beam(distant,a+side*off+Vector((0,0,2.12)),z+side*off*.63+Vector((0,0,1.0)),.19,.24,rust)
            for k in range(9):
                t=k/9;u=(k+1)/9
                P=a.lerp(z,t)+side*off*(1-.37*t)
                Q=a.lerp(z,u)+side*off*(1-.37*u)
                if k%2:P.z+=2.12-1.12*t
                else:Q.z+=2.12-1.12*u
                beam(distant,P,Q,.115,.15,aluminium)
        rod(distant,z,(z.x,z.y,6.2),.035,dark,8)
    distant.done()

    # Isolate the reservoir shading here, leaving the eight other city basins
    # independently adjustable. Ripple lengths are measured in world metres.
    reservoir=bpy.data.objects.get("Luyin / contoured reservoir, quay and promenade")
    if reservoir:
        old=bpy.data.materials.get("City / Reservoir / low wind")
        for slot in reservoir.material_slots:
            if slot.material!=old or old is None:continue
            water=old.copy();water.name="LUYIN 02 / jade water, crossed wind ripples";slot.material=water
            nt=water.node_tree;nt.nodes.clear();out=nt.nodes.new("ShaderNodeOutputMaterial")
            bs=nt.nodes.new("ShaderNodeBsdfPrincipled");nt.links.new(bs.outputs[0],out.inputs[0])
            bs.inputs["Base Color"].default_value=(.029,.114,.123,1)
            bs.inputs["Metallic"].default_value=.16;bs.inputs["IOR"].default_value=1.333
            bs.inputs["Roughness"].default_value=.13;bs.inputs["Specular IOR Level"].default_value=.53
            bs.inputs["Coat Weight"].default_value=.31;bs.inputs["Coat Roughness"].default_value=.10
            bs.inputs["Emission Color"].default_value=(.018,.045,.050,1);bs.inputs["Emission Strength"].default_value=.09
            geo=nt.nodes.new("ShaderNodeNewGeometry");met=nt.nodes.new("ShaderNodeVectorMath");met.operation="SCALE"
            met.inputs[3].default_value=1000;nt.links.new(geo.outputs["Position"],met.inputs[0])
            drift=nt.nodes.new("ShaderNodeVectorMath");drift.operation="ADD";nt.links.new(met.outputs[0],drift.inputs[0])
            for f,t in ((1,0),(576,3.8)):
                drift.inputs[1].default_value=(t,t*.37,0);drift.inputs[1].keyframe_insert(data_path="default_value",frame=f)
            rotate=nt.nodes.new("ShaderNodeVectorRotate");rotate.rotation_type='Z_AXIS';rotate.inputs['Angle'].default_value=.55
            nt.links.new(drift.outputs[0],rotate.inputs['Vector'])
            waves=[]
            for axis,scale,distort in (('X',.27,4.8),('Y',.74,6.6)):
                tex=nt.nodes.new("ShaderNodeTexWave");tex.wave_type='BANDS';tex.bands_direction=axis
                tex.inputs["Scale"].default_value=scale;tex.inputs["Distortion"].default_value=distort
                tex.inputs["Detail"].default_value=3;tex.inputs["Detail Scale"].default_value=.63
                nt.links.new(rotate.outputs[0],tex.inputs[0]);waves.append(tex)
            blend=nt.nodes.new("ShaderNodeMixRGB");blend.inputs[0].default_value=.27
            nt.links.new(waves[0].outputs[0],blend.inputs[1]);nt.links.new(waves[1].outputs[0],blend.inputs[2])
            bump=nt.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.76;bump.inputs["Distance"].default_value=.000040
            nt.links.new(blend.outputs[0],bump.inputs["Height"]);nt.links.new(bump.outputs[0],bs.inputs["Normal"])
            break
    return group
