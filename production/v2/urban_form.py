"""Second architectural survey. Run build() on an opened Asia One V1 .blend.

Refit selected original lots rather than overlaying their existing solids.
Units are kilometres. The 45 km station axis is X, arc distance s runs around
the 4 km radius, and positive building height is towards the axis.
"""
import math
import random
from array import array
from collections import defaultdict


def build():
    import time
    import bpy
    import bmesh
    import numpy as np
    from mathutils import Vector
    started=time.perf_counter()
    root=bpy.data.collections.get("ASIA ONE  /  CIVIL HABITAT")
    if not root:raise RuntimeError("Open the original Asia One habitat before the second survey.")
    if bpy.data.collections.get("V2 / Inhabited precincts"):return
    whole=bpy.data.collections.new("V2 / Inhabited precincts");root.children.link(whole)
    fabric=bpy.data.collections.new("Housing, workshops and courtyard streets");whole.children.link(fabric)
    civic=bpy.data.collections.new("Civic buildings and waterfront");whole.children.link(civic)
    rng=random.Random(901133)
    npg=np.random.default_rng(7031)
    tau=math.tau; wrap=tau*4
    materials=[]
    def register(m):
        if m not in materials:materials.append(m)
        return materials.index(m)
    def original(name):return register(bpy.data.materials['City / '+name])
    def material(label,colour,metal=0.,rough=.54,emission=0.,spill=.0):
        m=bpy.data.materials.new('District / '+label);m.diffuse_color=(*colour,1);m.use_nodes=True
        nt=m.node_tree;nt.nodes.clear()
        bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.name='Surface'
        bs.inputs['Base Color'].default_value=(*colour,1);bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=rough;bs.inputs['Emission Color'].default_value=(*colour,1)
        bs.inputs['Emission Strength'].default_value=emission
        out=nt.nodes.new('ShaderNodeOutputMaterial');out.location=(510,60)
        municipal=bpy.data.node_groups.get('After dusk  /  Municipal lighting')
        if municipal and spill:
            gp=nt.nodes.new('ShaderNodeGroup');gp.node_tree=municipal;gp.inputs[0].default_value=spill
            gp.location=(-420,-160)
            es=nt.nodes.new('ShaderNodeEmission');es.location=(-150,-150)
            nt.links.new(gp.outputs['Light'],es.inputs[0]);nt.links.new(gp.outputs['Amount'],es.inputs[1])
            add=nt.nodes.new('ShaderNodeAddShader');add.location=(275,60)
            nt.links.new(bs.outputs[0],add.inputs[0]);nt.links.new(es.outputs[0],add.inputs[1])
            nt.links.new(add.outputs[0],out.inputs[0])
        else:nt.links.new(bs.outputs[0],out.inputs[0])
        if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
        return register(m)
    def atlas(name,pixels,metal,rough,light,spill):
        mi=material(name,(.31,.32,.305),metal,rough,.035,spill)
        m=materials[mi];nt=m.node_tree;bs=nt.nodes['Surface']
        img=bpy.data.images.new('Architectural survey / '+name,pixels.shape[1],pixels.shape[0],alpha=True)
        img.colorspace_settings.name='Non-Color';img.alpha_mode='CHANNEL_PACKED'
        img.pixels.foreach_set(np.clip(pixels,0,1).astype('f').ravel());img.update();img.pack()
        t=nt.nodes.new('ShaderNodeTexImage');t.image=img;t.location=(-540,210)
        nt.links.new(t.outputs[0],bs.inputs['Base Color']);nt.links.new(t.outputs[0],bs.inputs['Emission Color'])
        e=nt.nodes.new('ShaderNodeMath');e.operation='MULTIPLY_ADD';e.location=(-250,-15)
        e.inputs[1].default_value=light;e.inputs[2].default_value=.031
        nt.links.new(t.outputs[1],e.inputs[0]);nt.links.new(e.outputs[0],bs.inputs['Emission Strength'])
        return mi
    def paint(a,x,y,w,h,c,lum=0):
        x0=max(0,int(x));x1=min(a.shape[1],int(x+w));y0=max(0,int(y));y1=min(a.shape[0],int(y+h))
        if x1>x0 and y1>y0:a[y0:y1,x0:x1,:3]=c;a[y0:y1,x0:x1,3]=lum
    facades=[]
    for idx,(name,base) in enumerate([
            ('Aluminium loggias',(.32,.345,.337)),('Porcelain and champagne bronze',(.396,.38,.322)),
            ('Recessed oxidised steel',(.208,.247,.255)),('Perforated zinc bays',(.321,.344,.337))]):
        n=768; pix=np.ones((n,n,4),np.float32);pix[:,:,:3]=base;pix[:,:,3]=0
        metal=.38 if idx!=1 else .21
        for f in range(12):
            y=64*f
            for b in range(16):
                x=b*48
                # Shadows from actual recesses are reinforced by drip edges,
                # mullions, interior shades and occasional condenser grilles.
                bc=np.array(base)*rng.uniform(.84,1.09)
                paint(pix,x,y,48,64,bc)
                paint(pix,x,y,1,64,bc*.49)
                paint(pix,x+2,y+3,45,3,bc*.67)
                left=x+(6 if idx!=2 else 4);wb=34 if idx!=2 else 40
                yy=y+14;hh=(35 if idx in (0,2) else 30)
                paint(pix,left-2,yy-2,wb+4,hh+5,bc*.38)
                glass=np.array((.109,.157,.173))*rng.uniform(.77,1.32)
                islit=rng.random()<(.24 if idx==0 else .18)
                if islit:
                    glass=np.array(rng.choice(((.80,.57,.31),(.82,.67,.44),(.66,.72,.696),(.72,.57,.39))))
                power=rng.uniform(.39,.91) if islit else .01
                paint(pix,left,yy,wb,hh,glass,power)
                shade=rng.randrange(1,hh//2+3)
                paint(pix,left,yy+hh-shade,wb,shade,glass*.64,power*.36)
                paint(pix,left+wb//2,yy,2,hh,bc*.43)
                if idx==0:
                    paint(pix,left-2,yy+3,wb+4,9,bc*.67)
                    for j in range(2,wb,5):paint(pix,left+j,yy+9,1,8,bc*.59)
                    paint(pix,left-3,yy+16,wb+6,2,bc*1.07)
                if (b+3*f)%7==1:
                    paint(pix,x+33,y+3,10,7,bc*1.13)
                    for j in (1,3,5):paint(pix,x+34,y+3+j,8,1,bc*.40)
                if idx==3 and b%4==0:
                    for j in range(0,wb,5):paint(pix,left+j,yy,2,hh,bc*.86)
        pix[:,:,:3]+=npg.normal(0,.007,(n,n,1));facades.append(atlas(name,pix,metal,.42,2.40,.42))
    roofs=[original('Standing-seam roof'),original('Pale skylight roof'),original('Service roof')]
    metal=original('Structural pier silver');iron=original('Graphite streetwork')
    plaster=material('Mottled pale parapet',(.388,.392,.365),.21,.56,.023,.31)
    dark=material('Ventilated shadow joints',(.052,.066,.073),.46,.46,.02,.17)
    glass=material('Roof glazing / reflected sky',(.132,.241,.265),.46,.23,.055,.12)
    zinc=material('Oxidised zinc / northlight',(.245,.292,.297),.57,.48,.027,.18)
    ochre=material('Anodised bronze / shop canopy',(.362,.225,.121),.49,.41,.06,.19)
    clay=material('Terracotta planting aggregate',(.25,.152,.099),.07,.78,.035)
    green=material('Extensive planted roofs',(.11,.192,.109),.01,.92,.05,.12)
    grass=original('Grass  / public lawn');basep=original('Civic ground / terraced limestone')
    field=material('Community pitch turf',(.097,.225,.13),0,.87,.08,.12)
    paintline=material('Pitch line markings',(.68,.71,.59),0,.66,.10)
    light=material('Warm white soffit lines',(.92,.69,.405),.07,.34,.79)
    cool=material('Diffuse roof lanterns',(.46,.63,.65),.19,.36,.48)
    warmglass=material('Sunlit clerestories',(.55,.46,.304),.22,.33,.27,.09)
    greenhouse=material('Horticultural glazing',(.16,.307,.276),.43,.25,.12,.08)
    def xyz(x,s,h):
        return (x,(4-h)*math.cos(s*.25),(4-h)*math.sin(s*.25))
    class Batch:
        def __init__(self):
            self.v=[];self.faces=[];self.ids=array('i');self.uv=array('f')
        def verts(self,pts):
            i=len(self.v);self.v.extend(pts);return i
        def face(self,vs,mi,uv=None):
            self.faces.append(vs);self.ids.append(mi)
            self.uv.extend(uv if uv is not None else (0.,0.)*len(vs))
        def finish(self,name,collection):
            if not self.faces:return
            me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.faces,shade_flat=True)
            for m in materials:me.materials.append(m)
            me.polygons.foreach_set('material_index',self.ids)
            lay=me.uv_layers.new(name='Architecture / real surface scale',do_init=False)
            lay.uv.foreach_set('vector',self.uv);me.update()
            ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
            return ob
    class Lot:
        def __init__(self,bb,x,s,cs=1.,sn=0.):
            self.bb=bb;self.x=x;self.s=s;self.cs=cs;self.sn=sn
            self.uvx=rng.uniform(0,3);self.uvy=rng.randrange(12)/12
        def point(self,x,s,h):
            return xyz(self.x+x*self.cs-s*self.sn,self.s+x*self.sn+s*self.cs,h)
        def poly(self,pts,mi):
            i=self.bb.verts([self.point(*p) for p in pts])
            self.bb.face(tuple(range(i,i+len(pts))),mi,
                         tuple(f for x,s,h in pts for f in (x/.063,s/.063)))
        def solid(self,foot,h0,h1,mi,roof):
            n=len(foot);bb=self.bb; hi=h1 if isinstance(h1,list) else [h1]*n
            loidx=bb.verts([self.point(x,s,h0) for x,s in foot]);hiidx=bb.verts([self.point(x,s,hi[j]) for j,(x,s) in enumerate(foot)])
            ux=self.uvx;v0=self.uvy+h0/.041
            for j,(x,s) in enumerate(foot):
                k=(j+1)%n;xx,ss=foot[k];du=math.hypot(xx-x,ss-s)/.052
                bb.face((loidx+j,loidx+k,hiidx+k,hiidx+j),mi,
                        (ux,v0,ux+du,v0,ux+du,self.uvy+hi[k]/.041,ux,self.uvy+hi[j]/.041))
                ux+=du
            bb.face(tuple(hiidx+j for j in range(n)),roof,
                    tuple(f for x,s in foot for f in (x/.064,s/.064)))
        def box(self,x,s,wx,ws,lo,hi,mi,r=None,cut=0.):
            a=wx*.5;b=ws*.5
            if cut:
                c=min(a,b)*cut
                foot=[(x-a+c,s-b),(x+a-c,s-b),(x+a,s-b+c),(x+a,s+b-c),
                      (x+a-c,s+b),(x-a+c,s+b),(x-a,s+b-c),(x-a,s-b+c)]
            else:foot=[(x-a,s-b),(x+a,s-b),(x+a,s+b),(x-a,s+b),(x-a,s-b)]
            self.solid(foot,lo,hi,mi,mi if r is None else r)
        def rod(self,a,b,r,m,n=6):
            P=Vector(self.point(*a));Q=Vector(self.point(*b));d=(Q-P).normalized()
            ref=Vector((0,1,0)) if abs(d.y)<.89 else Vector((0,0,1))
            sd=d.cross(ref).normalized();up=d.cross(sd).normalized()
            ring=[(sd*math.cos(tau*j/n)+up*math.sin(tau*j/n))*r for j in range(n)]
            k=self.bb.verts([tuple(P+v) for v in ring]+[tuple(Q+v) for v in ring])
            for j in range(n):
                j2=(j+1)%n
                self.bb.face((k+j,k+j2,k+n+j2,k+n+j),m)
        def pavement(self,w,d,h,mi):
            # A large station plaza is a curved patch of cylinder, not the chord
            # of its four corners. Keep it below curbs, turf and painted lines.
            nx=max(1,math.ceil(w/.014));ny=max(1,math.ceil(d/.014))
            for j in range(nx):
                x=-w*.5+j*w/nx
                for k in range(ny):
                    y=-d*.5+k*d/ny
                    self.poly([(x,y,h),(x+w/nx,y,h),(x+w/nx,y+d/ny,h),(x,y+d/ny,h)],mi)
    # Four independently designed civic programmes and the public market share
    # the existing utilities and street network. Centres and footprints are real
    # station coordinates, chosen from the north lift and waterfront sightlines.
    sites=[('Stadium',6.88,.83,.245,.184,-.10),
           ('Transfer',7.27,12.02,.247,.126,.16),
           ('Street in the sky',6.91,24.08,.252,.156,-.12),
           ('Winter gardens',12.4,7.52,.205,.118,.22),
           ('Waterfront market',5.47,19.304,.186,.089,-.065),
           ('Terraced apartments',5.86,19.48,.213,.118,.06),
           ('Eastbank residential gardens',5.655,19.659,.457,.244,-.025)]
    def within_site(x,s):
        for _,xx,ss,w,d,a in sites:
            gx=x-xx
            if abs(gx)>w*.55+d*.29+.028:continue
            gy=(s-ss+wrap/2)%wrap-wrap/2
            if abs(gy)>d*.55+w*.29+.028:continue
            ca,sa=math.cos(a),math.sin(a)
            if abs(gx*ca+gy*sa)<w*.5+.021 and abs(-gx*sa+gy*ca)<d*.5+.019:return True
        return False
    replaced=defaultdict(list)
    def keep_foot(cx,ss,ca,sa,w,d):
        replaced[(math.floor(cx/.20),math.floor((ss%wrap)/.20))].append((cx,ss,ca,sa,w*.5+.009,d*.5+.009))
    def old_lamp(x,s):
        if within_site(x,s):return True
        kx=math.floor(x/.20);ks=math.floor(s/.20)
        for i in (kx-1,kx,kx+1):
            for j in (ks-1,ks,ks+1):
                for cx,ss,ca,sa,a,b in replaced.get((i,j),()):
                    gx=x-cx;gy=(s-ss+wrap/2)%wrap-wrap/2
                    if abs(gx*ca+gy*sa)<a and abs(-gx*sa+gy*ca)<b:return True
        return False
    def roof_details(lot,ax,ay,w,d,h,full=False):
        # Mechanical penthouses, service platforms and roof lanterns have
        # relief and self-shadow; these appear from the axial angle of view.
        if w<.019 or d<.016:return
        lot.box(ax-w*.20,ay+d*.17,w*.28,d*.26,h,h+.0023,metal,roofs[2])
        if full:
            lot.box(ax+w*.16,ay-d*.17,w*.34,d*.22,h,h+.0008,dark,glass)
            for q in (-.09,0,.09):
                lot.box(ax+w*(.16+q),ay-d*.17,.0006,d*.22,h+.0008,h+.0010,metal)
    def yard(lot,w,d,h,wall,roof,detail):
        a,b=w*.5,d*.5;t=min(w,d)*rng.uniform(.19,.27)
        # U-shaped perimeter, articulated gatehouse and planted interior.
        foot=[(-a,-b),(a,-b),(a,b),(a-t,b),(a-t,-b+t),(-a+t,-b+t),(-a+t,b),(-a,b)]
        lot.solid(foot,.0003,h,wall,roof)
        lot.box(0,-b+t*.52,w*.65,t*.68,h,h+.0025,plaster,roofs[0])
        lot.box(-a+t*.5,b-d*.12,t*.87,d*.19,h,h+.0034,wall,roof)
        lot.box(0,d*.10,max(.005,w-2.8*t),d*.43,.0004,.0008,green)
        if detail:
            lot.box(0,b-.002,w*.25,.006,.0005,.0042,wall,zinc)
            roof_details(lot,a-t*.50,0,t,d*.65,h,True)
    def terraces(lot,w,d,h,wall,roof,detail):
        for i,(wf,df,shift,lo,hi) in enumerate([
             (1.,1.,0,0,h*.40),(.83,.79,-.035,h*.40,h*.73),(.61,.57,-.075,h*.73,h)]):
            lot.box(w*shift,d*.077*i,w*wf,d*df,lo,hi,wall,green if i<2 else roof)
            if i<2:
                lot.box(w*shift,-d*df*.5+d*.077*i+.00035,w*wf,.0008,hi,hi+.0007,plaster)
        roof_details(lot,-w*.075,d*.14,w*.61,d*.56,h,detail)
    def saw(lot,w,d,h,wall,roof,detail):
        eaves=max(.006,min(.022,h*.68));lot.box(0,0,w,d,0,eaves,wall,roof)
        n=max(2,min(6,round(w/.019)));unit=w/n
        for j in range(n):
            x=-w*.5+j*unit; ridge=eaves+min(.0064,unit*.35)
            # Vertical northlight at the high edge, single metal pitch to
            # the next low gutter and closed gables on both ends.
            lot.poly([(x,-d/2,eaves),(x+unit,-d/2,ridge),(x+unit,d/2,ridge),(x,d/2,eaves)],zinc if j%3 else roof)
            lot.poly([(x+unit,-d/2,eaves),(x+unit,d/2,eaves),(x+unit,d/2,ridge),(x+unit,-d/2,ridge)],
                     warmglass if j%3==0 else glass)
            for side in (-1,1):
                yy=side*d*.5
                lot.poly([(x,yy,eaves),(x+unit,yy,eaves),(x+unit,yy,ridge)],plaster)
        if detail:lot.box(0,-d*.5-.0004,w*.76,.0036,eaves*.58,eaves*.64,ochre)
    def lanes(lot,w,d,h,wall,roof,detail):
        rows=3 if d>.066 else 2
        g=d/(2*rows+1);height=min(.025,max(.0075,h*.51))
        for j in range(rows):
            y=-d*.5+g*(2*j+1.25);wd=g*1.32
            lot.box(0,y,w,wd,0,height,wall,roof)
            for side in (-1,1):
                lot.poly([(-w*.52,y,height+wd*.23),(w*.52,y,height+wd*.23),
                          (w*.52,y+side*wd*.54,height),(-w*.52,y+side*wd*.54,height)],
                         zinc if j%2 else roof)
                if detail:
                    xx=side*w*.5
                    lot.poly([(xx,y-wd*.50,height),(xx,y+wd*.50,height),(xx,y,height+wd*.23)],wall)
            if detail:
                for xp in (-.33,.06):lot.box(w*xp,y+.001,w*.058,wd*.28,height,height+wd*.30,plaster,zinc)
    def bridge_homes(lot,w,d,h,wall,roof,detail):
        w1=w*.38;h=max(.043,min(.22,h*1.25))
        for j,side in enumerate((-1,1)):
            x=w*.295*side;hh=h*(1-.19*j)
            lot.box(x,0,w1,d*.91,.001,hh,wall,roof,.21)
            lot.box(x+w1*.28,-d*.39,w1*.19,d*.17,.001,hh+.002,metal,roofs[2])
            if detail:
                for f in (.30,.56,.82):
                    lot.box(x,d*.43,w1*.95,.0044,hh*f,hh*f+.0009,plaster)
            roof_details(lot,x,d*.06,w1,d*.76,hh,False)
        z=h*.63;lot.box(0,d*.11,w*.32,d*.28,z,z+.0041,facades[2],green)
        lot.box(0,d*.11,w*.34,d*.30,z+.0041,z+.0048,plaster,zinc)
    def loggias(lot,w,d,h,wall,roof,detail):
        # A staggered, pinwheel-shaped slab and its external circulation core.
        points=[(-w*.5,-d*.43),(w*.12,-d*.43),(w*.12,-d*.50),(w*.50,-d*.50),
                (w*.50,d*.31),(w*.30,d*.31),(w*.30,d*.50),(-w*.27,d*.50),
                (-w*.27,d*.38),(-w*.50,d*.38)]
        lot.solid(points,0,h,wall,roof)
        lot.box(-w*.32,d*.29,w*.13,d*.18,.001,h+.0029,metal,roofs[2])
        if detail:
            for f in (.28,.54,.80):
                lot.box(w*.30,-d*.48,w*.37,.0042,h*f,h*f+.0009,plaster)
        roof_details(lot,w*.03,0,w*.75,d*.67,h,detail)
    typs=[yard,terraces,saw,lanes,bridge_homes,loggias]
    typcounts=[0]*len(typs)
    def arrays(ob):
        me=ob.data;n=len(me.polygons)
        verts=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',verts)
        loops=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',loops)
        idx=np.empty(n,'i');me.polygons.foreach_get('material_index',idx)
        starts=np.empty(n,'i');me.polygons.foreach_get('loop_start',starts)
        return verts.reshape(-1,3),loops,idx,starts,np.diff(np.append(starts,len(loops)))
    def remove_verts(mesh,ids):
        if not len(ids):return
        bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in ids],context='VERTS')
        bm.to_mesh(mesh);bm.free();mesh.update()
    selected_total=0; original_total=0
    for ob in sorted((o for o in root.all_objects if o.name.startswith('Building fabric')),key=lambda o:o.name):
        vv,ll,mi,ofs,sz=arrays(ob)
        valid=[i for i,m in enumerate(ob.data.materials) if m and m.name in [materials[q].name for q in roofs]]
        cap=np.flatnonzero(np.isin(mi,valid));first=ll[ofs[cap]];n=sz[cap]
        bottom=first-n;h0=4-np.linalg.norm(vv[bottom,1:],axis=1);h1=4-np.linalg.norm(vv[first,1:],axis=1)
        ground=np.flatnonzero(h0<.0007);ground_next=np.append(ground[1:],len(cap))
        counts=len(ground);original_total+=counts;batch=Batch();remove=np.zeros(len(vv),bool)
        for i,stop in zip(ground,ground_next):
            k=cap[i];nv=sz[k];pts=vv[ll[ofs[k]:ofs[k]+nv]];x=float(np.mean(pts[:,0]))
            ang=np.arctan2(pts[:,2],pts[:,1]);ssv=(ang[0]+(ang-ang[0]+math.pi)%tau-math.pi)*4
            s=float(ssv.mean()%wrap);height=float(np.max(h1[i:stop]))
            a=s*.25
            # Selection and building type cover geographically coherent areas,
            # with smaller interventions in far southern service wards.
            density=.54+.11*math.sin(.64*x-3*a)+.12*math.cos(4*a+.40*x)
            chance= density if x<17. else density*(.71 if x<31 else .51)
            site=within_site(x,s)
            if not site and rng.random()>chance:continue
            last=first[stop-1]+n[stop-1];remove[bottom[i]:last]=True
            if site:continue
            # The northern half is viewed along and across the wall; roofs there
            # retain extra physical parapets, canopies and shadow-generating depth.
            uv=np.column_stack((pts[:,0],ssv));unit=uv[1]-uv[0];unit/=max(.00001,np.linalg.norm(unit))
            ca,sa=float(unit[0]),float(unit[1])
            du=(uv[:,0]-x)*ca+(uv[:,1]-ssv.mean())*sa
            dv=-(uv[:,0]-x)*sa+(uv[:,1]-ssv.mean())*ca
            w=float(np.ptp(du))*.932;d=float(np.ptp(dv))*.91
            if w<.009 or d<.009:
                remove[bottom[i]:last]=False;continue
            if w<d*.70:w,d=d,w;ca,sa=-sa,ca
            hh=height*rng.uniform(.82,1.12)
            wave=math.sin(.81*x+2.4*a)+.73*math.cos(.40*x-5*a)
            if hh>.079:typ=4 if rng.random()<.57 else 5
            elif wave>.76:typ=0 if rng.random()<.64 else 1
            elif wave<-.92:typ=2 if rng.random()<.67 else 3
            elif wave<-.27:typ=3 if rng.random()<.56 else 5
            elif wave>.12:typ=1 if rng.random()<.64 else 0
            else:typ=5 if rng.random()<.73 else 2
            lot=Lot(batch,x,s,ca,sa)
            wall=facades[(typ+(0 if rng.random()<.7 else rng.randint(0,3)))%4]
            roof=rng.choice(roofs)
            detail=(x<13. and rng.random()<.64) or rng.random()<.14
            typs[typ](lot,w,d,max(.008,hh),wall,roof,detail)
            typcounts[typ]+=1;selected_total+=1
            keep_foot(x,s,ca,sa,w/.932,d/.91)
        remove_verts(ob.data,np.flatnonzero(remove))
        batch.finish(ob.name.replace('Building fabric','Renewed city blocks'),fabric)
    # Clear only the sites occupied by the individually designed civic anchors.
    # At Luyin this includes the previous small commercial roof modules.
    quayside_trim=Batch()
    for ob in (o for o in list(root.all_objects) if o.name.startswith(('Luyin / apartments','Interchange cores'))):
        vv,ll,mi,ofs,sz=arrays(ob);h=4-np.linalg.norm(vv[:,1:],axis=1)
        delete=np.zeros(len(vv),bool)
        is_quay=ob.name.startswith('Luyin')
        if is_quay:
            # The existing street-facing buildings remain on the exact ferry
            # sightline. Renovate their elevations without moving their walls.
            old_names=('Brushed silver housing','Curtain-wall offices','Steel cassette housing',
                       'Pearl ceramic apartments','Smoked glass civic tower','Warm aluminium terraces')
            slots={i for i,m in enumerate(ob.data.materials) if m and m.name.removeprefix('City / ') in old_names}
            newslots=[]
            for m in facades:
                newslots.append(len(ob.data.materials));ob.data.materials.append(materials[m])
            for k in np.flatnonzero(np.isin(mi,list(slots))):
                ids=ll[ofs[k]:ofs[k]+sz[k]];pt=vv[ids].mean(axis=0)
                u=float(pt[0]);v=(math.atan2(pt[2],pt[1])%tau)*4
                style=(int(u*8.7)+int(v*5.8))%4
                mi[k]=newslots[style]
            ob.data.polygons.foreach_set('material_index',mi)
        for k in range(len(mi)):
            ids=ll[ofs[k]:ofs[k]+sz[k]]
            if not(4<=len(ids)<=8 and float(np.ptp(h[ids]))<.00003):continue
            pts=vv[ids];x=float(pts[:,0].mean());s=float((math.atan2(pts[:,2].mean(),pts[:,1].mean())%tau)*4)
            n=len(ids);first=int(ids[0])
            if first<n or list(ids)!=list(range(first,first+n)):continue
            # A true cap directly follows the walls, with vertically corresponding
            # footprint vertices. An independent street patch has no such pair.
            if np.max(np.abs(vv[first-n:first,0]-pts[:,0]))>.00004:continue
            if within_site(x,s):delete[first-n:first+n]=True
            elif is_quay and 4.88<x<6.28 and 19.20<s<19.62 and n==4 and h[first-n]<.006:
                hh=float(h[first])
                w=float(np.ptp(pts[:,0]));angles=np.arctan2(pts[:,2],pts[:,1])*4
                d=float(np.ptp(angles))
                if .018<hh<.12 and .020<w<.14 and .015<d<.10:
                    lot=Lot(quayside_trim,x,s);front=-d*.5-.00025
                    # Occupied external galleries face the water. Their floors,
                    # balustrades, piers and canopy actually cast shadows.
                    for level in range(2,round(hh/.00355)-1,2):
                        z=level*.00355
                        shift=.15*w*(1 if level%4 else -1)
                        lot.box(shift,front-.0013,w*.64,.0031,z,z+.00048,plaster)
                        lot.box(shift,front-.00268,w*.64,.00019,z+.00048,z+.00121,
                                glass if level%4 else ochre)
                    for xx in (-w*.43,w*.43):
                        lot.box(xx,front,.00083,.0021,.0034,hh+.0008,metal)
                    lot.box(0,front-.0019,w*.90,.0052,.0063,.00674,ochre,roofs[0])
        remove_verts(ob.data,np.flatnonzero(delete))
    quayside_trim.finish('Luyin / renovated inhabited galleries and street arcades',civic)
    lamp_removed=0
    for ob in [o for o in root.all_objects if o.name.startswith(('After dusk  /  glazed roof lanterns','After dusk  /  shopfronts'))]:
        vv,ll,mi,ofs,sz=arrays(ob);delete=np.zeros(len(vv),bool)
        for k in range(len(mi)):
            ids=ll[ofs[k]:ofs[k]+sz[k]]
            p=vv[ids].mean(axis=0);s=(math.atan2(p[2],p[1])%tau)*4
            if old_lamp(float(p[0]),s):delete[ids]=True;lamp_removed+=1
        remove_verts(ob.data,np.flatnonzero(delete))
    def ellipse(lot,r1,r2,h1,h2,a,b,mi):
        lot.poly([(r1[0]*math.cos(a),r1[1]*math.sin(a),h1),(r2[0]*math.cos(a),r2[1]*math.sin(a),h2),
                  (r2[0]*math.cos(b),r2[1]*math.sin(b),h2),(r1[0]*math.cos(b),r1[1]*math.sin(b),h1)],mi)
    def greenhouse_roof(lot,xc,yc,w,d,lo,rise,glassmat,steps=12):
        for k in range(steps):
            a=math.pi*k/steps;b=math.pi*(k+1)/steps
            y1=yc-d*.5*math.cos(a);y2=yc-d*.5*math.cos(b)
            h1=lo+rise*math.sin(a);h2=lo+rise*math.sin(b)
            lot.poly([(xc-w*.5,y1,h1),(xc+w*.5,y1,h1),(xc+w*.5,y2,h2),(xc-w*.5,y2,h2)],glassmat)
            for j in range(11):
                x=xc-w*.5+j*w/10
                lot.rod((x,y1,h1+.00017),(x,y2,h2+.00017),.00035,metal,5)
            if k in (2,5,8):
                lot.rod((xc-w*.5,y1,h1+.00015),(xc+w*.5,y1,h1+.00015),.00038,zinc,5)
            for side in (-1,1):
                xx=xc+w*.5*side
                lot.poly([(xx,yc,lo),(xx,y1,h1),(xx,y2,h2)],glassmat)
    def roof_tree(lot,x,y,z,r):
        base=z+r*.65;apex=z+r*2.0
        lot.rod((x,y,z),(x,y,z+r*1.30),r*.098,ochre,5)
        for k in range(7):
            a=k*tau/7;b=(k+1)*tau/7
            pa=(x+r*math.cos(a),y+r*math.sin(a),base+r*.40)
            pb=(x+r*math.cos(b),y+r*math.sin(b),base+r*.40)
            lot.poly([(x,y,base),pb,pa],green);lot.poly([pa,pb,(x+r*.11,y+r*.09,apex)],green)
    for name,cx,ss,w,d,a in sites:
        body=Batch();lot=Lot(body,cx,ss,math.cos(a),math.sin(a))
        lot.pavement(w+.008,d+.008,.0038,basep)
        if name=='Stadium':
            # The running track, accessible concourse, seating rakes and partial
            # segmented canopy are visible from above. Habitat sky is its roof.
            for j in range(92):
                a=tau*j/92;b=tau*(j+1)/92
                ellipse(lot,(.064,.040),(.080,.052),.0041,.0041,a,b,clay)
                for k in range(6):
                    ri=(.081+k*.0033,.053+k*.0026);ro=(ri[0]+.0033,ri[1]+.0026)
                    ellipse(lot,ri,ro,.006+k*.0023,.006+k*.0023,a,b,iron if k%3==0 else plaster)
                    ellipse(lot,ro,ro,.006+k*.0023,.0083+k*.0023,a,b,ochre)
                ellipse(lot,(.108,.074),(.119,.084),.018,.028,a,b,zinc)
                if (j//11)%3:
                    ellipse(lot,(.083,.051),(.119,.084),.028,.032,a+.001,b-.001,
                            roofs[0] if j%3 else plaster)
                if j%4==0:
                    lot.rod((.117*math.cos(a),.082*math.sin(a),.004),(.117*math.cos(a),.082*math.sin(a),.035),.00062,metal)
            lot.pavement(.116,.072,.00415,field)
            for side in (-1,1):
                lot.box(0,side*.031,.105,.00026,.0041,.0042,paintline)
                lot.box(side*.052,0,.00027,.062,.0041,.0042,paintline)
            lot.box(0,0,.00029,.062,.0041,.0042,paintline)
            for j in range(38):
                a=tau*j/38;b=tau*(j+1)/38
                ellipse(lot,(.0089,.0089),(.0092,.0092),.00418,.00418,a,b,paintline)
        elif name=='Transfer' or name=='Waterfront market':
            station=name=='Transfer'
            n=6 if station else 5;span=d*.72;ln=w*.89;h=.012 if station else .0088
            lot.box(0,0,ln,span,.0038,h,facades[2],roofs[2],.11)
            unit=ln/n
            for j in range(n):
                x=-ln/2+(j+.5)*unit;rise=.016 if station else .0078
                heights=[h+.003,h+rise*(.83+.17*math.sin(j*.9))]*2
                for side in (-1,1):
                    yy=side*span*.53
                    lot.poly([(x-unit*.54,yy,h+.0014),(x+unit*.53,yy,h+rise*.75),
                              (x+unit*.53,0,h+rise),(x-unit*.54,0,h+.003)],
                             roofs[0] if not j%3 else zinc)
                    lot.rod((x+unit*.53,yy,h+.0014),(x+unit*.53,yy,h+rise*.75),.00045,metal)
                lot.poly([(x+unit*.52,-span*.51,h+.003),(x+unit*.52,span*.51,h+.003),
                          (x+unit*.52,span*.51,h+rise*.72),(x+unit*.52,0,h+rise),
                          (x+unit*.52,-span*.51,h+rise*.72)],warmglass)
            lot.box(0,-d*.42,w*.97,d*.17,h*.80,h*.86,ochre,roofs[0])
            for j in range(18):
                xx=(j/17-.5)*w*.91
                lot.rod((xx,-d*.49,.0038),(xx+.001,-d*.49,h*.83),.00048,metal)
                lot.box(xx,-span*.505,w*.031,.00023,.0044,h*.78,warmglass)
            if station:
                for y in (-.049,.049):
                    for j in range(4):
                        lot.box(-.081+j*.055,y,.047,.009,.006,.0095,facades[3],roofs[0],.23)
            else:
                for j in range(9):
                    x=w*(j/9-.44)
                    lot.box(x,-d*.44,.010,.0033,.0039,.0046,clay)
                    lot.box(x,-d*.44,.009,.0027,.0046,.00518,green)
        elif name=='Winter gardens':
            for j in range(3):
                yy=(j-1)*d*.30;ww=w*(.84+.10*math.sin(j*2.1));depth=d*.27
                lot.box(0,yy,ww,depth,.0038,.009,facades[3],green)
                greenhouse_roof(lot,0,yy,ww,depth,.009,.011+j*.0014,greenhouse)
            lot.box(-w*.43,0,.019,d*.92,.004,.012,facades[1],roofs[0])
        elif name=='Street in the sky':
            locs=[(-.080,-.044,.118),(-.030,-.048,.151),(.040,-.040,.132),(.084,.018,.164),
                  (.014,.047,.152),(-.066,.042,.141)]
            for i,(xx,yy,h) in enumerate(locs):
                wi=.028+.004*(i%2);dep=.024+.004*(i%3)
                lot.box(xx,yy,wi,dep,.0038,h,facades[(i//2)%3],roofs[0],.23)
                lot.box(xx-wi*.36,yy+dep*.40,wi*.15,dep*.16,.004,h+.0032,plaster,roofs[2])
                for level in range(3,round(h/.006),3):
                    z=level*.006
                    lot.box(xx,yy-dep*.46,wi*.92,.0044,z,z+.00087,plaster)
                xp,yp,_=locs[(i+1)%len(locs)];dx=xp-xx;dy=yp-yy;ll=math.hypot(dx,dy)
                bc=Lot(body,cx+(xx+xp)*.5*lot.cs-(yy+yp)*.5*lot.sn,
                       ss+(xx+xp)*.5*lot.sn+(yy+yp)*.5*lot.cs,
                       (dx*lot.cs-dy*lot.sn)/ll,(dx*lot.sn+dy*lot.cs)/ll)
                z=.071+.004*(i%2)
                bc.box(0,0,ll,.0064,z,z+.0044,facades[2],green)
                bc.box(0,0,ll,.0071,z+.0044,z+.0051,plaster)
            lot.box(0,0,.14,.038,.0038,.0045,green)
        elif name=='Eastbank residential gardens':
            # A real urban ensemble rather than a single signature building.
            # Window-to-wall ratios, floor plates and facade depth vary by use.
            # The waterside aisle stays open to the library and ferry.
            estates=[(-.156,-.062,.106,'elliptic'),(-.081,-.070,.083,'terrace'),
                     (-.002,-.065,.133,'slot'),(.103,-.062,.099,'twin'),
                     (.172,.017,.086,'terrace'),(.065,.047,.144,'elliptic'),
                     (-.036,.055,.119,'slot'),(-.143,.054,.094,'twin')]
            for i,(xx,yy,hh,style) in enumerate(estates):
                wi=.043+.008*(i%2);dd=.034+.006*((i+1)%2)
                lot.box(xx,yy,wi*1.33,dd*1.31,.0038,.010,facades[1],green,.21)
                if style=='elliptic':
                    n=20;foot=[(xx+wi*.49*math.cos(k*tau/n),yy+dd*.54*math.sin(k*tau/n)) for k in range(n)]
                    top=[hh+.008*math.cos(k*tau/n) for k in range(n)]
                    lot.solid(foot,.010,top,facades[2],roofs[2])
                    for k,(gx,gy) in enumerate(foot):
                        if k%2==0:lot.rod((gx,gy,.010),(gx,gy,top[k]+.001),.00065,metal,6)
                    for level in range(4,round(hh/.0037)-2,4):
                        z=level*.0037
                        outer=[(xx+(gx-xx)*1.027,yy+(gy-yy)*1.027) for gx,gy in foot]
                        lot.solid(outer,z,z+.00078,plaster,zinc)
                elif style=='slot':
                    garden=hh*.62
                    lot.box(xx,yy,wi,dd,.010,garden,facades[3],green,.16)
                    lot.box(xx,yy+.001,wi*.95,dd*.92,garden+.011,hh,facades[2],roofs[0],.13)
                    # The sky court has a visible void, columns and full-depth
                    # occupation, rather than a decorative dark horizontal band.
                    for xo in (-.40,.40):
                        for yo in (-.36,.36):
                            lot.box(xx+wi*xo,yy+dd*yo,.0022,.0026,garden,garden+.011,plaster)
                    lot.box(xx+wi*.32,yy+dd*.15,wi*.17,dd*.31,garden,garden+.011,facades[2])
                    for j in range(5):roof_tree(lot,xx+wi*(j/6-.34),yy-dd*.30,garden,.0018)
                    for j in range(6):
                        xp=xx+wi*(j/5-.50)
                        lot.box(xp,yy-dd*.50,.00056,.0019,.010,garden,metal)
                elif style=='terrace':
                    for j in range(5):
                        z=.010+j*(hh-.010)/5;zt=.010+(j+1)*(hh-.010)/5
                        ww=wi*(1-j*.10);dep=dd*(1-j*.13)
                        pxx=xx+j*.0014;pyy=yy+j*.00165
                        lot.box(pxx,pyy,ww,dep,z,zt,facades[0 if j%3 else 1],green,.12)
                        lot.box(pxx,pyy-dep*.49,ww,.0024,zt-.00035,zt+.00065,plaster)
                        if j<4:
                            for q in (-.32,.23):roof_tree(lot,pxx+q*ww,pyy-dep*.40,zt,.00135)
                else:
                    for j,side in enumerate((-1,1)):
                        gx=xx+side*wi*.29;high=hh*(1.-.12*j)
                        lot.box(gx,yy,wi*.39,dd,.010,high,facades[j],roofs[j],.14)
                        for k in range(2,round(high/.0037)-1,3):
                            z=k*.0037
                            lot.box(gx,yy-dd*.49,wi*.37,.0033,z,z+.00064,plaster)
                    lot.box(xx,yy-.001,wi*.30,dd*.30,hh*.69,hh*.69+.0046,facades[2],green)
                if style=='slot':
                    roof_details(lot,xx,yy+.003,wi*.69,dd*.64,hh,False)
                elif style=='terrace':
                    roof_details(lot,xx+.0056,yy+.0066,wi*.59,dd*.48,hh,False)
                elif style=='twin':
                    roof_details(lot,xx-wi*.29,yy,wi*.38,dd*.81,hh,False)
            lot.box(-.019,.001,.304,.026,.0038,.0045,green)
            for j in range(19):
                xx=-.178+j*.019
                roof_tree(lot,xx,.002+.007*math.sin(j*.72),.0045,.0030+.00065*(j%3))
            lot.box(.013,-.012,.32,.0041,.004,.0046,basep)
        else:
            for j in range(5):
                xx=(j-2)*.038
                offset=.008*math.cos(j*1.21);h=.025+.011*math.sin(j*1.1)**2
                for k in range(4):
                    dd=d*(.84-k*.14);ww=.032-k*.002;top=.004+(k+1)*h*.35
                    lot.box(xx,offset+k*.005,ww,dd,.004+k*h*.35,top,facades[(j+1)%3],green,.13)
                    lot.box(xx,offset+k*.005-dd*.47,ww,.0029,top,top+.0011,plaster)
                if j<4:
                    lot.box(xx+.019,.007,.014,.006,.020,.0236,facades[2],roofs[0])
        ob=body.finish('Civic / '+name,civic);ob['Station coordinates (km)']=(cx,ss)
    whole['Renewed building lots']=selected_total
    whole['Original surveyed lots']=original_total
    whole['Typologies']='Courtyards, terrace slabs, northlight workshops, lane houses, bridged housing, staggered loggia slabs'
    whole['Counts by typology']=typcounts;whole['Obsolete shop or rooftop lighting removed']=lamp_removed
    print('URBAN FORM V2:',selected_total,'refitted lots of',original_total,
          '; typologies',typcounts,';',len(sites),'civic sites;',lamp_removed,'old light elements removed;',
          round(time.perf_counter()-started,1),'s',flush=True)
