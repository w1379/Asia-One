"""Edition II | Luyin's public rain garden and riparian trees.

Run after waterfront.build(). Botanical sources and licence details are in
media/quay_gardens/SOURCES.md. All source atlas images used here are packed.
"""


def build():
    from pathlib import Path
    import math
    import random
    import bpy
    import bmesh
    from mathutils import Vector
    import numpy as np

    ROOT=Path(__file__).resolve().parents[2]
    scene=bpy.context.scene
    parent=bpy.data.collections["V2 / Luyin public waterfront"]
    name="V2 / Quay gardens and planted embankment"
    if name in bpy.data.collections:return bpy.data.collections[name]
    group=bpy.data.collections.new(name);parent.children.link(group)
    group["botanical_credits"]="Poly Haven CC0: Tree Small 02 by Rico Cilliers; Grass Medium 01 photographed by Rob Tuytel, modelled by Rico Cilliers. Willow branch systems and civil landscape original."
    group["units"]="The garden datum uses metres relative to X=4.826 km. The habitat uses kilometres."
    root=bpy.data.objects.new("Garden | arc survey, metres",None)
    root.location=(4.826,0,-4);root.scale=(.001,)*3;group.objects.link(root)
    rng=random.Random(369944)
    def sub(s):
        c=bpy.data.collections.new(s);group.children.link(c);return c
    linked=sub("Garden | specimen trees and riparian rows")
    terraces=sub("Garden | inhabited garden terrace")
    meadow=sub("Garden | linked meadow and marginal plants")
    def wrap(x,y,z):
        return (x,(4000-z)*math.sin(y/4000),4000-(4000-z)*math.cos(y/4000))
    def smooth(x):
        x=max(0,min(1,x));return x*x*(3-2*x)
    def shore(x):return -35+12*math.sin((4.826+x*.001-4.6)*4.2)
    def edge(x):return shore(x)-23.90
    def farbank(x):
        X=4.826+x*.001
        return shore(x)+23+max(0,min(1,(X-3.80)/.40))*max(0,min(1,(6.57-X)/.58))*(340+75*math.sin((X-4.3)*2.8))
    def contour(x,d):
        # Level with the 5.17 m quay at d=0, then fall to the original park
        # lawn at 2 m. The gently raised café forecourt spans the whole entrance.
        plateau=smooth((x-31)/18)*(1-smooth((x-90)/19))
        offset=d-(1.0+13.5*plateau)
        base=5.145-3.12*smooth(offset/22.8)
        micro=.14*math.sin(x*.071+d*.22)*math.sin(d*.125)*smooth((d-1)/5)*(1-plateau)
        height=base+micro
        # The rock cut runs beneath the seating and stair treads. It meets a
        # continuous planted sill at their feet instead of burying the seats.
        if -7.6<x<46 or 97<x<125:
            across=(smooth((x+7.6)/1.5)*(1-smooth((x-44.6)/1.4)) if x<60
                    else smooth((x-97)/2)*(1-smooth((x-123.2)/1.8)))
            stair=(13.5<x<19.4) or (29.8<x<34.5)
            depth=6.98 if stair else 4.51
            slope=.184 if stair else .260
            influence=across*smooth((d-.70)/.45)*(1-smooth((d-depth)/2.7))
            cut=5.08-slope*min(max(d-1.0,0),depth-1.0)
            height+=min(0,cut-height)*influence
        return height
    def ground(x,y):
        d=edge(x)-y
        if -43<=x<=227 and 0<=d<=36:
            return contour(x,d)
        return 2.02
    def add_ob(n,data,collection,x,y,z,scale=(1,1,1),angle=0):
        o=bpy.data.objects.new(n,data);collection.objects.link(o);o.parent=root
        o.location=wrap(x,y,z);o.rotation_euler=(y/4000,0,angle);o.scale=scale
        return o

    # The legacy mesh consists of discrete 660-vertex surveyed trees, each
    # beginning with a ten-vertex trunk. Select whole trees on their root,
    # so polygonal foliage and stray twigs cannot survive at the boundary.
    old=bpy.data.objects["Luyin / riparian planting and street trees"]
    mesh=old.data
    if len(mesh.vertices)%660:
        raise ValueError("Unexpected survey tree topology; refusing an imprecise removal.")
    coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get("co",coords);verts=coords.reshape(-1,660,3)
    selected=[];locations=[]
    for i,t in enumerate(verts):
        cx,cy,cz=t[:5].mean(axis=0)
        x=(float(cx)-4.826)*1000;y=4000*math.atan2(float(cy),-float(cz))
        near=-55<x<845 and -175<y<shore(x)-24
        far=-60<x<498 and farbank(x)-8<y<farbank(x)+103
        if not (near or far):continue
        selected.append(i)
        height=float(np.max(4000-1000*np.hypot(t[:,1],t[:,2]))-2)
        locations.append((x,y,max(6,min(16,height)),near))
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    erase=[bm.verts[i*660+k] for i in selected for k in range(660)]
    if erase:bmesh.ops.delete(bm,geom=erase,context="VERTS")
    bm.to_mesh(mesh);bm.free();mesh.update()
    group["legacy_complete_trees_removed"]=len(selected)
    # The single hand-modelled plane occupies the new specimen pit. The bicycle
    # has its own collection and remains visible.
    plane=bpy.data.collections.get("Plane tree / branch systems and palmate foliage")
    if plane:plane.hide_render=True;plane.hide_viewport=True
    beds=next((o for o in bpy.data.objects if o.name.startswith("Luyin 02 / reed beds,")),None)
    if beds:
        # It already carries an exterior-cut animation in a saved integrated
        # scene; removing its owned garden mesh prevents animation resurrection.
        bpy.data.objects.remove(beds,do_unlink=True)

    assetdir=ROOT/"media"/"quay_gardens"
    atlas_bytes=0
    def append_meshes(asset,ids):
        nonlocal atlas_bytes
        folder=assetdir/asset;path=folder/(asset+"_1k.blend")
        existing=set(bpy.data.images)
        with bpy.data.libraries.load(str(path),link=False) as (inc,out):
            if any(n not in inc.objects for n in ids):raise ValueError("Missing native LOD in "+asset)
            out.objects=list(ids)
        models={}
        for n,o in zip(ids,out.objects):
            models[n]=o.data
            bpy.data.objects.remove(o,do_unlink=True)
        for im in set(bpy.data.images)-existing:
            if im.source!="FILE":continue
            src=folder/"textures"/Path(im.filepath.replace("\\","/")).name
            if not src.exists():raise FileNotFoundError(src)
            im.filepath=str(src)
            if not im.packed_file:
                im.pack()
            if not im.packed_file:raise ValueError("Could not pack "+str(src))
            im.filepath=bpy.path.relpath(str(src),start=str(ROOT/"scenes"))
            atlas_bytes+=src.stat().st_size
        return models
    wild=append_meshes("tree_small_02",["tree_small_02_LOD1"])["tree_small_02_LOD1"]
    gt=["grass_medium_01_large_"+n+"_LOD1" for n in "abc"]
    gt+=["grass_medium_01_mid_"+n+"_LOD1" for n in "ab"]
    grasses=list(append_meshes("grass_medium_01",gt).values())
    group["packed_source_texture_bytes"]=atlas_bytes

    mats=[]
    def material(n,c,r=.72,e=.018,metal=0):
        m=bpy.data.materials.new("Garden / "+n);m.diffuse_color=(*c,1);m.use_nodes=True
        nt=m.node_tree;nt.nodes.clear();bs=nt.nodes.new("ShaderNodeBsdfPrincipled")
        out=nt.nodes.new("ShaderNodeOutputMaterial");nt.links.new(bs.outputs[0],out.inputs[0])
        for k,v in (("Base Color",(*c,1)),("Roughness",r),("Emission Color",(*c,1)),
                    ("Emission Strength",e),("Metallic",metal)):
            bs.inputs[k].default_value=v
        mats.append(m);return len(mats)-1,bs
    def variation(bs,c,stretch,scale):
        nt=bs.id_data;geo=nt.nodes.new("ShaderNodeTexCoord")
        mul=nt.nodes.new("ShaderNodeVectorMath");mul.operation="MULTIPLY";mul.inputs[1].default_value=stretch
        nt.links.new(geo.outputs["Object"],mul.inputs[0]);no=nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(mul.outputs[0],no.inputs[0]);no.inputs["Scale"].default_value=scale;no.inputs["Detail"].default_value=3.12
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        for item,fac in zip(ramp.color_ramp.elements,(.56,1.28)):
            item.color=tuple(min(1,val*fac) for val in c)+(1,)
        nt.links.new(no.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
    soil_c=(.130,.138,.074);soil,bs=material("mulched river soil",soil_c,.90);variation(bs,soil_c,(1,1,1),2.6)
    turf_c=(.148,.204,.083);turf,bs=material("mixed grasses / living lawn",turf_c,.88);variation(bs,turf_c,(1,1,1),3.8)
    grav_c=(.273,.279,.227);gravel,bs=material("washed granite screenings",grav_c,.79);variation(bs,grav_c,(1,1,1),7)
    stone_c=(.352,.365,.326);stone,bs=material("light split-granite steps",stone_c,.54);variation(bs,stone_c,(1,1,1),4)
    nosing,bs=material("bronze weatherstrip",(.43,.310,.157),.36,.015,.58)
    wood_c=(.306,.186,.092);wood,bs=material("timber bench seat",wood_c,.54);variation(bs,wood_c,(.2,3.4,3.8),3)
    bark_c=(.176,.145,.102);bark,bs=material("willow / furrowed bark",bark_c,.88);variation(bs,bark_c,(8.0,8.0,.8),2)
    twig,_=material("willow / slender olive shoots",(.166,.213,.082),.75)
    leaves=[]
    for i,c in enumerate(((.148,.258,.103),(.212,.311,.112),(.123,.225,.097),(.267,.332,.136),(.296,.318,.151))):
        mi,bs=material("willow / lanceolate leaf "+str(i+1),c,.60,.035)
        bs.inputs["Subsurface Weight"].default_value=.042
        nt=bs.id_data;leafside=nt.nodes.new("ShaderNodeNewGeometry");mix=nt.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value=(*c,1);mix.inputs[2].default_value=(c[0]*1.18,c[1]*1.15,c[2]*1.19,1)
        nt.links.new(leafside.outputs["Backfacing"],mix.inputs[0]);nt.links.new(mix.outputs[0],bs.inputs["Base Color"])
        leaves.append(mi)
    fern_m=[material("wood fern / pinnae "+str(i),c,.76,.03)[0] for i,c in enumerate(((.13,.233,.082),(.204,.275,.106),(.166,.256,.091)))]

    class Geometry:
        def __init__(self):
            self.v=[];self.f=[];self.m=[]
        def add(self,points,faces,index):
            n=len(self.v);self.v.extend(tuple(p) for p in points);self.f.extend(tuple(n+j for j in p) for p in faces);self.m.extend([index]*len(faces))
        def face(self,points,index):
            self.add(points,[tuple(range(len(points)))],index)
        def make(self,label):
            mesh=bpy.data.meshes.new(label);mesh.from_pydata(self.v,[],self.f)
            ids=list(dict.fromkeys(self.m));lookup={m:j for j,m in enumerate(ids)}
            for k in ids:mesh.materials.append(mats[k])
            mesh.polygons.foreach_set("material_index",[lookup[v] for v in self.m]);mesh.update()
            return mesh
    def tube(g,path,rads,mat,n=7):
        path=[Vector(p) for p in path];o=len(g.v);last=None
        for j,p in enumerate(path):
            axis=(path[min(j+1,len(path)-1)]-path[max(j-1,0)]).normalized()
            ref=Vector((0,0,1)) if abs(axis.z)<.88 else Vector((0,1,0))
            u=axis.cross(ref).normalized();v=axis.cross(u)
            if last is not None and u.dot(last)<0:u.negate();v.negate()
            last=u;rad=rads[j] if isinstance(rads,(tuple,list)) else rads
            g.v.extend(tuple(p+(u*math.cos(a*math.tau/n)+v*math.sin(a*math.tau/n))*rad) for a in range(n))
            if j:
                b=o+n*(j-1)
                g.f.extend((b+k,b+(k+1)%n,b+(k+1)%n+n,b+k+n) for k in range(n));g.m.extend([mat]*n)
    def flat(g,pts,mi):
        g.face([wrap(*p) for p in pts],mi)
    def box(g,x,y,z,X,Y,Z,mat):
        p=[wrap(u,v,w) for w in (z,Z) for u,v in ((x,y),(X,y),(X,Y),(x,Y))]
        g.add(p,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    earth=Geometry();civil=Geometry()
    # Continuous triangulated shoulders fill the old three-metre open cut.
    xs=sorted(set(list(range(-47,232,3))+[-7.6,-6,13.5,19.4,29.8,34.5,44.6,46,97,99,123.2,125]))
    dd=(-.15,.5,1.02,1.17,2.0,2.84,3.67,4.5,5.6,6.3,7.1,8.4,10.6,13.4,16.5,20.5,25,30,35.5)
    for x,X in zip(xs,xs[1:]):
        for d,D in zip(dd,dd[1:]):
            m=turf if d>3.0 else soil
            zz=[(u,edge(u)-v,contour(u,v)) for u,v in ((x,D),(X,D),(X,d),(x,d))]
            flat(earth,zz[:3],m);flat(earth,[zz[0],zz[2],zz[3]],m)
    for i in range(122):
        a=-42+i*2.16;b=a+2.15
        # Setts spread the transition between flush granite and garden soil.
        d=.74
        corners=[(u,edge(u)-depth,contour(u,depth)+.022) for u,depth in ((a,d),(b,d),(b,.02),(a,.02))]
        flat(civil,corners,gravel)
    # Broad granite sitting steps with timber slats beside
    # the waterfront, and a level, threshold-free connection into the tea court.
    for x,X in ((-6,13.5),(19.4,29.8),(34.5,44.6),(99,123.2)):
        for k in range(4):
            d0=1.16+k*.83;d1=d0+.84
            h=5.14-k*.215
            for xx in np.arange(x,X,1.42):
                end=min(X,xx+1.41)
                y0=edge(xx);y1=edge(end)
                pts=[(xx,y0-d1,h),(end,y1-d1,h),(end,y1-d0,h),(xx,y0-d0,h)]
                flat(civil,pts,stone)
                flat(civil,[(xx,y0-d1,h-.222),(end,y1-d1,h-.222),(end,y1-d1,h),(xx,y0-d1,h)],stone)
                if k==0:
                    flat(civil,[(xx+.04,y0-d1+.025,h+.008),(end-.04,y1-d1+.025,h+.008),
                                (end-.04,y1-d1+.060,h+.008),(xx+.04,y0-d1+.060,h+.008)],nosing)
            if k==2 and X-x>11:
                for xx in np.arange(x+.8,X-1.5,2.49):
                    for j in range(3):
                        yy=edge(xx)-d1+j*.123+.11
                        box(civil,xx,yy,h,xx+2.37,yy+.103,h+.073,wood)
    for x0,x1 in ((13.6,19.3),(29.9,34.45)):
        for k in range(16):
            d0=.96+.38*k;d1=d0+.381
            h=5.142-.07*k
            flat(civil,[(x0,edge(x0)-d1,h),(x1,edge(x1)-d1,h),(x1,edge(x1)-d0,h),(x0,edge(x0)-d0,h)],stone)
            flat(civil,[(x0,edge(x0)-d1,h-.071),(x1,edge(x1)-d1,h-.071),(x1,edge(x1)-d1,h),(x0,edge(x0)-d1,h)],stone)
    def trail(x):return 9.45+2.38*math.sin((x-11)*.057)
    for x in np.arange(-38,192,.85):
        X=x+.85;g0=trail(x);g1=trail(X);wid=1.06
        flat(civil,[(a,edge(a)-d,contour(a,d)+.025) for a,d in ((x,g0+wid),(X,g1+wid),(X,g1-wid),(x,g0-wid))],gravel)
    for q,label in ((earth,"Garden | planted contours and café shoulder"),(civil,"Garden | terraced public seating, garden walk and bronze-edged steps")):
        o=bpy.data.objects.new(label,q.make(label));terraces.objects.link(o);o.parent=root

    def willow_variant(seed):
        rr=random.Random(seed);g=Geometry()
        V=Vector
        trunk=[V((0,0,-.045)),V((-.07,.04,.29)),V((-.13,.06,1)),V((-.18,.05,1.87)),
               V((-.12,.14,2.59)),V((.03,.21,3.34)),V((.24,.25,4.18)),V((.33,.30,4.61))]
        tube(g,trunk,[.26,.234,.205,.175,.155,.13,.103,.058],bark,13)
        for i in range(6):
            ang=i*math.tau/6+.2;v=V((math.cos(ang),math.sin(ang),0))
            tube(g,[v*.09+V((0,0,.33)),v*.26+V((0,0,.075)),v*.66],[.111,.09,.024],bark,8)
        def blade(p,a,L,W,drop,mi):
            along=V((math.cos(a)*.78,math.sin(a)*.78,-drop)).normalized()
            side=V((-math.sin(a),math.cos(a),.1))
            tip=p+along*L+V((0,0,-L*.21))
            mid=p+along*(L*.51)+V((0,0,L*.049))
            g.add([p,mid+side*W,mid+V((0,0,L*.044)),mid-side*W,tip],[(0,1,2),(0,2,3),(1,4,2),(2,4,3)],mi)
        for i in range(8):
            a=i*2.399+rr.uniform(-.31,.31);v=V((math.cos(a),math.sin(a),0));perp=V((-v.y,v.x,0))
            start=trunk[3+i%5];L=rr.uniform(2.25,3.81);up=rr.uniform(1.13,2.65)
            middle=start+v*(.42*L)+perp*rr.uniform(-.27,.27)+V((0,0,.91*up))
            end=start+v*L+perp*rr.uniform(-.81,.81)+V((0,0,up*.87))
            tube(g,[start,middle,end],[.114,.084,.031],bark,10)
            for j in range(5):
                u=(j+.37)/5; p=middle.lerp(end,u)
                turn=a+rr.uniform(-1.04,1.04)
                branch=V((math.cos(turn),math.sin(turn),0))*rr.uniform(.57,1.37)
                b=p+branch*.43+V((0,0,.38));tip=p+branch+V((0,0,rr.uniform(-.37,.42)))
                tube(g,[p,b,tip],[.038,.021,.0065],bark,7)
                for k in range(7):
                    st=b.lerp(tip,(k+.22)/7)
                    phase=turn+rr.uniform(-.94,.94)
                    stretch=rr.uniform(1.02,2.80)
                    bias=V((math.cos(phase),math.sin(phase),0))*rr.uniform(.28,.99)
                    def shoot(t):
                        return st+bias*(1-math.exp(-3*t))+perp*math.sin(t*5+phase)*.093*t+V((0,0,-stretch*t*t+.08*math.sin(t*math.pi)))
                    route=[shoot(k/6) for k in range(7)]
                    tube(g,route,[.0063,.0059,.0051,.0043,.0039,.0031,.0014],twig,5)
                    mi=rr.choice(leaves)
                    slots=rr.randrange(19,30)
                    for aidx in range(slots):
                        t=(aidx+.3)/slots
                        at=shoot(t);side=phase+aidx*2.42
                        blade(at,side,rr.uniform(.085,.147),rr.uniform(.0045,.011),rr.uniform(.19,.85),mi if aidx%4 else rr.choice(leaves))
                    if k%2==0:
                        ss=shoot(.32);a2=phase+rr.uniform(-1.45,1.45)
                        e=ss+V((.49*math.cos(a2),.49*math.sin(a2),-.76))
                        mid=ss+V((.31*math.cos(a2),.31*math.sin(a2),-.17))
                        tube(g,[ss,mid,e],[.0038,.0026,.0012],twig,5)
                        for ii in range(14):
                            t=(ii+.2)/14;pp=ss.lerp(mid,min(1,2*t)) if t<.5 else mid.lerp(e,2*t-1)
                            blade(pp,a2+ii*2.40,rr.uniform(.077,.12),.006,.52,mi)
        return g.make("Garden / weeping willow branch system "+str(seed))
    willows=[willow_variant(3307),willow_variant(9133)]
    # The scanned specimen's asymmetric crown is oriented over the garden.
    near_specs=[(22.9,-53.5,7.45,2.9,"syringa"),(35.1,-61.4,7.1,.44,"willow"),
                (45.5,-64.5,5.75,1.14,"syringa"),(92.7,-63.7,8.0,2.52,"willow"),
                (110.1,-59.7,7.8,1.48,"syringa"),(136.7,-70.8,9.2,.44,"willow"),
                (158.9,-65.5,7.3,2.41,"syringa"),(182.8,-69.2,8.3,4.8,"syringa")]
    planting=[]
    for x,y,h,a,species in near_specs:planting.append((x,y,h,a,species))
    for x,y,h,near in locations:
        if near and -30<x<188 and y>-76:continue
        if near and -35<x<169 and y>-84 and 44<x<94:continue
        if any((x-X)**2+(y-Y)**2<37 for X,Y,_,_,_ in planting):continue
        spp="willow" if (not near and rng.random()<.50) or rng.random()<.28 else "syringa"
        planting.append((x,y,min(h*rng.uniform(.86,1.05),13.4),rng.uniform(0,math.tau),spp))
    for j,(x,y,h,a,species) in enumerate(planting):
        m=wild if species=="syringa" else willows[j%2]
        factor=h/(4.56 if species=="syringa" else 6.28)
        # The garden slope latitude follows the original trunk survey.
        z=ground(x,y)
        add_ob(("Wild syringa / " if species=="syringa" else "Weeping willow / ")+f"{j+1:03d}",m,linked,x,y,z,
               (factor*rng.uniform(.88,1.03),factor*rng.uniform(.90,1.08),factor),a)
    group["detailed_trees"]=len(planting)

    # A single light fern mesh has divided fronds rather than a spherical tuft.
    fern=Geometry()
    for i in range(13):
        a=i*2.40+rng.uniform(-.16,.16);L=rng.uniform(.27,.72);rise=rng.uniform(.30,.58)
        f=Vector((math.cos(a),math.sin(a),0));side=Vector((-f.y,f.x,0))
        def rachis(t):return f*(L*t)+Vector((0,0,rise*math.sin(t*2.35)+.015))
        tube(fern,[rachis(t/7) for t in range(8)],.0029,twig,4)
        for j in range(13):
            t=(j+1)/15;p=rachis(t);length=.32*L*math.sin(t*math.pi)**.8
            for side_i in (-1,1):
                tip=p+side*side_i*length+f*.065+Vector((0,0,.037))
                center=p.lerp(tip,.50)
                fern.add([p,center+f*.023,center+Vector((0,0,.006)),center-f*.024,tip],
                         [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],fern_m[(i+j)%3])
    fern_mesh=fern.make("Garden / Dryopteris-type divided fronds")
    # Shade-tolerant broad hosta blades, visibly folded along a tapered midrib.
    hosta=Geometry()
    for i in range(17):
        a=i*2.40+rng.uniform(-.19,.19)
        out=Vector((math.cos(a),math.sin(a),0));side=Vector((-out.y,out.x,0))
        h=rng.uniform(.17,.43);L=rng.uniform(.15,.36);W=rng.uniform(.042,.105)
        b=out*(L*.26)+Vector((0,0,h*.64))
        tube(hosta,[(0,0,.013),out*(L*.09)+Vector((0,0,h*.36)),b],[.0032,.0038,.0031],twig,5)
        rr=[]
        for j in range(7):
            t=j/6
            line=b+out*(L*t)+Vector((0,0,h*.52*math.sin(t*2.13)-.075*t*t))
            y=W*math.sin(math.pi*t)**.82
            rr.append([line+side*y+Vector((0,0,.009*math.sin(i+2*j))),line+Vector((0,0,.017*math.sin(math.pi*t))),line-side*y])
        for r,s in zip(rr,rr[1:]):
            for k in (0,1):hosta.face([r[k],r[k+1],s[k+1],s[k]],fern_m[(i+k)%3])
    hosta_mesh=hosta.make("Garden / Hosta blade cups and midribs")
    # Each clump is a shared collection of photographed grass or ferns. Separate
    # transforms randomise orientation, preventing a repeated card-facing pattern.
    modules=[]
    for g in range(5):
        cl=bpy.data.collections.new(f"Garden library / meadow patch {g+1:02d}");modules.append(cl)
        for k in range(22):
            xx=rng.uniform(-.67,.67);yy=rng.uniform(-.54,.54);isfern=(g in (2,4) and k%6==0)
            m=(hosta_mesh if k%12==0 else fern_mesh) if isfern else rng.choice(grasses)
            o=bpy.data.objects.new("Fern pinnae" if isfern else "Meadow grass / atlas",m)
            cl.objects.link(o);o.location=(xx,yy,rng.uniform(-.011,.01));o.rotation_euler.z=rng.uniform(0,math.tau)
            ss=rng.uniform(.61,1.13) if isfern else rng.uniform(.95,2.24)
            o.scale=(ss,ss,ss*rng.uniform(.85,1.1))
    count=0
    positions=[]
    for i in range(670):
        # More fine cover near the camera. Keep the path and stair run free.
        x=rng.uniform(-20,174);d=rng.uniform(3.0,22.5);y=edge(x)-d
        if abs(d-trail(x))<1.52 or 44<x<94 and d<17:continue
        if -8<x<45 and d<6.7:continue
        if rng.random()>.48+.36*math.sin(x*.088+d*.73):continue
        positions.append((x,y))
    for x in np.arange(-8,44,.85):
        center=6.0+.76*math.sin(x*.22)
        for d in (center-.50,center+.24,center+.92):
            if (13.1<x<19.8 or 29.5<x<34.8) and d<7.6:continue
            xx=x+rng.uniform(-.24,.24);positions.append((xx,edge(xx)-d+rng.uniform(-.13,.13)))
    for x,y in positions:
        ob=add_ob("Garden / mixed understory patch",None,meadow,x,y,ground(x,y)+.025,
                  (1,1,1),rng.uniform(0,math.tau))
        ob.instance_type="COLLECTION";ob.instance_collection=rng.choice(modules)
        count+=1
    for n,pos,aim,size,power,col in [
        ("reservoir sky",(16.0,-44,14.4),(24,-55,10.1),8.5,.00115,(.72,.86,.99)),
        ("tea court bounce",(30.1,-60.1,13.3),(23,-53.0,9.8),5.9,.00090,(1.,.75,.48))]:
        data=bpy.data.lights.new("Garden / "+n,"AREA");data.shape="DISK";data.size=size;data.energy=power;data.color=col
        ob=bpy.data.objects.new(data.name,data);linked.objects.link(ob);ob.parent=root;ob.location=wrap(*pos)
        ob.rotation_euler=(Vector(wrap(*aim))-Vector(wrap(*pos))).to_track_quat("-Z","Y").to_euler()
        ob.visible_volume_scatter=False;ob.light_linking.receiver_collection=linked
    # One shared cutaway action covers every visible mesh, emitter and cluster
    # instance. A native F12 exterior render thus excludes the entire garden.
    visible=[o for o in group.all_objects if o.type in ("MESH","LIGHT") or o.instance_type=="COLLECTION"]
    driver=visible[0]
    for frame,hide in ((1,True),(120,True),(121,False),(576,False)):
        driver.hide_render=hide;driver.keyframe_insert(data_path="hide_render",frame=frame)
    action=driver.animation_data.action;action.name="Luyin garden / interior cutaway"
    slot=driver.animation_data.action_slot
    for o in visible:
        if o!=driver:
            ad=o.animation_data_create();ad.action=action;ad.action_slot=slot
        o["visibility_channels"]="hide_render"
    group["linked_understory_patches"]=count
    print("QUAY GARDENS",len(selected),"complete low-detail trees replaced;",
          len(planting),"detailed trees;",count,"grass/fern patches;",atlas_bytes,"packed atlas bytes",flush=True)
    return group
