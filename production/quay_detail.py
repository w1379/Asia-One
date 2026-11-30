"""A pollarded plane tree and an ordinary parked bicycle beside the quayside.

All assets are original geometry. Modeling coordinates inside each object are
metres. The object transforms place them in the kilometre-scale habitat.
"""

def build_quay_detail():
    import math
    import random
    from array import array
    import bpy
    import numpy as np
    from mathutils import Vector

    rng=random.Random(41325)
    tau=math.tau
    sc=bpy.context.scene
    city=bpy.data.collections.get("ASIA ONE  /  CIVIL HABITAT")
    if not city:raise RuntimeError("The quay needs its habitat first.")
    if bpy.data.collections.get("06  ·  Quayside reading garden"):return
    detail=bpy.data.collections.new("06  ·  Quayside reading garden")
    city.children.link(detail)
    plant=bpy.data.collections.new("Plane tree / branch systems and palmate foliage")
    bike=bpy.data.collections.new("Promenade / a parked step-through")
    detail.children.link(plant);detail.children.link(bike)
    tree_origin=(4.8482,-.05335,-math.sqrt(16-.05335**2)+.00205)
    bike_origin=(4.8434,-.04745,-math.sqrt(16-.04745**2)+.00515)
    def mat(name,col,rough=.64,metal=.0,emit=.0):
        m=bpy.data.materials.new("Luyin / "+name);m.use_nodes=True
        m.diffuse_color=(*col,1)
        nt=m.node_tree;nt.nodes.clear()
        p=nt.nodes.new('ShaderNodeBsdfPrincipled');p.name='Principled BSDF'
        out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(p.outputs[0],out.inputs[0])
        for key,val in [('Base Color',(*col,1)),('Roughness',rough),('Metallic',metal),
                        ('Emission Color',(*col,1)),('Emission Strength',emit)]:
            p.inputs[key].default_value=val
        return m
    bark=mat("plane tree | exfoliating bark",(.33,.29,.20),.81)
    twig=mat("plane tree | young wood",(.19,.135,.071),.77)
    nt=bark.node_tree;bs=nt.nodes.get("Principled BSDF")
    tc=nt.nodes.new('ShaderNodeTexCoord')
    coord=tc.outputs["Object"]
    coarse=nt.nodes.new('ShaderNodeTexNoise');coarse.inputs["Scale"].default_value=5.8
    coarse.inputs["Detail"].default_value=2.35;coarse.inputs["Distortion"].default_value=.62
    nt.links.new(coord,coarse.inputs["Vector"])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
    patches=[(.20,(.104,.089,.056)),(.34,(.203,.207,.113)),(.44,(.322,.32,.206)),
             (.51,(.438,.402,.291)),(.576,(.32,.260,.171)),(.66,(.573,.535,.413)),
             (.76,(.684,.639,.494))]
    for i,(t,c) in enumerate(patches):
        e=ramp.color_ramp.elements[i] if i<2 else ramp.color_ramp.elements.new(t)
        e.position=t;e.color=(*c,1)
    nt.links.new(coarse.outputs["Fac"],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
    veins=nt.nodes.new('ShaderNodeTexNoise');veins.inputs["Scale"].default_value=56.
    veins.inputs["Detail"].default_value=2.2;nt.links.new(coord,veins.inputs["Vector"])
    bn=nt.nodes.new("ShaderNodeBump");bn.inputs["Strength"].default_value=.23
    bn.inputs["Distance"].default_value=.000008
    nt.links.new(veins.outputs[0],bn.inputs["Height"]);nt.links.new(bn.outputs[0],bs.inputs["Normal"])

    # The vein atlas is shared by every individual, outlined leaf. It only
    # shades the lamina; the five-lobed silhouette and longitudinal fold are 3D.
    yy,xx=np.mgrid[:128,:128];x=xx/127*2-1;y=yy/127.
    veins2=np.exp(-((xx-63.5)/(1.1+.48*(1-y)))**2)*.92
    def line(x1,y1,x2,y2,r):
        X=xx/127;Y=yy/127;dx=x2-x1;dy=y2-y1
        f=np.clip(((X-x1)*dx+(Y-y1)*dy)/(dx*dx+dy*dy),0,1)
        return np.exp(-((X-x1-dx*f)**2+(Y-y1-dy*f)**2)/(r*r))
    for side in (-1,1):
        for z,w in ((.17,.45),(.32,.32),(.51,.23),(.65,.15)):
            veins2=np.maximum(veins2,line(.5,z,.5+side*w,z+.26,.0058)*.74)
        veins2=np.maximum(veins2,line(.5,.18,.5+side*.38,.55,.008)*.96)
    g=np.random.default_rng(503)
    lamina=np.ones((128,128,4),np.float32)
    variation=.91+.15*np.sin(y*5.1+abs(x)*2.7)+g.normal(0,.055,(128,128))
    lamina[:,:,0]=np.clip(.40*variation+veins2*.25,0,1)
    lamina[:,:,1]=np.clip(.66*variation+veins2*.17,0,1)
    lamina[:,:,2]=np.clip(.225*variation+veins2*.13,0,1)
    im=bpy.data.images.new("Quay plane / palmate venation",128,128,alpha=False)
    im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(lamina.ravel());im.update();im.pack()
    golds=[(.55,.79,.35),(.33,.61,.28),(.42,.71,.28),(.71,.85,.36),(.78,.74,.30),(.51,.71,.32)]
    leaves=[]
    for i,c in enumerate(golds):
        m=mat("plane tree | leaf "+str(i+1),(.20,.32,.11),.54)
        nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
        tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im
        mix=nt.nodes.new("ShaderNodeMixRGB");mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
        mix.inputs[2].default_value=(*c,1)
        nt.links.new(tex.outputs[0],mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        bs.inputs["Subsurface Weight"].default_value=.03
        bs.inputs["Emission Strength"].default_value=.053
        nt.links.new(mix.outputs[0],bs.inputs["Emission Color"])
        trans=nt.nodes.new('ShaderNodeBsdfTranslucent');nt.links.new(mix.outputs[0],trans.inputs[0])
        mixsh=nt.nodes.new('ShaderNodeMixShader');mixsh.inputs[0].default_value=.33
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        nt.links.new(bs.outputs[0],mixsh.inputs[1]);nt.links.new(trans.outputs[0],mixsh.inputs[2])
        nt.links.new(mixsh.outputs[0],out.inputs['Surface']);leaves.append(m)
    iron=mat("U-rack / charcoal",(.065,.076,.076),.37,.62)
    silver=mat("bicycle / brushed metal",(.48,.52,.52),.32,.74)
    frame=mat("bicycle / dark persimmon enamel",(.40,.105,.041),.30,.44)
    rubber=mat("bicycle / tire and grips",(.028,.030,.027),.78)
    tan=mat("bicycle / gum sidewalls",(.283,.188,.105),.64)
    leather=mat("bicycle / worn saddle",(.109,.063,.036),.56)
    red=mat("bicycle / rear reflector",(.74,.052,.018),.37,.12,.18)
    class Mesh:
        def __init__(self):
            self.v=[];self.faces=[];self.material=[];self.ids=[];self.uv=array('f')
        def points(self,points):
            o=len(self.v);self.v.extend(tuple(p) for p in points);return o
        def face(self,ids,m,uvs=None):
            if m not in self.material:self.material.append(m)
            self.faces.append(tuple(ids));self.ids.append(self.material.index(m))
            if uvs is not None:self.uv.extend(uvs)
        def make(self,name,coll,origin,smooth=True):
            if not self.faces:return
            me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.faces,shade_flat=not smooth)
            for m in self.material:me.materials.append(m)
            me.polygons.foreach_set("material_index",self.ids)
            if self.uv:
                layer=me.uv_layers.new(name="Leaf / physical lamina",do_init=False)
                layer.uv.foreach_set("vector",self.uv)
            me.update()
            ob=bpy.data.objects.new(name,me);coll.objects.link(ob)
            ob.location=origin;ob.scale=(.001,.001,.001)
            return ob
    def tube(mesh,path,radii,material,n=9,shape=.0):
        path=[Vector(p) for p in path]
        prev=None;spin=rng.uniform(0,tau)
        for i,p in enumerate(path):
            axis=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
            ref=Vector((0,1,0)) if abs(axis.y)<.86 else Vector((1,0,0))
            side=axis.cross(ref).normalized();up=axis.cross(side).normalized()
            ring=mesh.points([p+(side*math.cos(spin+tau*j/n)+up*math.sin(spin+tau*j/n))*
                              (radii[i]*(1+shape*math.cos(tau*j/n*3+spin))) for j in range(n)])
            if prev is not None:
                for j in range(n):
                    k=(j+1)%n;mesh.face((prev+j,prev+k,ring+k,ring+j),material)
            prev=ring
        mesh.face(tuple(prev+j for j in range(n)),material)

    timber=Mesh()
    stem=[(0,0,-.04),(.02,.01,.17),(.07,.065,.65),(.02,.12,1.32),
          (.16,.20,2.13),(.15,.18,2.91),(.27,.23,3.62),(.20,.26,4.14),
          (.08,.34,4.56),(-.05,.46,4.96)]
    tube(timber,stem,[.314,.261,.211,.194,.174,.17,.155,.14,.116,.081],bark,19,.09)
    # Buttressed feet and a short, naturally angled healed pruning scar.
    for j in range(5):
        a=j*tau/5+.42;v=Vector((math.cos(a),math.sin(a),0))
        tube(timber,[v*.04+Vector((0,0,.52)),v*.21+Vector((0,0,.11)),
              v*.46+Vector((0,0,.003))],[.084,.095,.013],bark,8)
    tube(timber,[(.12,.20,2.72),(.30,.15,2.76),(.36,.13,2.82)],[.096,.064,.058],bark,11)
    # Plane leaves have three primary pointed lobes, two outer lobes and small
    # teeth. The fan converges on the petiole junction slightly below the middle.
    half=[(0,.99),(.12,.72),(.16,.74),(.17,.64),(.23,.66),(.20,.54),
          (.31,.62),(.34,.59),(.50,.72),(.45,.54),(.47,.56),(.41,.45),
          (.44,.46),(.365,.355),(.455,.37),(.49,.41),(.54,.43),
          (.50,.31),(.53,.315),(.43,.22),(.46,.23),(.298,.13),(.164,.095),(0,.154)]
    outline=half+[(-u,v) for u,v in reversed(half[1:-1])]
    # Removing alternating insignificant teeth on the smallest leaves reduces
    # geometry without turning any leaves into rectangular opacity cards.
    small_outline=[outline[j] for j in range(0,len(outline),2)]
    leaf_count=0
    def single(mesh,p,right,forward,size,shade):
        nonlocal leaf_count
        leaf_count+=1
        shape=outline if size>.155 else small_outline
        norm=right.cross(forward).normalized();fold=rng.uniform(.075,.185)
        curl=rng.uniform(-.12,.09);wide=rng.uniform(.78,1.16)
        mid=mesh.points([p+forward*size*.37+norm*size*.035])
        coords=[p+right*(u*size*wide)+forward*(v*size)+
                norm*size*(abs(u)*fold+v*v*curl+.014*math.sin(11*u+4*v)) for u,v in shape]
        start=mesh.points(coords);nu=len(shape)
        uv=[(.5+u*.90,v) for u,v in shape]
        for j in range(nu):
            k=(j+1)%nu
            mesh.face((mid,start+j,start+k),shade,(.5,.37,*uv[j],*uv[k]))
    def spray(mesh,wood,p,direction,total,brightness):
        axis=Vector(direction).normalized()
        side=axis.cross(Vector((0,0,1)))
        if side.length<.03:side=Vector((1,0,0))
        side.normalize()
        b=axis.cross(side).normalized()
        l=rng.uniform(.34,.62)
        curve=[p,p+axis*(l*.47)+Vector((0,0,.024)),p+axis*l+Vector((0,0,-.028))]
        tube(wood,curve,[.0036,.0027,.00073],twig,5)
        for j in range(total):
            t=(j+.55)/total
            org=p+axis*l*t+Vector((0,0,.03*math.sin(t*math.pi)-.025*t*t))
            # Alternate helical petioles and point individual tips towards the
            # outer surface of the tree. Near leaves have visible folded blades.
            a=j*2.34+rng.uniform(-.48,.48)
            out=(side*math.cos(a)+b*math.sin(a)*.55+axis*.34+Vector((0,0,-.37))).normalized()
            tip=org+out*rng.uniform(.032,.052)
            blade=(out*.73+axis*.34+Vector((0,0,rng.uniform(-.34,.30)))).normalized()
            horiz=blade.cross(Vector((0,0,1)))
            if horiz.length<.02:horiz=side.copy()
            horiz.normalize()
            horiz=(horiz+blade.cross(horiz)*rng.uniform(-.52,.52)).normalized()
            tint=rng.choices(range(6),[.18,.23,.24,.15 if brightness else .08,.055,.145])[0]
            single(mesh,tip,horiz,blade,rng.uniform(.105,.205),leaves[tint])
    def branch(mesh,wood,p,d,length,r,level,phase):
        d=Vector(d).normalized()
        sideways=Vector((-d.y,d.x,0)).normalized()
        bend=sideways*rng.uniform(-.15,.15)*length
        mid=p+d*length*.48+bend*.47+Vector((0,0,.09*length))
        end=p+d*length+bend+Vector((0,0,rng.uniform(-.08,.11)*length))
        tube(wood,[p,mid,end],[r,r*.75,r*.50],bark if level<=1 else twig,11 if level<2 else 6,.10 if level==0 else .025)
        if level==3:
            for k in range(6):
                frac=.14+k*.15
                org=mid.lerp(end,frac) if frac>.5 else p.lerp(mid,frac*1.7)
                a=phase+k*2.33+rng.uniform(-.40,.40)
                v=(d*.46+Vector((math.cos(a),math.sin(a),rng.uniform(-.65,.34)))).normalized()
                spray(mesh,wood,org,v,rng.randrange(7,14),r<.015)
            return
        n=3 if level==0 else (3 if level==1 else 2)
        for j in range(n):
            a=phase+j*tau/n+rng.uniform(-.52,.52)
            out=Vector((math.cos(a),math.sin(a),rng.uniform(.03,.66)))
            nd=(d*(.73 if level<2 else .51)+out*.76+Vector((0,0,.10 if level<2 else -.18))).normalized()
            point=mid.lerp(end,.42+.54*j/max(1,n-1))
            branch(mesh,wood,point,nd,length*rng.uniform(.49,.72),r*rng.uniform(.41,.60),
                   level+1,a+.49)
    # The crown has distinct scaffold limbs and voids; one long lakeside limb
    # reaches into frame and acts as a sightline without reaching the three suns.
    for j,(a,z,length,up,r) in enumerate([
        (.63,3.51,3.04,.68,.124),(2.07,4.04,2.84,.71,.111),
        (3.34,4.33,2.54,.80,.104),(4.35,3.50,2.68,.73,.109),
        (5.40,4.12,2.68,.90,.12),(1.16,4.71,2.66,1.75,.103),
        (2.66,4.31,2.70,1.59,.105)]):
        mesh=Mesh();subwood=Mesh()
        origin=Vector((.15+.055*math.cos(a),.22+.055*math.sin(a),z))
        nd=Vector((math.cos(a)*.85,math.sin(a)*.85,up))
        branch(mesh,subwood,origin,nd,length,r,0,a+.35)
        subwood.make("Plane / scaffold limbs %02d"%(j+1),plant,tree_origin)
        ob=mesh.make("Plane / leaves on scaffold %02d"%(j+1),plant,tree_origin,False)
        # Sub-degree independent movement leaves the branch junctions visually
        # attached. A slow, asynchronous cycle is visible on the promenade shot.
        for f,ang in ((121,-.009),(154,.011),(188,-.004),(219,.009),(264,-.008)):
            ob.rotation_euler.y=ang*.23*math.sin(j*1.7+.7)
            ob.rotation_euler.x=ang*.28*math.cos(j*.76+1.1)
            ob.keyframe_insert(data_path='rotation_euler',frame=f)
    timber.make("Plane / trunk, roots and healed scar",plant,tree_origin)
    # Broad reflected skylight from the open reservoir, confined to a few metres
    # of the tree. It lets the patches on the shaded bark separate at dusk.
    target=Vector(tree_origin)+Vector((0,.0002,.0051))
    light=bpy.data.lights.new("Quay / reflected skylight","AREA")
    light.shape='DISK';light.size=.008;light.energy=.000155;light.color=(.77,.86,.88)
    bounce=bpy.data.objects.new("Quay / water bounce on the plane tree",light)
    plant.objects.link(bounce);bounce.location=target+Vector((-.0063,.0054,.0037))
    bounce.rotation_euler=(target-bounce.location).to_track_quat('-Z','Y').to_euler()
    bounce.light_linking.receiver_collection=plant

    # A commuter bicycle lends a metric and domestic reference to the quay.
    # The wheel plane is nearly parallel with the image plane at f185.
    metal=Mesh();yaw=1.18
    def bp(x,y,z):return Vector((x*math.cos(yaw)-y*math.sin(yaw),
                                x*math.sin(yaw)+y*math.cos(yaw),z))
    def rod(points,r,material,n=8):
        tube(metal,[bp(*p) for p in points],([r]*len(points) if isinstance(r,float) else r),material,n)
    def ring(cx,y,cz,rad,thick,material,n=54,start=0,stop=tau):
        points=[(cx+rad*math.cos(start+(stop-start)*j/n),y,
                 cz+rad*math.sin(start+(stop-start)*j/n)) for j in range(n+1)]
        rod(points,thick,material,7)
    for cx in (-.55,.555):
        ring(cx,0,.342,.321,.0185,rubber,60)
        for yy in (-.015,.015):
            ring(cx,yy,.342,.314,.0061,tan)
            ring(cx,yy*.45,.342,.292,.0074,silver)
        rod([(cx,-.049,.342),(cx,.049,.342)],.014,silver)
        for j in range(24):
            a=tau*j/24
            rod([(cx,(-1)**j*.038,.342),(cx+.292*math.cos(a),(-1)**j*.005,.342+.292*math.sin(a))],
                .0017,silver,5)
        ring(cx,0,.342,.353,.0115,frame,30,.11,math.pi-.09)
    bb=(-.052,0,.30);seat=(-.20,0,.761);head=(.375,0,.736)
    for p0,p1,r,m in [(bb,seat,.019,frame),(bb,head,.0215,frame),(head,(.348,0,.806),.026,frame),
                       (seat,(-.232,0,.864),.013,silver)]:
        rod([p0,p1],r,m,11)
    rod([(-.19,0,.676),(-.10,0,.493),(.025,0,.492),(.348,0,.800)],.0145,frame,10)
    for side in (-1,1):
        rod([bb,(-.55,side*.052,.342),(-.192,side*.025,.690)],.0105,frame)
        rod([(.375,side*.024,.73),(.479,side*.043,.420),(.555,side*.045,.342)],.012,frame)
    rod([(.350,0,.801),(.310,0,.926),(.382,0,.98)],.014,silver)
    rod([(.28,-.245,.984),(.42,-.18,.964),(.398,0,.965),(.42,.18,.964),(.28,.245,.984)],.0108,silver)
    for side in (-1,1):
        rod([(.34,side*.22,.979),(.246,side*.254,.991)],.017,rubber)
        rod([(-.165,side*.027,.882),(-.25,side*.059,.879),(-.31,side*.052,.879)],.024,leather)
    rod([(-.334,0,.878),(-.248,0,.89),(-.131,0,.888)],[.037,.046,.019],leather,10)
    ring(-.052,-.055,.30,.080,.006,silver,32)
    rod([(-.052,-.058,.30),(.052,-.081,.218),(.052,-.148,.218)],.010,silver)
    rod([(.018,-.13,.218),(.077,-.13,.218)],.016,rubber)
    rod([(-.54,.03,.354),(-.085,.03,.345),(-.006,.03,.25),(-.54,.03,.321)],.006,iron)
    # Slim rear rack and its reflector.
    for side in (-1,1):
        rod([(-.55,side*.034,.36),(-.664,side*.066,.744),(-.35,side*.066,.744)],.0084,silver)
    rod([(-.69,-.065,.742),(-.69,.065,.742)],.010,silver)
    rod([(-.702,-.032,.719),(-.702,.032,.719)],.014,red)
    # Woven front basket, with physical rim and alternating fine uprights.
    def basket(z,l,w):
        pp=[(.55+l*math.cos(tau*j/30),w*math.sin(tau*j/30),z) for j in range(31)]
        rod(pp,.0049 if z>.90 else .0032,iron,6)
    for i in range(5):basket(.746+i*.046,.135+.014*i,.097+.012*i)
    for j in range(22):
        a=tau*j/22
        rod([(.55+.135*math.cos(a),.097*math.sin(a),.746),
             (.55+.191*math.cos(a+.11),.145*math.sin(a+.11),.93)],.0028,iron,5)
    rod([(.55,0,.342),(.59,0,.747)],.007,silver)
    # Bicycle stand follows a continuous bent stainless tube.
    rod([(-.71,.154,.008),(-.71,.154,.651),(-.69,.154,.713),(-.62,.154,.748),
         (-.16,.154,.748),(-.10,.154,.71),(-.08,.154,.651),(-.08,.154,.008)],
         .024,iron,12)
    metal.make("Promenade / step-through bicycle, basket and hoop",bike,bike_origin)
    print("QUAYSIDE plane tree:",leaf_count,"modeled leaves, seven scaffold limbs; bicycle and stand.",flush=True)
