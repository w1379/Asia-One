"""Fit photographed city buildings to the surviving municipal lots in Asia One.

The individual building meshes use a real local tangent frame and native scale.
GN instances keep the working file small. An independent map registers street
occupancy on the photographed elevations at night; the solar lamps still light
all roofs, stairs and facades as real geometry.
"""
from pathlib import Path
import json
import math
import random
from collections import defaultdict
import bmesh
import bpy
import numpy as np
from mathutils import Matrix


ROOT=Path(__file__).resolve().parents[2]
DST=ROOT/'media'/'survey'


def photographed_material(filename,art):
    im=bpy.data.images.load(str(DST/filename),check_existing=True)
    im.name='Shinjuku field survey / '+filename;im.pack()
    im.filepath='//../media/survey/'+filename
    mat=bpy.data.materials.new('Survey / '+filename.removesuffix('.jpg'))
    mat.use_nodes=True
    mat['Source']=art['source']
    nt=mat.node_tree;nt.nodes.clear()
    def n(kind,x,y,label=''):
        a=nt.nodes.new(kind);a.location=(x,y);a.label=label
        return a
    L=nt.links.new
    def mathnode(op,a,b,x,y):
        t=n('ShaderNodeMath',x,y);t.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)):t.inputs[i].default_value=v
            else:L(v,t.inputs[i])
        return t.outputs[0]
    tex=n('ShaderNodeTexImage',-980,235,'Georeferenced roof and facade photograph')
    tex.image=im;tex.interpolation='Linear';tex.extension='EXTEND'
    hue=n('ShaderNodeHueSaturation',-655,320)
    hue.inputs['Saturation'].default_value=.69;hue.inputs['Value'].default_value=.95
    L(tex.outputs[0],hue.inputs['Color'])
    tone=n('ShaderNodeRGBToBW',-690,35);L(tex.outputs[0],tone.inputs[0])
    window=n('ShaderNodeValToRGB',-477,25,'Dark glazing, lighter mineral facade')
    for el,pos,val in zip(window.color_ramp.elements,(.022,.146),(.89,.02)):
        el.position=pos;el.color=(val,val,val,1)
    L(tone.outputs[0],window.inputs[0])
    geo=n('ShaderNodeTexCoord',-1000,-230)
    split=n('ShaderNodeSeparateXYZ',-812,-260)
    L(geo.outputs['Generated'],split.inputs[0])
    vec=n('ShaderNodeVectorMath',-641,-290);vec.operation='MULTIPLY'
    L(geo.outputs['Generated'],vec.inputs[0]);vec.inputs[1].default_value=(15.,12.,16.)
    floor=n('ShaderNodeVectorMath',-451,-310);floor.operation='FLOOR';L(vec.outputs[0],floor.inputs[0])
    noise=n('ShaderNodeTexWhiteNoise',-245,-300,'Independently occupied rooms')
    L(floor.outputs[0],noise.inputs[0])
    selected=mathnode('GREATER_THAN',noise.outputs[0],.81,-8,-260)
    # The roof photograph has its own material, never a row of luminous windows.
    normals=n('ShaderNodeNewGeometry',-610,-615)
    radial=n('ShaderNodeVectorMath',-410,-560);radial.operation='MULTIPLY'
    L(normals.outputs['Position'],radial.inputs[0]);radial.inputs[1].default_value=(0,1,1)
    unit=n('ShaderNodeVectorMath',-220,-560);unit.operation='NORMALIZE';L(radial.outputs[0],unit.inputs[0])
    normaldot=n('ShaderNodeVectorMath',0,-570);normaldot.operation='DOT_PRODUCT'
    L(normals.outputs['True Normal'],normaldot.inputs[0]);L(unit.outputs[0],normaldot.inputs[1])
    side=mathnode('LESS_THAN',mathnode('ABSOLUTE',normaldot.outputs['Value'],0,210,-600),.57,420,-565)
    occupied=mathnode('MULTIPLY',selected,side,600,-340)
    glazing=mathnode('MULTIPLY',occupied,window.outputs[0],790,-220)
    # Independent thin mullions within each room remain visible on night exposures.
    nt.nodes.remove(split)
    p=n('ShaderNodeBsdfPrincipled',370,320)
    p.inputs['Metallic'].default_value=.21
    L(hue.outputs[0],p.inputs['Base Color'])
    rough=n('ShaderNodeMapRange',0,40)
    rough.inputs['To Min'].default_value=.59;rough.inputs['To Max'].default_value=.24
    L(window.outputs[0],rough.inputs[0]);L(rough.outputs[0],p.inputs['Roughness'])
    L(hue.outputs[0],p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value=.115
    light=n('ShaderNodeEmission',1040,0)
    warm=n('ShaderNodeValToRGB',570,-35)
    for el,pos,col in zip(warm.color_ramp.elements,(.74,1.),((1,.51,.22,1),(.75,.83,.82,1))):
        el.position=pos;el.color=col
    L(noise.outputs[0],warm.inputs[0]);L(warm.outputs[0],light.inputs[0])
    L(mathnode('MULTIPLY',glazing,.90,1010,-190),light.inputs[1])
    mix=n('ShaderNodeAddShader',1260,300)
    L(p.outputs[0],mix.inputs[0]);L(light.outputs[0],mix.inputs[1])
    out=n('ShaderNodeOutputMaterial',1480,300);L(mix.outputs[0],out.inputs[0])
    if hasattr(mat.cycles,'emission_sampling'):mat.cycles.emission_sampling='NONE'
    return mat


def mesh_arrays(ob):
    m=ob.data
    vs=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',vs.ravel())
    vl=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',vl)
    start=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',start)
    nr=np.diff(np.append(start,len(vl)))
    mi=np.empty(len(start),'i');m.polygons.foreach_get('material_index',mi)
    return vs,vl,start,nr,mi


def erase(mesh,mask):
    if not np.any(mask):return
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[k] for k in np.flatnonzero(mask)],context='VERTS')
    bm.to_mesh(mesh);bm.free();mesh.update()


def build():
    randomizer=random.Random(16662)
    rng=np.random.default_rng(16662)
    config=json.loads((DST/'catalog.json').read_text(encoding='utf8'))
    city=bpy.data.collections['ASIA ONE  /  CIVIL HABITAT']
    if bpy.data.collections.get('V2 / Surveyed mixed-use neighbourhoods'):
        return
    district=bpy.data.collections.new('V2 / Surveyed mixed-use neighbourhoods')
    city.children.link(district)
    library=bpy.data.collections.new('Building library / Shinjuku photogrammetric survey')
    library.use_fake_user=True
    material=[photographed_material(fname,config) for fname in config['maps']]
    # Sample a broad range from small multi-storey workshops to complete offices
    # with roof plant. Reject excessively elongated or very low isolated naves.
    records=[r for r in config['models'] if r['size'][2]>.26*r['size'][1] and r['size'][1]>6]
    randomizer.shuffle(records);records=records[:132]
    records.sort(key=lambda r:r['key'])
    sizes=np.asarray([r['size'] for r in records],'f')
    asset=np.load(DST/'buildings.npz')
    for i,r in enumerate(records):
        key=r['key'];v=asset[key+'v']*.001;f=asset[key+'f'];mi=asset[key+'m'];uv=asset[key+'u']
        mesh=bpy.data.meshes.new('Measured facade / '+r['gml'])
        mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
        layer=mesh.uv_layers.new(name='Photo control points',do_init=False)
        ids=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',ids)
        layer.uv.foreach_set('vector',uv[ids].ravel())
        for mat in material:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',mi)
        ob=bpy.data.objects.new('Survey prototype %03d / %s'%(i,key),mesh)
        ob['Original building identifier']=r['gml'];ob['Source']=config['source']
        library.objects.link(ob)
    asset.close()
    graph=bpy.data.node_groups.new('Mixed-use lots / actual building instances','GeometryNodeTree')
    graph.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    graph.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    graph.is_modifier=True;nodes=graph.nodes;link=graph.links.new
    start=nodes.new('NodeGroupInput');start.location=(-380,210)
    info=nodes.new('GeometryNodeCollectionInfo');info.location=(-420,-30)
    info.inputs['Collection'].default_value=library
    info.inputs['Separate Children'].default_value=True;info.inputs['Reset Children'].default_value=True
    scatter=nodes.new('GeometryNodeInstanceOnPoints');scatter.location=(100,160)
    scatter.inputs['Pick Instance'].default_value=True
    link(start.outputs[0],scatter.inputs['Points']);link(info.outputs['Instances'],scatter.inputs['Instance'])
    for k,(key,datatype,socket) in enumerate([('building_index','INT','Instance Index'),
             ('orientation','FLOAT_VECTOR','Rotation'),('rest_scale','FLOAT_VECTOR','Scale')]):
        attrib=nodes.new('GeometryNodeInputNamedAttribute');attrib.data_type=datatype
        attrib.inputs['Name'].default_value=key;attrib.location=(-160,-205*k)
        link(attrib.outputs['Attribute'],scatter.inputs[socket])
    out=nodes.new('NodeGroupOutput');out.location=(360,160);link(scatter.outputs[0],out.inputs[0])
    capnames={'City / Standing-seam roof','City / Service roof','City / Pale skylight roof'}
    # Keep roofs of the purpose-built public sites, parks and the architect-designed
    # housing. Replace whole old survey solids (all their roof lanterns included).
    cell=.23;belt=math.tau*4;discard=defaultdict(list)
    total_lots=total_buildings=0
    for ob in sorted((o for o in city.all_objects if o.name.startswith('Building fabric')),key=lambda o:o.name):
        v,l,offset,count,mi=mesh_arrays(ob)
        slots=[i for i,m in enumerate(ob.data.materials) if m and m.name in capnames]
        top=np.flatnonzero(np.isin(mi,slots));n=count[top];first=l[offset[top]];bottom=first-n
        # bmesh's compacted survivors retain loops and vertex order per solid.
        if np.any(bottom<0):raise ValueError('Unexpected roof topology '+ob.name)
        h0=4-np.linalg.norm(v[bottom,1:],axis=1);h1=4-np.linalg.norm(v[first,1:],axis=1)
        ground=np.flatnonzero(h0<.0007);stops=np.append(ground[1:],len(top))
        delete=np.zeros(len(v),bool)
        coords=[];rotations=[];scales=[];indices=[]
        for src,e in zip(ground,stops):
            poly=top[src];pts=v[l[offset[poly]:offset[poly]+n[src]]]
            ang=np.arctan2(pts[:,2],pts[:,1]);arcs=4*(ang[0]+(ang-ang[0]+math.pi)%math.tau-math.pi)
            x=float(pts[:,0].mean());s=float(arcs.mean()%belt)
            ward=.50+.32*math.sin(x*.66+2.37*math.sin(s*.55))+.14*math.cos(s*.74-x*.4)
            rate=(.20+.77*ward) if x<16 else (.085+.53*ward)
            if randomizer.random()>rate:continue
            raw=np.column_stack((pts[:,0],arcs));ax=raw[1]-raw[0];ax/=max(np.linalg.norm(ax),.00001)
            ca,sa=map(float,ax)
            xx=raw[:,0]*ca+raw[:,1]*sa;yy=-raw[:,0]*sa+raw[:,1]*ca
            w,d=1000*float(np.ptp(xx)),1000*float(np.ptp(yy))
            if w<9 or d<9:continue
            if d>w:w,d=d,w;ca,sa=-sa,ca
            height=max(7.,1000*float(max(h1[src:e])))
            delete[bottom[src]:first[e-1]+n[e-1]]=True
            total_lots+=1
            discard[(int(x/cell),int(s/cell))].append((x,s,ca,sa,w*.00052+.004,d*.00052+.004))
            # Split long frontages into naturally narrow shops/residences.
            # Typical footprint and floor count drive selection, with small
            # differences per parcel; height never distorts a building tenfold.
            nx=2 if w>68 and height<76 else 1
            ny=2 if d>72 and height<50 else 1
            for ix in range(nx):
                for iy in range(ny):
                    width=(w/nx-3.2)*randomizer.uniform(.87,1.00)
                    depth=(d/ny-2.4)*randomizer.uniform(.83,1.00)
                    h=height*randomizer.uniform(.75,1.24)
                    swap=depth>width
                    if swap:width,depth=depth,width
                    target=np.array([width,depth,h])
                    penalty=np.sum(np.abs(np.log(sizes/target))*[1.14,1.17,.90],axis=1)
                    candidates=np.argpartition(penalty,6)[:6]
                    i=int(randomizer.choice(candidates))
                    sx,sy,sz=np.clip(target/sizes[i],[.64,.62,.71],[1.36,1.36,1.46])
                    sx=min(sx,width/sizes[i,0]);sy=min(sy,depth/sizes[i,1])
                    dx=((ix+.5)/nx-.5)*w*.001;dy=((iy+.5)/ny-.5)*d*.001
                    px=x+ca*dx-sa*dy;ps=s+sa*dx+ca*dy;a=ps/4
                    hc,hs=(ca,sa) if not swap else (-sa,ca)
                    if randomizer.random()<.50:hc,hs=-hc,-hs
                    co,si=math.cos(a),math.sin(a)
                    A=(hc,-si*hs,co*hs);B=(-hs,-si*hc,co*hc);U=(0,-co,-si)
                    rotations.append(tuple(Matrix((A,B,U)).transposed().to_euler()))
                    coords.append((px,3.9988*co,3.9988*si));scales.append((sx,sy,sz));indices.append(i)
        erase(ob.data,delete)
        if not coords:continue
        total_buildings+=len(coords)
        me=bpy.data.meshes.new('Surveyed residential addresses')
        me.vertices.add(len(coords));me.vertices.foreach_set('co',np.array(coords,'f').ravel())
        for name,data,kind in [('orientation',rotations,'FLOAT_VECTOR'),('rest_scale',scales,'FLOAT_VECTOR'),
                               ('building_index',indices,'INT')]:
            layer=me.attributes.new(name,kind,'POINT')
            layer.data.foreach_set('value' if kind=='INT' else 'vector',
                      np.asarray(data,dtype='i' if kind=='INT' else 'f').ravel())
        me.update()
        emitter=bpy.data.objects.new(ob.name.replace('Building fabric','Surveyed neighbourhood'),me)
        district.objects.link(emitter)
        mod=emitter.modifiers.new('Real building elevations / planted per civic lot','NODES');mod.node_group=graph
    # Delete only emissive housings at roof level or shop glass belonging to a
    # demolished building. Ordinary road lights and rail lights remain surveyed.
    for ob in [o for o in city.all_objects if o.name.startswith(('After dusk  /  glazed roof lanterns',
                                                                'After dusk  /  shopfronts'))]:
        v,l,ofs,n,mi=mesh_arrays(ob);remove=np.zeros(len(v),bool)
        for k,start in enumerate(ofs):
            idx=l[start:start+n[k]];p=v[idx].mean(axis=0);x=float(p[0])
            s=4*(math.atan2(p[2],p[1])%math.tau)
            cellx,cells=int(x/cell),int(s/cell)
            hit=False
            for i in range(cellx-1,cellx+2):
                for j in range(cells-1,cells+2):
                    for cx,cs,ca,sa,w,d in discard.get((i,j),()):
                        dx=x-cx;dy=(s-cs+belt/2)%belt-belt/2
                        if abs(dx*ca+dy*sa)<w and abs(-dx*sa+dy*ca)<d:hit=True;break
                    if hit:break
                if hit:break
            if hit:remove[idx]=True
        erase(ob.data,remove)
    district['Survey credit']=config['credit'];district['Original lot count']=total_lots
    district['Constructed buildings']=total_buildings;district['Different surveyed buildings']=len(records)
    print('PHOTO SURVEY',total_lots,'old lots /',total_buildings,'inhabited buildings /',len(records),'prototypes.',flush=True)
