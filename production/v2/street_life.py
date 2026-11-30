"""Survey-based street dressing, curb furniture and local surface treatments.

Run after urban_form on an open V1/V2 habitat. Geometry Nodes instance a small
editable vehicle/furniture library on the existing city. No camera changes.
"""
import math
import random
from collections import defaultdict
from pathlib import Path


def build():
    import bpy
    import numpy as np
    from mathutils import Vector,Matrix
    sc=bpy.context.scene;root=bpy.data.collections.get('ASIA ONE  /  CIVIL HABITAT')
    if not root:raise RuntimeError('Build or open the city first.')
    if bpy.data.collections.get('V2 / Streets in use'):return
    feature=bpy.data.collections.new('V2 / Streets in use');root.children.link(feature)
    source=bpy.data.collections.new('Street assets / edit original masters');source.use_fake_user=True
    rand=random.Random(375103);tau=math.tau;length=4*tau
    colours=[]
    def mat(name,c,metal=.0,rough=.54,emit=0):
        m=bpy.data.materials.new('Streets / '+name);m.diffuse_color=(*c,1);m.use_nodes=True
        nt=m.node_tree;nt.nodes.clear()
        bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.inputs['Base Color'].default_value=(*c,1)
        bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
        bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=emit
        o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(bs.outputs[0],o.inputs[0])
        if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
        colours.append(m);return len(colours)-1
    tar=mat('Patched asphalt',(.075,.082,.083),.06,.79,.031)
    dryroad=mat('Sunlit worn asphalt',(.13,.141,.137),.04,.81,.032)
    stone=mat('Granite pedestrian kerb',(.303,.314,.294),.05,.69,.037)
    paver=mat('Aggregate footway',(.258,.258,.228),.05,.81,.04)
    fine=mat('Service apron / warm limestone',(.30,.267,.213),.07,.74,.04)
    marking=mat('Worn white pavement paint',(.61,.628,.548),.02,.66,.060)
    yellow=mat('Ochre tactile and traffic paint',(.567,.41,.16),.04,.65,.062)
    metal=mat('Satin metal and alloy wheel',(.46,.483,.458),.66,.38,.044)
    steel=mat('Mineral grey poles',(.224,.257,.246),.51,.47,.038)
    rim=mat('Graphite hardware',(.054,.068,.069),.38,.49,.028)
    tyre=mat('Worn tyres',(.031,.033,.029),.04,.71,.016)
    glazed=mat('Smoked automotive glass',(.067,.136,.151),.40,.22,.052)
    glass2=mat('Reflected side glazing',(.14,.22,.226),.37,.24,.08)
    wood=mat('Oiled bench timber',(.287,.169,.083),.08,.63,.055)
    warm=mat('Interior warm glass',(.75,.60,.37),.09,.37,.65)
    head=mat('Road headlamp',(.87,.87,.75),.10,.33,1.3)
    red=mat('Rear lens',(.69,.052,.022),.11,.36,.9)
    signalgreen=mat('Signal / muted green',(.11,.47,.32),.04,.34,1.)
    paints=[mat('Vehicle enamel '+name,c,.44,.34,.032) for name,c in (
        ('ivory',(.56,.57,.514)),('pale silver',(.37,.40,.407)),('blue grey',(.116,.184,.209)),
        ('warm ochre',(.439,.258,.102)),('leaf',(.187,.254,.191)),('oxide red',(.353,.117,.077)))]
    textiles=[mat('Fabric '+str(i),c,0,.84,.052) for i,c in enumerate(
        ((.15,.21,.23),(.42,.281,.129),(.38,.20,.145),(.31,.314,.277),(.213,.26,.215)))]
    skin=mat('Distant skin',(.43,.267,.191),0,.61,.048)
    nodeskin=mat('Street shrub leaves',(.074,.16,.079),0,.90,.053)
    def pos(x,s,h):
        a=s*.25;r=4-h
        return (x,r*math.cos(a),r*math.sin(a))
    def roadpos(x,s,h_m):
        return pos(x,s,h_m*.001)
    class Mesh:
        def __init__(self):
            self.v=[];self.faces=[];self.mi=[]
        def pts(self,arr):
            i=len(self.v);self.v.extend(tuple(q) for q in arr);return i
        def face(self,ids,m):
            self.faces.append(tuple(ids));self.mi.append(m)
        def poly(self,pts,m):
            k=self.pts(pts);self.face(tuple(range(k,k+len(pts))),m)
        def data(self,name,factor=1):
            me=bpy.data.meshes.new(name)
            me.from_pydata(self.v if factor==1 else [tuple(q*factor for q in v) for v in self.v],[],self.faces,shade_flat=True)
            for m in colours:me.materials.append(m)
            me.polygons.foreach_set('material_index',self.mi);me.update()
            return me
    def box(b,x,y,z,L,W,H,m):
        k=b.pts([(x+u*L*.5,y+v*W*.5,z+w*H*.5) for w in (-1,1) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))])
        for f in ((0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)):
            b.face(tuple(k+j for j in f),m)
    def cyl(b,p,q,r,m,n=7):
        P,Q=Vector(p),Vector(q);D=(Q-P).normalized()
        ref=Vector((0,1,0)) if abs(D.y)<.88 else Vector((0,0,1))
        a=D.cross(ref).normalized();u=D.cross(a).normalized()
        ring=[(a*math.cos(tau*j/n)+u*math.sin(tau*j/n))*r for j in range(n)]
        k=b.pts([P+v for v in ring]+[Q+v for v in ring])
        for j in range(n):
            m2=(j+1)%n;b.face((k+j,k+m2,k+n+m2,k+n+j),m)
        b.face(tuple(k+n+j for j in range(n)),m)
    def cylinder_y(b,x,y,z,r,w,m,n=12):
        cyl(b,(x,y-w/2,z),(x,y+w/2,z),r,m,n)
        cyl(b,(x,y+w/2,z),(x,y+w/2+.001,z),r*.61,metal,10)
        cyl(b,(x,y-w/2,z),(x,y-w/2-.001,z),r*.61,metal,10)
    templates={};points=defaultdict(list)
    def register(name,m):
        ob=bpy.data.objects.new('Master / '+name,m.data('Master / '+name,.001))
        source.objects.link(ob);templates[name]=ob
        return name
    def register_car(kind,paint):
        b=Mesh();c=paints[paint];bus=kind=='bus';van=kind=='van'
        if bus:
            L,W=11.55,2.45
            box(b,0,0,1.72,L,W,2.64,c)
            for k in (-1,1):
                y=k*(W*.5+.012)
                box(b,0,y,2.11,L*.945,.022,1.05,rim)
                for j in range(8):
                    x=-4.66+j*1.32
                    box(b,x,y+k*.018,2.15,1.17,.021,.83,glass2 if j%3 else warm)
                if k<0:
                    for x in (-2.0,4.05):
                        box(b,x,y+k*.035,1.58,1.31,.040,2.20,rim)
                        for xo in (-.31,.31):box(b,x+xo,y+k*.062,1.71,.52,.020,1.85,glass2)
                box(b,-.8,y+k*.016,1.10,9.41,.030,.12,yellow)
            for k in (-1,1):
                box(b,k*5.79,0,2.13,.045,2.19,1.14,glazed)
            box(b,5.81,0,2.73,.022,1.42,.19,warm)
            box(b,1.72,0,3.17,2.72,1.54,.23,metal)
            for j in range(8):box(b,.63+j*.30,0,3.29,.11,1.27,.018,rim)
            L2=3.47;W2=1.19;R=.488
        elif van:
            L,W=5.43,1.95
            box(b,-.58,0,1.42,3.89,W,1.95,c);box(b,2.0,0,.87,1.02,W*.95,.85,c)
            for k in (-1,1):
                b.poly([(.80,k*.98,1.15),(2.43,k*.91,1.15),(1.77,k*.88,2.23),(.80,k*.98,2.23)],glass2)
                box(b,-.42,k*.985,1.43,2.44,.014,.038,metal)
            b.poly([(2.47,-.91,1.23),(2.47,.91,1.23),(1.77,.875,2.23),(1.77,-.875,2.23)],glazed)
            b.poly([(.80,-.98,2.25),(1.78,-.875,2.25),(1.78,.875,2.25),(.80,.98,2.25)],c)
            L2=1.67;W2=.953;R=.349
        else:
            station=kind=='estate';L=4.68 if station else 4.40;W=1.77
            # Continuous closed body profile with raked glass and contiguous
            # front/rear doors. Their wheel centers sit on the paved surface.
            rings=[(-L*.5,.70,.70),(-L*.41,.86,.99),(-L*(.37 if station else .25),.85,1.05),
                   (-L*(.31 if station else .16),.716,1.48 if station else 1.39),
                   (L*.133,.712,1.47 if station else 1.38),(L*.30,.841,1.0),(L*.45,.841,.87),(L*.5,.67,.73)]
            prev=None
            for j,(x,hw,top) in enumerate(rings):
                span=[(-hw*.83,.31),(-hw,.49),(-hw,.845),(-hw*.91,top),(hw*.91,top),(hw,.845),(hw,.49),(hw*.83,.31)]
                i=b.pts([(x,y,z) for y,z in span])
                if prev is not None:
                    for k in range(8):
                        k2=(k+1)%8
                        sidepane=k in (2,4) and j in (3,4,5)
                        m=glazed if (k==3 and j in (3,5)) or sidepane else c
                        b.face((prev+k,prev+k2,i+k2,i+k),m)
                else:b.face(tuple(i+k for k in range(7,-1,-1)),c)
                prev=i
            b.face(tuple(prev+k for k in range(8)),c)
            for side in (-1,1):
                box(b,.03,side*.749,1.105,.078,.036,.44,rim)
                box(b,.71,side*.913,.887,.153,.138,.079,c)
                for xx in (-.66,.47):box(b,xx,side*.828,.825,.154,.041,.036,metal)
            L2=1.32;W2=.801;R=.315
        for x in (-L2,L2):
            for side in (-1,1):cylinder_y(b,x,side*W2,R,R,.15 if not bus else .23,tyre,12)
        for side in (-1,1):
            box(b,L*.5+.016,side*W*.31,.78 if bus else .67,.034,W*.145,.071,head)
            box(b,-L*.5-.015,side*W*.31,.80 if bus else .66,.033,W*.117,.098,red)
        return register(kind+' '+str(paint),b)
    cars=[register_car('saloon',i) for i in range(6)]
    estates=[register_car('estate',i) for i in (0,2,4)]
    vans=[register_car('van',i) for i in (0,1,2,3)]
    buses=[register_car('bus',i) for i in (0,2,3)]
    def fixtures():
        b=Mesh()
        for y in (-1.01,1.01):
            cyl(b,(-2.02,y,0),(-2.02,y,2.53),.057,steel)
            cyl(b,(2.02,y,0),(2.02,y,2.53),.057,steel)
        box(b,0,0,2.64,4.78,2.27,.17,metal)
        box(b,0,-1.0,1.25,4.08,.048,2.26,glass2)
        box(b,-1.93,0,1.28,.063,1.81,2.30,glazed)
        box(b,0,-.45,.49,2.92,.46,.13,wood)
        for xx in (-.91,.91):box(b,xx,-.45,.251,.09,.28,.47,rim)
        box(b,2.05,.16,1.62,.084,1.05,.92,warm)
        box(b,2.05,.2,2.02,.125,1.20,.20,paints[2])
        register('bus shelter',b)
        b=Mesh()
        cyl(b,(0,0,0),(0,0,5.54),.077,steel,8)
        cyl(b,(0,0,5.51),(.15,.87,5.91),.054,steel,7)
        box(b,.15,1.11,5.89,.28,.70,.14,metal);box(b,.15,1.11,5.81,.22,.54,.039,head)
        register('curved street lamp',b)
        b=Mesh();cyl(b,(0,0,0),(0,0,3.81),.071,steel,8)
        box(b,0,0,3.13,.23,.327,.91,rim)
        for row,m in enumerate((signalgreen,yellow,red)):
            cyl(b,(.114,0,2.89+row*.237),(.145,0,2.89+row*.237),.077,m,10)
        register('three aspect signal',b)
        b=Mesh()
        box(b,0,0,.12,4.15,2.6,.24,paver)
        box(b,-.81,-.55,1.22,2.19,.88,2.28,paints[4])
        box(b,.16,.29,.90,2.72,.70,1.38,wood)
        for i in range(4):
            box(b,-1.11+i*.63,.34,1.66,.43,.31,.20,paints[i%4])
        for xx in (-1.77,1.77):
            for yy in (-.98,.98):cyl(b,(xx,yy,.12),(xx,yy,2.61),.056,metal)
        for i in range(7):
            y=-1.16+i*.335
            b.poly([(-2.09,y,2.73-.14*abs(y)),(2.09,y,2.73-.14*abs(y)),
                    (2.09,y+.34,2.73-.14*abs(y+.34)),(-2.09,y+.34,2.73-.14*abs(y+.34))],
                   paints[3] if i%2 else paints[0])
        register('neighbourhood produce stall',b)
        b=Mesh()
        for j in (-1,1):box(b,j*.64,0,.24,.095,.33,.46,rim)
        for j in (-.16,0,.16):box(b,0,j,.49,1.88,.12,.11,wood)
        box(b,0,-.25,.746,1.88,.085,.19,wood)
        register('sidewalk bench',b)
        b=Mesh();box(b,0,0,.28,1.30,1.30,.54,stone)
        cyl(b,(0,0,.52),(0,0,1.55),.082,wood,6)
        for k in range(9):
            a=k*tau/9;q=(k+1)*tau/9
            p1=(.72*math.cos(a),.66*math.sin(a),1.57)
            p2=(.72*math.cos(q),.66*math.sin(q),1.57)
            b.poly([(0,0,1.08),p2,p1],nodeskin);b.poly([p1,p2,(.1,-.06,2.23)],nodeskin)
        register('boxwood planter',b)
        b=Mesh()
        cyl(b,(0,0,0),(0,0,2.37),.030,metal,8)
        top=b.pts([(0,0,2.56)]+[(1.29*math.cos(tau*k/8),1.29*math.sin(tau*k/8),2.15) for k in range(8)])
        for k in range(8):b.face((top,top+1+k,top+1+(k+1)%8),paints[3] if k%2 else paints[0])
        cyl(b,(0,0,.66),(0,0,.76),.49,wood,14)
        for k in range(4):
            a=(k+.18)*tau/4;xx,yy=.83*math.cos(a),.83*math.sin(a)
            box(b,xx,yy,.47,.38,.37,.08,wood)
            for u in (-.14,.14):
                for v in (-.13,.13):cyl(b,(xx+u,yy+v,.03),(xx+u,yy+v,.43),.021,rim,5)
        register('cafe parasol and tables',b)
        for i in range(5):
            b=Mesh();c=textiles[i];step=.14*(1 if i%2 else -1)
            for side in (-1,1):
                cyl(b,(0,side*.079,.88),(side*step,side*.082,.45),.066,rim)
                cyl(b,(side*step,side*.082,.45),(side*step*1.31,side*.084,.08),.049,rim)
                box(b,side*step*1.31+.045,side*.084,.050,.226,.099,.079,rim)
                cyl(b,(.018,side*.168,1.33),(-side*step*.45,side*.206,1.08),.046,c)
                cyl(b,(-side*step*.45,side*.206,1.08),(-side*step*.73,side*.194,.91),.036,c)
            shape=[(.78,.14,.15),(.97,.124,.15),(1.28,.144,.199),(1.39,.094,.165)];before=None
            for z,rx,ry in shape:
                nn=b.pts([(math.cos(tau*j/8)*rx,math.sin(tau*j/8)*ry,z) for j in range(8)])
                if before is not None:
                    for j in range(8):b.face((before+j,before+(j+1)%8,nn+(j+1)%8,nn+j),c)
                before=nn
            cyl(b,(.028,0,1.41),(.037,0,1.60),.09,skin,8)
            cyl(b,(.03,0,1.60),(.026,0,1.69),.089,rim,8)
            register('pedestrian '+str(i),b)
    fixtures()
    # Cylindrical projection of eight-metre photographic surface patches keeps
    # physical resolution equal on the floor, walls and overhead streets.
    def surface_group():
        ng=bpy.data.node_groups.new('Street surfaces / metric cylinder projection','ShaderNodeTree')
        sock=ng.interface.new_socket(name='Metres per tile',in_out='INPUT',socket_type='NodeSocketFloat');sock.default_value=6.
        ng.interface.new_socket(name='UV',in_out='OUTPUT',socket_type='NodeSocketVector')
        n=ng.nodes;link=ng.links.new
        inp=n.new('NodeGroupInput');out=n.new('NodeGroupOutput')
        posn=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');link(posn.outputs['Position'],sep.inputs[0])
        def op(kind,a,b):
            nn=n.new('ShaderNodeMath');nn.operation=kind
            for i,s in enumerate((a,b)):
                if isinstance(s,(float,int)):nn.inputs[i].default_value=s
                else:link(s,nn.inputs[i])
            return nn.outputs[0]
        factor=op('DIVIDE',1000.,inp.outputs[0]);sx=op('MULTIPLY',sep.outputs[0],factor)
        a=op('ARCTAN2',sep.outputs[2],sep.outputs[1]);sy=op('MULTIPLY',op('MULTIPLY',a,4.),factor)
        uv=n.new('ShaderNodeCombineXYZ');link(sx,uv.inputs[0]);link(sy,uv.inputs[1]);link(uv.outputs[0],out.inputs[0])
        for i,nd in enumerate(n):nd.location=((i%4)*185,-(i//4)*165)
        return ng
    projection=surface_group()
    # Coarse expansion joints and occasional duct covers are deliberately on a
    # different scale from the photographed grit. Both remain readable from
    # an elevated station without imposing a synthetic rectangular street grid.
    nr=np.random.default_rng(78111);sz=512
    pat=np.ones((sz,sz,4),np.float32);pat[:,:,:3]=(.74,.755,.729)
    for y0 in range(0,sz,64):
        for x0 in range(-32 if (y0//64)%2 else 0,sz,95):
            xx=max(0,x0);x1=min(sz,x0+95);y1=min(sz,y0+64)
            shade=nr.uniform(.87,1.05)
            pat[y0:y1,xx:x1,:3]*=shade
            pat[y0:y0+2,xx:x1,:3]*=.61
            if x0>=0:pat[y0:y1,x0:x0+2,:3]*=.64
    for cx,cy in ((76,101),(374,358)):
        yy,xx=np.mgrid[:sz,:sz];rr=np.hypot(xx-cx,yy-cy)
        pat[rr<7,:3]=(.34,.35,.32);pat[(rr>5.4)&(rr<6.7),:3]=(.64,.65,.61)
    pat[:,:,:3]+=nr.normal(0,.021,(sz,sz,1))
    joints=bpy.data.images.new('Street surfaces / expansion joints and service covers',sz,sz,alpha=False)
    joints.colorspace_settings.name='Non-Color';joints.pixels.foreach_set(np.clip(pat,0,1).ravel());joints.update();joints.pack()
    scanbase=Path(__file__).resolve().parents[2]/'media'/'surfaces'
    scans={}
    for nam in ('concrete_floor_02','granite_tile'):
        path=scanbase/(nam+'_diff_2k.jpg')
        if path.is_file():
            im=next((im for im in bpy.data.images if Path(bpy.path.abspath(im.filepath)).name==path.name),None)
            if im is None:im=bpy.data.images.load(str(path),check_existing=True)
            if not im.packed_file:im.pack()
            scans[nam]=im
    def texture(mat,scan,size,amount):
        if scan not in scans:return
        nt=mat.node_tree;n=nt.nodes;bs=next((nn for nn in n if nn.type=='BSDF_PRINCIPLED'),None)
        if not bs:return
        base=bs.inputs['Base Color'];linked=base.links[0].from_socket if base.links else None;prior=tuple(base.default_value)
        frame=n.new('NodeFrame');frame.label='Street-scale photographic ground finish'
        proj=n.new('ShaderNodeGroup');proj.node_tree=projection;proj.inputs[0].default_value=size
        pic=n.new('ShaderNodeTexImage');pic.image=scans[scan];nt.links.new(proj.outputs[0],pic.inputs[0])
        mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=amount
        if linked:nt.links.new(linked,mix.inputs[1])
        else:mix.inputs[1].default_value=prior
        nt.links.new(pic.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],base)
        for j,nd in enumerate((proj,pic,mix)):nd.parent=frame;nd.location=(j*190,0)
        if mat.name.startswith('City / Civic ground'):
            p2=nt.nodes.new('ShaderNodeGroup');p2.node_tree=projection;p2.inputs[0].default_value=27.2
            t2=nt.nodes.new('ShaderNodeTexImage');t2.image=joints;nt.links.new(p2.outputs[0],t2.inputs[0])
            m2=nt.nodes.new('ShaderNodeMixRGB');m2.blend_type='MULTIPLY';m2.inputs[0].default_value=.88
            nt.links.new(mix.outputs[0],m2.inputs[1]);nt.links.new(t2.outputs[0],m2.inputs[2]);nt.links.new(m2.outputs[0],base)
            for j,nd in enumerate((p2,t2,m2)):nd.parent=frame;nd.location=(j*190,-220)
    for m in list(bpy.data.materials):
        if not m.name.startswith('City /'):continue
        if 'Civic ground /' in m.name or 'Local streets / recycled' in m.name:
            texture(m,'concrete_floor_02',4.4,.70)
    texture(colours[paver],'granite_tile',2.8,.65);texture(colours[fine],'concrete_floor_02',3.8,.64)
    texture(colours[tar],'concrete_floor_02',3.4,.65);texture(colours[dryroad],'concrete_floor_02',4.0,.69)
    # Locate every real street by its original ribbon polygons. Intersection
    # endpoints are later joined by position and direction, not guessed from
    # a regular rectilinear grid.
    def arrays(me):
        v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v)
        v=v.reshape(-1,3);l=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',l)
        n=len(me.polygons);m=np.empty(n,'i');o=np.empty(n,'i')
        me.polygons.foreach_get('material_index',m);me.polygons.foreach_get('loop_start',o)
        return v,l,m,o,np.diff(np.append(o,len(l)))
    def unwrap(pts):
        x=pts[...,0];s=np.arctan2(pts[...,2],pts[...,1])*4
        return np.stack([x,s],axis=-1)
    roadlist=[];junction=defaultdict(list)
    for ob in root.all_objects:
        if not ob.name.startswith('Road and walking network'):continue
        v,l,mi,of,sz=arrays(ob.data)
        names=[m.name if m else '' for m in ob.data.materials]
        major={i for i,s in enumerate(names) if 'Boulevard /' in s or 'Regional boulevard' in s or 'Collector avenue' in s}
        local={i for i,s in enumerate(names) if s.endswith(' / Local street')}
        sel=np.flatnonzero(np.isin(mi,list(major|local))&(sz==4))
        ps=unwrap(v[l[of[sel,None]+np.arange(4)]])
        ps[:,:,1]=ps[:,0:1,1]+(ps[:,:,1]-ps[:,0:1,1]+length/2)%length-length/2
        aa=(ps[:,0]+ps[:,3])*.5;bb=(ps[:,1]+ps[:,2])*.5
        lens=np.linalg.norm(bb-aa,axis=1);ww=np.linalg.norm(ps[:,3]-ps[:,0],axis=1)
        for j,k in enumerate(sel):
            if lens[j]<.008 or lens[j]>.31 or ww[j]<.003:continue
            ax,ay=aa[j];bx,by=bb[j];ay%=length;by=ay+(by-ay+length/2)%length-length/2
            ll=float(lens[j]);dx=float((bx-ax)/ll);ds=float((by-ay)/ll)
            rr=(float(ax),float(ay),float(bx),float(by),dx,ds,float(ww[j]),ll,mi[k] in major)
            index=len(roadlist);roadlist.append(rr)
            for x,y,sign in ((ax,ay,1),(bx,by,-1)):
                key=(round(x*1250),round((y%length)*1250))
                junction[key].append((index,sign))
    # Eight-metre occupancy cells conservatively veto additions through built
    # footprints, water and the parks that have a separate landscape department.
    cell=.008;NX=math.ceil(45/cell);NY=math.ceil(length/cell)
    occupied=np.zeros((NY,NX),np.uint8)
    def rasterize(ob,mode):
        v,l,mi,of,sz=arrays(ob.data);names=[m.name if m else '' for m in ob.data.materials]
        if mode==2:
            slots=[i for i,s in enumerate(names) if ('Grass' in s or 'Reservoir /' in s or 'Clay playing' in s)]
            sel=np.flatnonzero(np.isin(mi,slots))
        else:
            normal=np.empty(len(mi)*3,'f');ob.data.polygons.foreach_get('normal',normal);normal=normal.reshape(-1,3)
            first=v[l[of]];rh=np.hypot(first[:,1],first[:,2]);h=4-rh
            inward=(-normal[:,1]*first[:,1]-normal[:,2]*first[:,2])/np.maximum(.1,rh)
            area=np.empty(len(mi),'f');ob.data.polygons.foreach_get('area',area)
            sel=np.flatnonzero((h>.006)&(inward>.74)&(area>.000060))
        for k in sel:
            pts=v[l[of[k]:of[k]+sz[k]]];xx=pts[:,0];ss=np.arctan2(pts[:,2],pts[:,1])*4
            ss=ss[0]+(ss-ss[0]+length/2)%length-length/2
            margin=.0013 if mode==1 else .0005
            xmin=max(0,math.floor((xx.min()-margin)/cell));xmax=min(NX,math.ceil((xx.max()+margin)/cell))
            if xmin>=xmax:continue
            s0=float(ss.min())-margin;s1=float(ss.max())+margin
            miny=math.floor((s0%length)/cell);maxy=min(NY,math.ceil((s1%length)/cell))
            if miny<=maxy:occupied[miny:maxy,xmin:xmax]|=mode
            else:
                occupied[miny:,xmin:xmax]|=mode;occupied[:maxy,xmin:xmax]|=mode
    for ob in root.all_objects:
        if ob.type!='MESH':continue
        if ob.name.startswith(('Building fabric','Renewed city blocks','Interchange cores','Civic /','Luyin / apartments')):
            rasterize(ob,1)
        elif ob.name.startswith(('Urban forest and basins','Linear parks /','Luyin / contoured')):
            rasterize(ob,2)
    # Scanned buildings are instanced. Their point emitters hold orientation,
    # independent XYZ scale and a measured prototype index rather than faces.
    # Reconstruct the conservative projected footprint before placing furniture.
    surveyed=bpy.data.collections.get('Building library / Shinjuku photogrammetric survey')
    if surveyed:
        models=sorted(surveyed.objects,key=lambda ob:ob.name)
        bounds=np.asarray([[max(p[j] for p in ob.bound_box)-min(p[j] for p in ob.bound_box)
                            for j in (0,1)] for ob in models],'f')
        for ob in root.all_objects:
            if not ob.name.startswith('Surveyed neighbourhood'):continue
            me=ob.data;n=len(me.vertices)
            if not n or not all(k in me.attributes for k in ('orientation','rest_scale','building_index')):continue
            loc=np.empty(n*3,'f');me.vertices.foreach_get('co',loc);loc=loc.reshape(-1,3)
            rot=np.empty(n*3,'f');me.attributes['orientation'].data.foreach_get('vector',rot);rot=rot.reshape(-1,3)
            scale=np.empty(n*3,'f');me.attributes['rest_scale'].data.foreach_get('vector',scale);scale=scale.reshape(-1,3)
            choices=np.empty(n,'i');me.attributes['building_index'].data.foreach_get('value',choices)
            dims=bounds[choices]*scale[:,:2]
            a=np.arctan2(loc[:,2],loc[:,1]);cs=np.cos(rot[:,1])*np.cos(rot[:,2])
            sn=-np.sin(a)*np.cos(rot[:,1])*np.sin(rot[:,2])-np.cos(a)*np.sin(rot[:,1])
            w=(abs(cs)*dims[:,0]+abs(sn)*dims[:,1])*.5+.001
            d=(abs(sn)*dims[:,0]+abs(cs)*dims[:,1])*.5+.001
            for xx,yy,hw,hd in zip(loc[:,0],np.mod(a*4,length),w,d):
                x0=max(0,int((xx-hw)/cell));x1=min(NX,math.ceil((xx+hw)/cell))
                y0=math.floor(((yy-hd)%length)/cell);y1=min(NY,math.ceil(((yy+hd)%length)/cell))
                if y0<y1:occupied[y0:y1,x0:x1]|=1
                else:occupied[y0:,x0:x1]|=1;occupied[:y1,x0:x1]|=1
    def occ(x,s):
        if not 0<=x<45:return 3
        return int(occupied[min(NY-1,int((s%length)/cell)),min(NX-1,int(x/cell))])
    def nearby(x,y):
        def distance(s):return abs((y-s+length/2)%length-length/2)
        if abs(x-6.88)<.98 and distance(.83)<.95:return 2
        if abs(x-7.82)<1.52 and distance(14.04)<1.10:return 2
        if abs(x-6.38)<.81 and distance(21.02)<.62:return 2
        if abs(x-7.26)<1.1 and distance(12.02)<.81:return 2
        return 1 if x<16.2 else 0
    def no_quay(x,s):return not(3.55<x<6.82 and abs(s-18.85)<.71)
    def prop(name,x,s,h,dx,ds,scale=1.):
        points[name].append((x,s,float(h),float(dx),float(ds),scale))
    def localxy(x,y,tx,ty,u,v):
        return x+(u*tx-v*ty)*.001,y+(u*ty+v*tx)*.001
    def rect(m,x,y,dx,ds,L,W,z,mi):
        ps=[]
        for u,v in ((-L/2,-W/2),(L/2,-W/2),(L/2,W/2),(-L/2,W/2)):
            xx,ss=localxy(x,y,dx,ds,u,v);ps.append(roadpos(xx,ss,z))
        m.poly(ps,mi)
    def disk(m,x,y,dx,ds,r,z,mi):
        m.poly([roadpos(*localxy(x,y,dx,ds,math.cos(tau*j/20)*r,math.sin(tau*j/20)*r),z)
                for j in range(20)],mi)
    def ribbon(m,rr,lat,width,z,mi,u0=0,u1=1):
        ax,ay,bx,by,dx,ds,_,ll,_=rr
        xa,ya=localxy(ax,ay,dx,ds,ll*1000*u0,lat)
        xb,yb=localxy(ax,ay,dx,ds,ll*1000*u1,lat)
        m.poly([roadpos(xa+ds*width*.0005,ya-dx*width*.0005,z),roadpos(xb+ds*width*.0005,yb-dx*width*.0005,z),
                roadpos(xb-ds*width*.0005,yb+dx*width*.0005,z),roadpos(xa-ds*width*.0005,ya+dx*width*.0005,z)],mi)
    # Inhabited blocks, curbside traffic and service courts.
    paving=Mesh();ink=Mesh();crossings=0;parklets=0;real_lamps=0
    for i,rr in enumerate(roadlist):
        ax,ay,bx,by,dx,ds,width,ll,major=rr;mid=(ax+bx)*.5;ms=(ay+by)*.5%length
        focus=nearby(mid,ms);w=width*1000
        if not no_quay(mid,ms) or occ(mid,ms)&2 or (w<8 and occ(mid,ms)&1):continue
        if rand.random()>(1 if focus==2 else .47 if focus==1 else .13):continue
        wide=w>=9
        # Asphalt is narrow and dark; warm brighter footways and light kerbs
        # visually separate the carriageway from large civic forecourts.
        if focus==2 or major:
            ribbon(paving,rr,0,max(2.9,w*.72),1.82,tar if wide else dryroad)
        for side in (-1,1):
            edge=w*.41;walk=(2.2 if major else 1.42) if wide else .72
            if focus==2 or major or rand.random()<.45:
                ribbon(paving,rr,side*(edge+walk*.5),walk,1.93,paver)
                ribbon(paving,rr,side*(edge+.02),.20,1.98,stone)
                if focus==2:
                    ribbon(paving,rr,side*(edge-.20),.105,1.86,marking,.05,.92)
            # A service lane has a slower occupancy and many empty kerb lengths.
            n=round(ll*1000/(14.0 if major else 17.5)) if focus==2 else round(ll*1000/27.)
            for j in range(max(1,n)):
                if rand.random()>(.63 if focus==2 else .43 if focus==1 else .29):continue
                frac=(j+rand.uniform(.27,.73))/max(n,1)
                if frac*ll<.007 or (1-frac)*ll<.007:continue
                v=side*(w*.285 if wide else w*.20)
                x,s=localxy(ax,ay,dx,ds,frac*ll*1000,v)
                if occ(x,s)&3:continue
                P=rand.random()
                choices=vans if P<.105 else estates if P<.36 else cars
                if major and focus and .43<frac<.77 and rand.random()<.011:choices=buses
                prop(rand.choice(choices),x,s,1.91 if focus==2 or major else 1.57,dx*side,ds*side,rand.uniform(.93,1.06))
            if not wide:continue
            v=side*(edge+walk*.56)
            for j in range(2 if focus==2 else 1):
                if rand.random()>(.79 if focus==2 else .16):continue
                t=rand.uniform(.12,.87)
                x,s=localxy(ax,ay,dx,ds,t*ll*1000,v)
                if occ(x,s)&3:continue
                prop('pedestrian '+str(rand.randrange(5)),x,s,1.97,dx*side,ds*side,rand.uniform(.92,1.06))
            # Test the complete footprint of each service court against actual
            # urban/park geometry. Lots without 8–14 m free depth keep their walk.
            if rand.random()>(.42 if focus==2 else .031 if focus==1 else .009):continue
            sideoff=side*(edge+walk+5.7)
            t=rand.uniform(.27,.75);u=t*ll*1000
            x,s=localxy(ax,ay,dx,ds,u,sideoff)
            ra=rand.uniform(7.8,14.5);rb=4.35
            corners=[localxy(x,s,dx,ds,h,vv) for h in (-ra,-ra*.43,0,ra*.43,ra) for vv in (-rb,0,rb)]
            if not all(no_quay(xx,ss) and occ(xx,ss)==0 for xx,ss in corners):continue
            for xx,ss in corners:occupied[int((ss%length)/cell),int(xx/cell)]|=4
            parklets+=1
            if rand.random()<.42 and focus:
                rect(paving,x,s,dx,ds,2*ra,2*rb,1.86,fine)
                xx,ss=localxy(x,s,dx,ds,-ra*.40,.65*side)
                prop('neighbourhood produce stall',xx,ss,1.89,dx*side,ds*side)
                for off in (-.16,.25,.48):
                    xx,ss=localxy(x,s,dx,ds,ra*off,-.9*side)
                    angle=rand.uniform(0,tau);prop('pedestrian '+str(rand.randrange(5)),xx,ss,1.90,math.cos(angle),math.sin(angle))
                xx,ss=localxy(x,s,dx,ds,ra*.55,2.0*side)
                prop('sidewalk bench',xx,ss,1.87,dx*side,ds*side)
                xx,ss=localxy(x,s,dx,ds,ra*.76,-2.4*side)
                prop('boxwood planter',xx,ss,1.88,dx,ds)
            else:
                rect(paving,x,s,dx,ds,2*ra,2*rb,1.82,dryroad)
                n=max(3,int((2*ra-2.7)/2.58))
                for k in range(n+1):
                    xo=(k-n*.5)*2.58
                    xx,ss=localxy(x,s,dx,ds,xo,side*1.02)
                    rect(ink,xx,ss,-ds,dx,4.85,.166,1.91,marking)
                    if k<n and rand.random()<.65:
                        xx,ss=localxy(x,s,dx,ds,xo+1.29,side*1.18)
                        prop(rand.choice(cars+estates),xx,ss,1.90,-side*ds,side*dx)
                xx,ss=localxy(x,s,dx,ds,0,side*3.43)
                rect(ink,xx,ss,dx,ds,n*2.58,.168,1.91,marking)
            if major and rand.random()<.35:
                xx,ss=localxy(x,s,dx,ds,ra*.65,-side*rb*.66)
                prop('bus shelter',xx,ss,1.94,dx*side,ds*side)
    # Street shoulders only populate a small fraction of a 350 m urban block.
    # Drive narrow local mews from a *real* edge towards occupied frontages,
    # stopping at the first building, park or previously reserved public space.
    # These service approaches are most numerous near the stadium and stations.
    accesses=0;inner_courts=0;courtyard_entries=[]
    connected=np.zeros((NY,NX),np.bool_)
    def node_at(x,s):
        return (min(NY-1,int((s%length)/cell)),min(NX-1,max(0,int(x/cell))))
    for rr in roadlist:
        ax,ay,bx,by,dx,ds,w,ll,_=rr
        if w<.0065 or not nearby((ax+bx)*.5,(ay+by)*.5)==2:continue
        for k in range(math.ceil(ll/.005)+1):
            f=k/max(1,math.ceil(ll/.005))
            xx=ax+(bx-ax)*f;ss=ay+(by-ay)*f
            if not occ(xx,ss)&3:connected[node_at(xx,ss)]=True
    def reserve(x,s,bit):
        if 0<=x<45:occupied[min(NY-1,int((s%length)/cell)),min(NX-1,int(x/cell))]|=bit
    for rr in roadlist:
        ax,ay,bx,by,dx,ds,width,ll,major=rr
        if width<.007:continue
        mid=(ax+bx)/2;ms=(ay+by)/2%length;focus=nearby(mid,ms)
        if not focus or not no_quay(mid,ms) or rand.random()>(.89 if focus==2 else .034):continue
        for side in (-1,1):
            frac=rand.uniform(.21,.78);w=width*1000;along=ll*1000*frac
            edge=w*.5+1.61
            ox,os=localxy(ax,ay,dx,ds,along,side*edge)
            tx,ts=-ds*side,dx*side;free=0.;width2=3.
            for dist in range(5,92,4):
                if any(occ(*localxy(ox,os,tx,ts,dist,v))&7 for v in (-width2,0,width2)):break
                free=dist
            if free<17:continue
            accesses+=1
            for dist in range(2,int(free)+1,5):
                point=localxy(ox,os,tx,ts,dist,0);reserve(*point,4);connected[node_at(*point)]=True
            mx,my=localxy(ox,os,tx,ts,free/2-.5,0)
            rect(paving,mx,my,tx,ts,free+1,5.38,1.22,tar)
            for lr in (-1,1):
                qx,qs=localxy(mx,my,tx,ts,0,lr*3.02);rect(paving,qx,qs,tx,ts,free,.70,1.34,paver)
                qx,qs=localxy(mx,my,tx,ts,0,lr*2.69);rect(ink,qx,qs,tx,ts,free,.14,1.39,stone)
            # The turn/head or loading door occurs at the end of the verified
            # usable strip. Vehicles leave a clear centre aisle to the street.
            ex,es=localxy(ox,os,tx,ts,free-2,0)
            disk(paving,ex,es,tx,ts,2.75,1.23,tar)
            for dist in range(8,int(free)-4,9):
                if rand.random()<.68:
                    px,ps=localxy(ox,os,tx,ts,dist,-1.36)
                    prop(rand.choice(vans if rand.random()<.25 else cars),px,ps,1.25,tx,ts)
                px,ps=localxy(ox,os,tx,ts,dist+.6,2.93)
                if rand.random()<.47:prop('pedestrian '+str(rand.randrange(5)),px,ps,1.38,tx,ts)
            if free>31:
                px,ps=localxy(ox,os,tx,ts,5.7,2.28)
                prop('curved street lamp',px,ps,1.3,-tx,-ts)
    # Small open spaces beside real urban buildings: a mixture of loading
    # aprons, paved café terraces, front gardens and household parking. Candidate
    # footprints must lie wholly on unused urban ground and beside a building.
    # Work on an irregular 18 m sampling lattice only within the photographed
    # neighbourhoods, avoiding blank areas being uniformly carpeted with cars.
    favoured=[(6.88,.83,.78,.68),(7.27,12.02,.73,.63),(7.72,14.07,1.1,.77),
              (6.37,21.02,.53,.44)]
    for cx,cs,rx,ry in favoured:
        for xi in range(math.ceil(rx*2/.018)):
            for yi in range(math.ceil(ry*2/.018)):
                x=cx-rx+(xi+rand.uniform(.22,.76))*.018
                s=cs-ry+(yi+rand.uniform(.22,.76))*.018
                if not(0<=x<=45 and no_quay(x,s)) or occ(x,s)!=0:continue
                if (x-cx)**2/rx**2+(s-cs)**2/ry**2>1:continue
                # Work in the direction of the nearest occupied frontage, using
                # opposing samples to establish an existing building access.
                nearest=None
                for angle in (0.,tau/8,tau/4,3*tau/8,tau/2,5*tau/8,3*tau/4,7*tau/8):
                    vx,vy=math.cos(angle),math.sin(angle)
                    for dist in (.009,.017,.025):
                        if occ(x+vx*dist,s+vy*dist)&1:
                            if nearest is None or dist<nearest[0]:nearest=(dist,vx,vy)
                            break
                if nearest is None:continue
                _,vx,vy=nearest;dx,ds=-vy,vx
                W=rand.uniform(5.7,9.4);L=rand.uniform(11.,21.)
                corners=[localxy(x,s,dx,ds,u,v) for u in (-L*.5,0,L*.5) for v in (-W*.5,0,W*.5)]
                if any(occ(xx,sy)!=0 for xx,sy in corners):continue
                for xx,sy in corners:reserve(xx,sy,4)
                inner_courts+=1
                r=rand.random()
                courtyard_entries.append((x,s,dx,ds,W,r<.48 or .67<=r<.81))
                if r<.48:
                    rect(paving,x,s,dx,ds,L,W,1.17,dryroad)
                    n=max(3,int((L-1)/2.55))
                    for j in range(n+1):
                        px,ps=localxy(x,s,dx,ds,(j-n*.5)*2.55,-.37)
                        rect(ink,px,ps,-ds,dx,min(4.85,W-.5),.16,1.28,marking)
                        if j<n and rand.random()<.69:
                            xx,sy=localxy(px,ps,dx,ds,1.28,-.11)
                            prop(rand.choice(cars+estates),xx,sy,1.23,ds,-dx)
                    px,ps=localxy(x,s,dx,ds,0,-min(2.78,W*.43))
                    rect(ink,px,ps,dx,ds,n*2.55,.17,1.28,marking)
                elif r<.67:
                    rect(paving,x,s,dx,ds,L,W,1.17,fine)
                    prop('cafe parasol and tables',x,s,1.24,dx,ds)
                    xx,sy=localxy(x,s,dx,ds,L*.34,W*.24)
                    prop('boxwood planter',xx,sy,1.24,dx,ds)
                    px,ps=localxy(x,s,dx,ds,-L*.37,-W*.16)
                    prop('pedestrian '+str(rand.randrange(5)),px,ps,1.24,-ds,dx)
                elif r<.81:
                    rect(paving,x,s,dx,ds,L,W,1.17,tar)
                    prop(rand.choice(vans),x,s,1.23,dx,ds)
                    for c in (-1,1):
                        xx,sy=localxy(x,s,dx,ds,0,c*W*.43)
                        rect(ink,xx,sy,dx,ds,L-.43,.17,1.28,yellow)
                    for j in range(4):
                        xx,sy=localxy(x,s,dx,ds,L*.3+j*.51,W*.13)
                        rect(ink,xx,sy,(dx+ds)*.707,(ds-dx)*.707,W*.42,.14,1.28,yellow)
                else:
                    rect(paving,x,s,dx,ds,L,W,1.17,paver)
                    for u in (-.34,.34):
                        xx,sy=localxy(x,s,dx,ds,L*u,0)
                        prop('boxwood planter',xx,sy,1.23,dx,ds)
                    prop('sidewalk bench',x,s,1.23,dx,ds)
    # Find a free access from each interior court to the surveyed road or an
    # already-built mews. Neighbouring shops therefore share continuous access
    # instead of reading as detached objects sitting on a featureless slab.
    from collections import deque
    linked_courts=0
    for x,s,fx,fy,wd,motoring in courtyard_entries:
        begin=node_at(x,s)
        if connected[begin]:continue
        previous={begin:None};todo=deque([begin]);end=None
        while todo:
            y0,x0=todo.popleft()
            if connected[y0,x0]:
                end=(y0,x0);break
            if abs(y0-begin[0])+abs(x0-begin[1])>=21:continue
            for yy,xx in ((y0,x0+1),(y0+1,x0),(y0,x0-1),(y0-1,x0)):
                if not(0<=xx<NX and 0<=yy<NY) or (yy,xx) in previous or occupied[yy,xx]&3:continue
                previous[(yy,xx)]=(y0,x0);todo.append((yy,xx))
        if end is None:continue
        path=[]
        while end is not None:
            path.append(end);end=previous[end]
        path.reverse()
        raw=[(x,s)]+[((ix+.5)*cell,(iy+.5)*cell) for iy,ix in path[1:]]
        if len(raw)<2:continue
        def clear_line(a,b):
            L=math.hypot(b[0]-a[0],b[1]-a[1]);n=max(1,math.ceil(L/.003))
            for k in range(1,n):
                q=k/n
                if occ(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q)&3:return False
            return True
        clean=[raw[0]];i=0
        while i<len(raw)-1:
            k=min(i+7,len(raw)-1)
            while k>i+1 and not clear_line(raw[i],raw[k]):k-=1
            clean.append(raw[k]);i=k
        linked_courts+=1
        W=3.55 if motoring else 2.07
        zz=1.15 if motoring else 1.16
        for a,b in zip(clean,clean[1:]):
            L=math.hypot(b[0]-a[0],b[1]-a[1])
            if L<.0003:continue
            dx=(b[0]-a[0])/L;ds=(b[1]-a[1])/L
            xx=(a[0]+b[0])*.5;ss=(a[1]+b[1])*.5
            rect(paving,xx,ss,dx,ds,L*1000+.15,W,zz,tar if motoring else fine)
            disk(paving,a[0],a[1],dx,ds,W*.50,zz+.004,tar if motoring else fine)
            if L>.012:
                for side in (-1,1):
                    ex,es=localxy(xx,ss,dx,ds,0,side*(W*.50+.075))
                    rect(ink,ex,es,dx,ds,L*1000,.15,zz+.055,stone)
                if not motoring and rand.random()<.34:
                    prop('pedestrian '+str(rand.randrange(5)),xx,ss,zz+.05,dx,ds)
            if motoring:
                for q in range(max(1,math.ceil(L/.004))+1):
                    t=q/max(1,math.ceil(L/.004));connected[node_at(a[0]+dx*L*t,a[1]+ds*L*t)]=True
    # At genuine multi-direction junctions, keep the crossing back from the
    # conflict area and place the signal outside the blacktop.
    for key,legs in junction.items():
        if len(legs)<3:continue
        x=key[0]/1250;y=key[1]/1250;focus=nearby(x,y)
        if not no_quay(x,y) or occ(x,y)&2:continue
        branches=[]
        for i,sign in legs:
            rr=roadlist[i];dx=sign*rr[4];ds=sign*rr[5]
            if not any(dx*a[0]+ds*a[1]>.90 for a in branches):branches.append((dx,ds,rr[6]*1000,rr[8]))
        if len(branches)<3 or not any(abs(b[0]*branches[0][0]+b[1]*branches[0][1])<.66 for b in branches[1:]):continue
        major=any(b[3] for b in branches)
        if rand.random()>(.98 if focus==2 else (.46 if major else .14) if focus==1 else .065):continue
        crossings+=1
        for dx,ds,w,big in branches:
            if w<6.0:continue
            offset=max(5.40,min(12.5,max(b[2] for b in branches)*.48+2.3))
            xx,ss=localxy(x,y,dx,ds,offset,0)
            if occ(xx,ss)&2:continue
            n=max(4,round(w*.72/.86))
            for j in range(n):
                px,ps=localxy(xx,ss,dx,ds,0,(j-(n-1)*.5)*.86)
                rect(ink,px,ps,dx,ds,2.75,.43,2.02,marking)
            px,ps=localxy(xx,ss,dx,ds,2.55,w*.17)
            rect(ink,px,ps,dx,ds,.26,w*.28,2.02,marking)
            if major and (focus==2 or rand.random()<.35):
                px,ps=localxy(xx,ss,dx,ds,-.63,w*.45+1.12)
                prop('three aspect signal',px,ps,1.96,dx,ds)
    # Give concourses and venues scale even on close oblique views.
    for venue,cx,cs,w,d,angle in (('stadium',6.88,.83,245,184,-.10),
                                   ('market',5.47,19.304,186,89,-.065),
                                   ('transfer',7.27,12.02,247,126,.16)):
        dx,ds=math.cos(angle),math.sin(angle)
        for side in (-1,1):
            for j in range(15):
                xo=(j-7)*w*.061
                xx,ss=localxy(cx,cs,dx,ds,xo,side*(d*.5+1.5))
                if j%3==0:prop('sidewalk bench',xx,ss,3.82,dx*side,ds*side)
                elif j%3==1:prop('boxwood planter',xx,ss,3.84,dx,ds)
                else:
                    for k in range(3):
                        px,ps=localxy(xx,ss,dx,ds,rand.uniform(-2,2),rand.uniform(-1.2,1.2))
                        prop('pedestrian '+str(rand.randrange(5)),px,ps,3.85,dx*side,ds*side)
        if venue=='stadium':
            for q in range(3):
                xx,ss=localxy(cx,cs,dx,ds,-w*.5+3.2,-d*.26+q*9)
                prop('neighbourhood produce stall',xx,ss,3.84,-ds,dx)
    # Replace V1's large horizontal emissive patches by physically sized
    # apertures while keeping the surveyed light pools on streets and facades.
    resized=0
    for ob in root.all_objects:
        if ob.type!='MESH' or not ob.name.startswith('After dusk  /'):continue
        family=ob.name.split('/')[-1].strip()
        if family not in ('interchange and street luminaires','headlamps','shopfronts'):continue
        v,l,mi,of,sz=arrays(ob.data);sel=np.flatnonzero(sz==4)
        if not len(sel):continue
        ii=l[of[sel,None]+np.arange(4)];P=v[ii];center=P.mean(axis=1)
        U=(P[:,1]-P[:,0])*.5;V=(P[:,3]-P[:,0])*.5
        Lu=np.linalg.norm(U,axis=1);Lv=np.linalg.norm(V,axis=1)
        if family=='interchange and street luminaires':capU,capV=.00055,.00019
        elif family=='headlamps':capU,capV=.00058,.00016
        else:capU,capV=.0021,.00024
        U*=np.minimum(1,capU/np.maximum(Lu,1e-8))[:,None];V*=np.minimum(1,capV/np.maximum(Lv,1e-8))[:,None]
        for j,(a,b) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            v[ii[:,j]]=center+a*U+b*V
        ob.data.vertices.foreach_set('co',v.ravel());ob.data.update();resized+=len(sel)
        if family=='interchange and street luminaires':
            for k,p in enumerate(center):
                x=p[0];s=(math.atan2(p[2],p[1])%tau)*4;h=4-math.hypot(p[1],p[2])
                f=nearby(x,s)
                if h>.012 or not no_quay(x,s) or occ(x,s)&3 or rand.random()>(.82 if f==2 else .047 if f else .009):continue
                dx=U[k][0]/max(np.linalg.norm(U[k]),1e-9)
                radial_dir=np.array((0,-math.sin(s/4),math.cos(s/4)))
                ds=float(np.dot(U[k],radial_dir)/max(np.linalg.norm(U[k]),1e-9))
                # The lamp's fitting, not its foot, occupies the original point.
                px,ps=localxy(x,s,dx,ds,-.15,-1.11)
                prop('curved street lamp',px,ps,max(.85,h*1000-5.82),dx,ds);real_lamps+=1
    if paving.faces:
        ob=bpy.data.objects.new('Streets / curb lines, sidewalks and service courts',paving.data('Road edge surfaces'))
        feature.objects.link(ob)
    if ink.faces:
        ob=bpy.data.objects.new('Streets / crossing and parking paint',ink.data('Road paint geometry'));feature.objects.link(ob)
    # Geometry Nodes read the original editable prototype and instantiate it
    # at a surveyed position and curvature-correct tangent in the finished file.
    total=0
    for name,items in points.items():
        if not items:continue
        verts=[];eulers=[];scale=[]
        for x,s,h,dx,ds,scal in items:
            a=s*.25;verts.append(roadpos(x,s,h))
            up=Vector((0,-math.cos(a),-math.sin(a)))
            tangent=Vector((dx,-math.sin(a)*ds,math.cos(a)*ds)).normalized()
            y=up.cross(tangent).normalized();e=Matrix((tangent,y,up)).transposed().to_euler()
            eulers.extend(e);scale.append(scal)
        me=bpy.data.meshes.new(name+' / survey sites');me.from_pydata(verts,[],[])
        rt=me.attributes.new('street orientation','FLOAT_VECTOR','POINT');rt.data.foreach_set('vector',eulers)
        st=me.attributes.new('street scale','FLOAT','POINT');st.data.foreach_set('value',scale)
        ob=bpy.data.objects.new('Street placements / '+name,me);feature.objects.link(ob)
        group=bpy.data.node_groups.new('Street instances / '+name,'GeometryNodeTree')
        group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        nodes=group.nodes;inp=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
        pr=nodes.new('GeometryNodeObjectInfo');pr.inputs['Object'].default_value=templates[name];pr.inputs['As Instance'].default_value=True
        pr.transform_space='ORIGINAL';inst=nodes.new('GeometryNodeInstanceOnPoints')
        ang=nodes.new('GeometryNodeInputNamedAttribute');ang.data_type='FLOAT_VECTOR';ang.inputs['Name'].default_value='street orientation'
        size=nodes.new('GeometryNodeInputNamedAttribute');size.data_type='FLOAT';size.inputs['Name'].default_value='street scale'
        for a,b in [(inp.outputs['Geometry'],inst.inputs['Points']),(pr.outputs['Geometry'],inst.inputs['Instance']),
                    (ang.outputs['Attribute'],inst.inputs['Rotation']),(size.outputs['Attribute'],inst.inputs['Scale']),
                    (inst.outputs['Instances'],out.inputs['Geometry'])]:group.links.new(a,b)
        for nd,xy in ((inp,(-450,250)),(pr,(-450,80)),(ang,(-450,-130)),(size,(-450,-300)),(inst,(0,70)),(out,(230,70))):nd.location=xy
        mod=ob.modifiers.new('Reference editable street asset','NODES');mod.node_group=group
        total+=len(items)
    feature['Noded crosswalk junctions']=crossings;feature['Commercial courts and parking bays']=parklets
    feature['Street asset instances']=total;feature['Accurately resized luminous fixtures']=resized
    feature['Verified interior access lanes']=accesses;feature['Occupied interior courts']=inner_courts
    feature['Walks linking interior courts to roads']=linked_courts
    feature['Asset library']='Street assets / edit original masters'
    print('STREET LIFE:',len(roadlist),'survey segments;',crossings,'intersections;',parklets,
          'forecourts;',accesses,'secondary streets;',inner_courts,'interior courts;',total,
          'street instances;',real_lamps,'lamp masts;',resized,'resized luminous elements.',flush=True)
