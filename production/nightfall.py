"""Street lighting, shopfront spill and roof lanterns sampled from the modeled city.

The light atlas is built offline from the real street meshes and packed into
the blend. Blender and NumPy are the only dependencies. X is measured in km.
"""

def build_nightfall():
    import math
    import time
    import bpy
    import numpy as np

    t0=time.perf_counter()
    sc=bpy.context.scene
    rng=np.random.default_rng(11112066)
    tau=math.tau
    belt=4*tau
    width,height=4608,2560
    wx,wy=width/45,height/belt
    prefix="After dusk  /  "
    city=bpy.data.collections.get("ASIA ONE  /  CIVIL HABITAT")
    if not city:
        raise RuntimeError("Build the habitat before its public lighting.")
    if bpy.data.node_groups.get(prefix+"Municipal lighting"):
        return
    group=bpy.data.collections.new("05  ·  After dusk / street lamps and civic lanterns")
    city.children.link(group)
    # Emission colours are in scene-linear space; the warm districts use a deep
    # amber shoulder, the white districts use related ivory and cyan families.
    palette=np.array([[1.,.267,.047],[1.,.49,.145],[1.,.73,.386],
                      [.96,.88,.70],[.45,.81,1.],[.61,1.,.944]],np.float32)

    def mesh_arrays(ob):
        mesh=ob.data
        vertices=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get('co',vertices)
        vertices=vertices.reshape(-1,3)
        corners=np.empty(len(mesh.loops),np.int32)
        mesh.loops.foreach_get('vertex_index',corners)
        count=len(mesh.polygons)
        mid=np.empty(count,np.int32); offsets=np.empty(count,np.int32)
        mesh.polygons.foreach_get('material_index',mid)
        mesh.polygons.foreach_get('loop_start',offsets)
        lengths=np.diff(np.append(offsets,len(corners)))
        return vertices,corners,mid,offsets,lengths

    def uv(coords):
        return np.stack([coords[...,0],np.mod(np.arctan2(coords[...,2],coords[...,1]),tau)*4],
                        axis=-1)

    def ward(x,s):
        # The two principal high-density bands bend between the business cores.
        # Different spatial frequencies keep interacting districts recognizable
        # even when the cylinder compresses them into the distance.
        a=s/4
        roll=.43*np.sin(.88*x+2*a+.8)+.40*np.sin(.49*x-4*a)+.28*np.cos(7*a-.32*x)
        band1=np.exp(-((np.sin(a*1.5+.12*x+.5))/.33)**2)
        band2=np.exp(-((np.cos(a+.18*x-.4))/.38)**2)
        return np.clip(.31+.55*roll+.53*band1+.38*band2,.065,1.28)

    def colour_wave(x,s):
        a=s*.25
        return .67*np.sin(.35*x+3*a+.72)+.41*np.cos(2*a-.47*x)+.19*np.sin(.91*x-5*a)

    # Exclude public roads underneath water bodies. The map is deliberately
    # coarser than the spill atlas; it is used only to suppress geometry sources.
    water_mask=np.zeros((512,924),np.bool_)
    water_w=924/45; water_h=512/belt
    for ob in city.all_objects:
        if ob.type!='MESH' or not (ob.name.startswith("Linear parks") or
                ob.name.startswith("Urban forest") or ob.name.startswith("Luyin / contoured")):
            continue
        v,l,mi,ofs,sz=mesh_arrays(ob)
        slots=[j for j,m in enumerate(ob.data.materials) if m and "Reservoir / low wind" in m.name]
        if not slots:continue
        for k in np.flatnonzero(np.isin(mi,slots)):
            pts=uv(v[l[ofs[k]:ofs[k]+sz[k]]]);px=pts[:,0]*water_w;py=pts[:,1]*water_h
            x0=max(0,int(np.floor(px.min())));x1=min(924,int(np.ceil(px.max()))+1)
            y0=max(0,int(np.floor(py.min())));y1=min(512,int(np.ceil(py.max()))+1)
            if x1<=x0 or y1<=y0 or y1-y0>230:continue
            xx=np.arange(x0,x1)[None,:]+.5;yy=np.arange(y0,y1)[:,None]+.5
            inside=np.zeros((y1-y0,x1-x0),np.bool_)
            for j in range(len(px)):
                d=(j+1)%len(px)
                if abs(py[d]-py[j])<1e-7:continue
                inside ^= ((py[j]>yy)!=(py[d]>yy)) & (
                    xx<(px[d]-px[j])*(yy-py[j])/(py[d]-py[j])+px[j])
            water_mask[y0:y1,x0:x1]|=inside

    # A source has a cylindrical footprint, a head height, luminous intensity,
    # local direction, physical length/width and a material colour family.
    events=[]
    def record(x,s,h,power,color,dx,ds,lng,wdt,kind):
        events.append((x,s,h,power,color,dx,ds,lng,wdt,kind))

    for ob in city.all_objects:
        if ob.type!='MESH' or not (ob.name.startswith("Road and walking network") or
                                    ob.name.startswith("Express tramways")):continue
        v,l,mi,ofs,sz=mesh_arrays(ob)
        names=[m.name if m else "" for m in ob.data.materials]
        major=[j for j,m in enumerate(names) if "Boulevard /" in m or "Regional boulevard" in m
               or "Collector avenue" in m]
        local=[j for j,m in enumerate(names) if m.endswith("/ Local street")]
        transit=[j for j,m in enumerate(names) if "Metro lamps /" in m]
        is_rail=ob.name.startswith("Express")
        mask=np.isin(mi,transit if is_rail else major+local)&(sz==4)
        sel=np.flatnonzero(mask)
        if not len(sel):continue
        points=uv(v[l[ofs[sel,None]+np.arange(4)[None,:]]])
        # Centre each ribbon across the periodic azimuth seam before averaging.
        points[:,:,1]=points[:,0:1,1]+(points[:,:,1]-points[:,0:1,1]+belt/2)%belt-belt/2
        a=(points[:,0]+points[:,3])*.5;b=(points[:,1]+points[:,2])*.5
        segment=b-a;length=np.linalg.norm(segment,axis=1)
        thickness=np.linalg.norm(points[:,0]-points[:,3],axis=1)
        mid=(a+b)*.5
        d=ward(mid[:,0],mid[:,1]); hue=colour_wave(mid[:,0],mid[:,1])
        for idx,k in enumerate(sel):
            lng=float(length[idx]);w=float(thickness[idx])
            if lng<.004 or lng>.35 or w>.09:continue
            mx,my=mid[idx];den=float(d[idx]);big=mi[k] in major; tone=hue[idx]
            circuit=np.clip(.70+.27*math.sin(mx*1.13+my*.85)+.22*math.cos(mx*.75-my*1.54),
                            .19,1.14)
            dx,ds=segment[idx]/lng
            # The commercial and residential parts of the same avenue can have
            # different lamps. Local streets keep one colour for nearby blocks.
            style=(0 if tone>.56 else 1 if tone>-.13 else 3 if tone>-.52 else 4)
            if big and "neutral-white" in names[mi[k]]:style=4
            if is_rail:style=2 if tone>-.41 else 5
            if not big and not is_rail and rng.random()>(.17+.63*den):
                continue
            if w<.008 and not is_rail and rng.random()>.20+.22*den:continue
            spacing=(.032 if big else .048 if not is_rail else .026)/(1+.20*den)
            n=max(1,round(lng/spacing))
            phase=rng.uniform(.16,.84)
            ax,ay=a[idx]
            for j in range(n):
                t=(j+phase)/n;side=-1 if j%2 else 1
                ex=ax+dx*t*lng-side*ds*w*.34; ey=ay+ds*t*lng+side*dx*w*.34
                if not 0<ex<45:continue
                if water_mask[int(ey*water_h)%512,min(923,int(ex*water_w))] and not is_rail:continue
                base=(1.35 if big else .77 if not is_rail else 1.11)
                p=base*(.22+.87*den)*circuit*rng.uniform(.58,1.40)
                scode=style
                if rng.random()<.15:scode=2 if scode<4 else 3
                record(ex,ey,.0214 if is_rail else .0068,p,scode,dx,ds,
                       rng.uniform(.0024,.0052),rng.uniform(.0015,.0028),0)
            # Junction signals and a few moving vehicles occupy the lane, so
            # their whiteness is distinct from the colour of a street's lamps.
            if big and rng.random()<.25+.28*den:
                q=rng.uniform(.15,.82)
                record(ax+dx*q*lng,ay+ds*q*lng,.0023,rng.uniform(.65,1.10),
                       3 if rng.random()<.80 else 0,dx,ds,.007,.0025,1)

    for ob in city.all_objects:
        if ob.type!='MESH' or not(ob.name.startswith("Building fabric") or
                ob.name.startswith("Interchange cores") or ob.name.startswith("Luyin / apartments")):
            continue
        v,l,mi,ofs,sz=mesh_arrays(ob)
        roof_slots=[j for j,m in enumerate(ob.data.materials) if m and
                    any(t in m.name for t in ("Standing-seam roof","Service roof","Pale skylight roof"))]
        which=np.flatnonzero(np.isin(mi,roof_slots)&(sz>=4)&(sz<=8))
        # Weighted shops are sampled on the busiest faces. Their light actually
        # reaches the pavement beside the footprint rather than floating above it.
        pick=rng.random(len(which));keep=pick<(.92 if ob.name.startswith("Interchange") else .48)
        for k in which[keep]:
            p3=v[l[ofs[k]:ofs[k]+sz[k]]];p=uv(p3)
            p[:,1]=p[0,1]+(p[:,1]-p[0,1]+belt/2)%belt-belt/2
            x,s=p.mean(axis=0);h=4-np.linalg.norm(p3[0,1:])
            if h<.009 or h>.34 or not 0<x<45:continue
            delta=p.max(axis=0)-p.min(axis=0)
            if min(delta)<.018 or max(delta)>.20:continue
            den=float(ward(x,s));hue=float(colour_wave(x,s))
            if rng.random()>.18+.65*den:continue
            j=int(rng.integers(len(p)))
            p1,p2=p[j],p[(j+1)%len(p)]
            edge=p2-p1;edge_len=np.linalg.norm(edge)
            if edge_len<.008:continue
            dx,ds=edge/edge_len
            ex,ey=.55*p1+.45*p2+np.array((ds,-dx))*.0036
            co=(1 if hue>.1 else 3 if hue>-.50 else 4)
            record(ex,ey,.0034,rng.uniform(.86,2.32)*(.40+.91*den),co,dx,ds,
                   min(.022,edge_len*.48),.0018,2)
            # Walkable roofs, station lanterns and glazed commercial atria are
            # rare, but give the roofscape a scale between individual windows
            # and the whole metropolitan core.
            if rng.random()<(.065+.12*den) or ob.name.startswith("Interchange") and rng.random()<.28:
                xx,ss=(p1*.28+p2*.24+np.array([x,s])*.48)
                col=3 if rng.random()<.42 else (4 if hue<0 else 2)
                xp=min(delta)*rng.uniform(.23,.50)
                for g in range(2 if xp<.014 else 3):
                    record(xx+g*ds*.0026,ss-g*dx*.0026,h+.0009,
                           rng.uniform(1.05,2.5),col,dx,ds,xp,.00130,3)

    data=np.asarray(events,np.float32);del events
    # Scatter source energies with bilinear weights before optical fall-off.
    # This avoids staircase artefacts along winding roads near the image seam.
    x,y,h,power,color,dx,ds,lng,wdt,kind=data.T
    color=color.astype(np.intp);kind=kind.astype(np.intp)
    X=x*wx-.5; Y=np.mod(y,belt)*wy-.5
    ix=np.floor(X).astype(np.int32);iy=np.floor(Y).astype(np.int32)
    fx=X-ix;fy=Y-iy
    density=palette[color]*power[:,None]*(np.where(kind==3,.18,1)[:,None])
    raster=np.zeros((height,width,3),np.float32)
    for ox,oy,weight in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
        np.add.at(raster,(np.mod(iy+oy,height),np.clip(ix+ox,0,width-1)),density*weight[:,None])
    def gaussian(values,sigma,rad):
        kernel=np.exp(-.5*(np.arange(-rad,rad+1)/sigma)**2)
        kernel/=kernel.sum()
        ab=np.zeros_like(values);out=np.zeros_like(values)
        for i,v in enumerate(kernel):ab+=np.roll(values,i-rad,axis=1)*v
        for i,v in enumerate(kernel):out+=np.roll(ab,i-rad,axis=0)*v
        return out
    lit=gaussian(raster,.61,2)*3.25
    blur=gaussian(raster,1.28,4);lit+=blur*3.98;del blur
    broad=gaussian(raster,3.3,8);lit+=broad*1.45;del broad,raster
    peak=9.
    rgba=np.ones((height,width,4),np.float32)
    rgba[:,:,:3]=np.sqrt(np.clip(lit/peak,0,1));del lit
    img=bpy.data.images.new("City light survey / streets and frontage spill",width,height,alpha=False)
    img.colorspace_settings.name="Non-Color"
    img.pixels.foreach_set(rgba.ravel());img.update();img.pack();del rgba

    # Shared group: cylindrical projection and screen-visible baked illumination.
    # The radiance is projected onto individual 3D surfaces, with a height curve
    # that limits pools to the street, its storefronts and the lower storeys.
    g=bpy.data.node_groups.new(prefix+"Municipal lighting",'ShaderNodeTree')
    for name,typ,io in [('Response','NodeSocketFloat','INPUT'),('Light','NodeSocketColor','OUTPUT'),
                        ('Amount','NodeSocketFloat','OUTPUT'),('Dusk','NodeSocketFloat','OUTPUT')]:
        sock=g.interface.new_socket(name=name,in_out=io,socket_type=typ)
        if name=='Response':sock.default_value=1.
    nodes=g.nodes;link=g.links.new
    inp=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
    geo=nodes.new('ShaderNodeNewGeometry');geo.label="World position in kilometres"
    sep=nodes.new('ShaderNodeSeparateXYZ');link(geo.outputs['Position'],sep.inputs[0])
    def mathnode(op,a,b=None):
        n=nodes.new('ShaderNodeMath');n.operation=op
        for k,val in enumerate((a,b)):
            if val is None: continue
            if isinstance(val,(float,int)):n.inputs[k].default_value=val
            else:link(val,n.inputs[k])
        return n.outputs[0]
    xx=mathnode('DIVIDE',sep.outputs[0],45.)
    theta=mathnode('ARCTAN2',sep.outputs[2],sep.outputs[1])
    yy=mathnode('FRACT',mathnode('DIVIDE',theta,tau))
    combine=nodes.new('ShaderNodeCombineXYZ');link(xx,combine.inputs[0]);link(yy,combine.inputs[1])
    tex=nodes.new('ShaderNodeTexImage');tex.image=img;tex.interpolation='Linear'
    link(combine.outputs[0],tex.inputs[0])
    linear=nodes.new('ShaderNodeVectorMath');linear.operation='MULTIPLY'
    link(tex.outputs[0],linear.inputs[0]);link(tex.outputs[0],linear.inputs[1])
    radius=mathnode('SQRT',mathnode('ADD',mathnode('MULTIPLY',sep.outputs[1],sep.outputs[1]),
                    mathnode('MULTIPLY',sep.outputs[2],sep.outputs[2])))
    ht=mathnode('MAXIMUM',0.,mathnode('SUBTRACT',4.0,radius))
    floor=mathnode('DIVIDE',1.,mathnode('ADD',1.,mathnode('MULTIPLY',ht,31.)))
    gain=nodes.new('ShaderNodeValue');gain.name='Night exposure';gain.label='NIGHT EXPOSURE / master'
    gain.outputs[0].default_value=1.43
    dusk=nodes.new('ShaderNodeValue');dusk.name='Dusk schedule';dusk.label='STREET LIGHT TIMECLOCK'
    for f,val in ((1,0.),(120,0.),(170,.014),(235,.07),(264,.17),(320,.57),(384,1.),(576,1.)):
        dusk.outputs[0].default_value=val;dusk.outputs[0].keyframe_insert(data_path='default_value',frame=f)
    dimmer=mathnode('MULTIPLY',gain.outputs[0],dusk.outputs[0])
    mult=mathnode('MULTIPLY',mathnode('MULTIPLY',floor,inp.outputs[0]),peak)
    link(linear.outputs[0],out.inputs['Light']);link(mathnode('MULTIPLY',mult,dimmer),out.inputs['Amount'])
    link(dimmer,out.inputs['Dusk'])
    g['Controls']='Night exposure scales the finished illumination. Dusk schedule times its appearance.'
    levels={};vertical={}
    def place(node):
        if node.name in levels:return levels[node.name]
        parents=[wire.from_node for socket in node.inputs for wire in socket.links]
        column=max((place(parent)+1 for parent in parents),default=0)
        row=vertical.get(column,0);vertical[column]=row+1;levels[node.name]=column
        node.location=(column*222,-row*225)
        return column
    for node in nodes:place(node)
    gain.use_custom_color=True;gain.color=(.48,.265,.095)
    dusk.use_custom_color=True;dusk.color=(.24,.38,.49)
    def response(name):
        if any(t in name for t in ('Reservoir','Canopy','Hair /','Skin /','Occupied glazing','public lighting',
                'Metro lamps','lettering','Shoes','Pedestrian','Porcelain','Grass')):return 0.
        if any(t in name for t in ('housing','apartments','offices','tower','terraces')):return .40
        if 'roof' in name.lower():return .15
        if any(t in name for t in ('Street','street','Boulevard','boulevard','avenue','Civic ground','walking')):return 1.
        return .56
    for mat in list(bpy.data.materials):
        if not mat.name.startswith('City /') or not mat.node_tree:continue
        factor=response(mat.name)
        if not factor:continue
        nt=mat.node_tree; mnode=nt.nodes
        sout=next((n for n in mnode if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not sout or not sout.inputs['Surface'].links:continue
        orig=sout.inputs['Surface'].links[0].from_socket
        add=mnode.new('ShaderNodeAddShader');e=mnode.new('ShaderNodeEmission')
        grp=mnode.new('ShaderNodeGroup');grp.node_tree=g;grp.inputs[0].default_value=factor
        nt.links.new(grp.outputs['Light'],e.inputs[0]);nt.links.new(grp.outputs['Amount'],e.inputs[1])
        nt.links.new(orig,add.inputs[0]);nt.links.new(e.outputs[0],add.inputs[1]);nt.links.new(add.outputs[0],sout.inputs['Surface'])
        grp.location=(260,-320);e.location=(495,-200);add.location=(700,100);sout.location=(900,100)
        if hasattr(mat,'cycles') and hasattr(mat.cycles,'emission_sampling'):mat.cycles.emission_sampling='NONE'

    # Physical visible filaments, moving headlamps and atrium roof panes give
    # the high-energy cores correct parallax. One editable mesh per lamp family.
    for family,tag in enumerate(('interchange and street luminaires','headlamps','shopfronts','glazed roof lanterns')):
        use=kind==family
        if family==0:use&=(rng.random(len(data))<.72)
        if not use.any():continue
        X,S,H=x[use],y[use],h[use]
        DX,DS=dx[use],ds[use]
        L,W=lng[use]*.5,wdt[use]*.5
        if family==0:L*=1.23;W*=1.20
        n=len(X);v=np.empty((n,4,3),np.float32)
        for j,(a,b) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            ax=X+a*L*DX-b*W*DS; ss=S+a*L*DS+b*W*DX
            r=4-H;v[:,j,0]=ax;v[:,j,1]=r*np.cos(ss/4);v[:,j,2]=r*np.sin(ss/4)
        me=bpy.data.meshes.new(prefix+tag);me.vertices.add(n*4);me.vertices.foreach_set('co',v.ravel())
        me.loops.add(n*4);me.loops.foreach_set('vertex_index',np.arange(n*4,dtype=np.int32))
        me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype=np.int32))
        me.polygons.foreach_set('material_index',color[use].astype(np.int32));me.update(calc_edges=True)
        ob=bpy.data.objects.new(prefix+tag,me);group.objects.link(ob)
        for mi,col in enumerate(palette):
            mat=bpy.data.materials.new(prefix+tag+" %02d"%mi);mat.diffuse_color=(*col,1);mat.use_nodes=True
            nt=mat.node_tree;nt.nodes.clear()
            o=nt.nodes.new('ShaderNodeOutputMaterial');e=nt.nodes.new('ShaderNodeEmission')
            ng=nt.nodes.new('ShaderNodeGroup');ng.node_tree=g
            mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY'
            mul.inputs[1].default_value=(13.,18.,8.5,5.6)[family]
            nt.links.new(ng.outputs['Dusk'],mul.inputs[0]);nt.links.new(mul.outputs[0],e.inputs[1])
            e.inputs[0].default_value=(*col,1);nt.links.new(e.outputs[0],o.inputs['Surface'])
            if hasattr(mat,'cycles') and hasattr(mat.cycles,'emission_sampling'):mat.cycles.emission_sampling='NONE'
            me.materials.append(mat)
    sc.frame_set(sc.frame_current)
    print("NIGHTFALL built",len(data),"surveyed light sources;",width,"×",height,
          "packed radiance atlas;",round(time.perf_counter()-t0,1),"s",flush=True)
