"""Re-clad survey facades where source aerial photography projects down a wall.

Preserve the irregular measured features and the native roof photography.
Street-facing glass uses architectural PBR maps at physical storey heights.
"""
from pathlib import Path
import math
import json
import bpy
import numpy as np


ROOT=Path(__file__).resolve().parents[2]
SURFACES={
 'Facade005':(.079,.075,.0),
 'Facade010':(.078,.119,1.40),
 'Facade014':(.100,.103,1.75),
 'Facade018A':(.0174,.0198,.45),
 'Facade020B':(.0174,.0204,1.20),
}


def finish_group(key):
    width,height,exposure=SURFACES[key]
    g=bpy.data.node_groups.new('Cladding / '+key,'ShaderNodeTree')
    g.interface.new_socket(name='Facade coordinates',in_out='INPUT',socket_type='NodeSocketVector')
    g.interface.new_socket(name='Building surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    nodes=g.nodes;L=g.links.new
    source=nodes.new('NodeGroupInput');source.location=(-900,190)
    target=nodes.new('NodeGroupOutput');target.location=(690,120)
    p=nodes.new('ShaderNodeBsdfPrincipled');p.location=(270,230)
    p.inputs['Metallic'].default_value=.40 if key in ('Facade005','Facade010','Facade014') else .16
    L(p.outputs[0],target.inputs[0])
    def texture(channel,noncolor,y):
        path=ROOT/'media'/'facades'/(key+'_2K-JPG_'+channel+'.jpg')
        if not path.exists():return
        im=bpy.data.images.load(str(path),check_existing=True)
        im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB'
        im.pack();im.filepath='//../media/facades/'+path.name
        t=nodes.new('ShaderNodeTexImage');t.location=(-660,y);t.image=im
        L(source.outputs[0],t.inputs[0]);return t.outputs[0]
    tex=texture('Color',False,400)
    glow=texture('Emission',False,100) if exposure else None
    rough=texture('Roughness',True,-240)
    trim=nodes.new('ShaderNodeMixRGB');trim.location=(-200,400);trim.blend_type='SCREEN'
    trim.inputs[0].default_value=1.;trim.inputs[2].default_value=(.048,.065,.075,1)
    L(tex,trim.inputs[1]);L(trim.outputs[0],p.inputs['Base Color'])
    r=nodes.new('ShaderNodeMapRange');r.location=(-160,-225)
    r.inputs['To Min'].default_value=.20;r.inputs['To Max'].default_value=.56
    L(rough,r.inputs[0]);L(r.outputs[0],p.inputs['Roughness'])
    if glow:
        # The baked per-room values preserve blinds, floor divisions and
        # optical depth. A warm shoulder is subtle against the neutral envelope.
        cast=nodes.new('ShaderNodeMixRGB');cast.location=(-230,140);cast.blend_type='MULTIPLY'
        cast.inputs[0].default_value=.75;cast.inputs[2].default_value=(1.0,.77,.53,1)
        L(glow,cast.inputs[1]);L(cast.outputs[0],p.inputs['Emission Color'])
        for frame,value in ((1,exposure*.24),(240,exposure*.36),(384,exposure),(576,exposure)):
            p.inputs['Emission Strength'].default_value=value
            p.inputs['Emission Strength'].keyframe_insert(data_path='default_value',frame=frame)
    g['Visible storeys are registered in physical metres']=(width*1000,height*1000)
    g['Texture credit']='ambientCG / '+key+' / CC0'
    return g


def attach(mat,group,repeat=None):
    nt=mat.node_tree;nodes=nt.nodes;L=nt.links.new
    uv=nodes.new('ShaderNodeUVMap');uv.location=(-850,450)
    src=uv.outputs[0]
    if repeat:
        scale=nodes.new('ShaderNodeVectorMath');scale.location=(-610,455)
        scale.operation='MULTIPLY';scale.inputs[1].default_value=(*repeat,1)
        L(src,scale.inputs[0]);src=scale.outputs[0]
    cl=nodes.new('ShaderNodeGroup');cl.location=(-140,450);cl.node_tree=group;L(src,cl.inputs[0])
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    old=out.inputs[0].links
    if old and old[0].from_node.type=='ADD_SHADER':
        L(cl.outputs[0],old[0].from_node.inputs[0])
    else:L(cl.outputs[0],out.inputs[0])
    return cl


def build():
    mats=[];groups={}
    keys=list(SURFACES)
    for key in keys:
        group=groups[key]=finish_group(key)
        m=bpy.data.materials.new('Civic envelope / '+key);m.use_nodes=True
        m['Source']='https://ambientcg.com/a/'+key
        attach(m,group);m.cycles.emission_sampling='NONE';mats.append(m)
    # Node-generated slivers of light were temporarily used to test surveyed
    # forms at night. Retain only the actual photographic base on remaining
    # faces. Translucent office glazing now carries its own registered lighting.
    for m in list(bpy.data.materials):
        if not m.name.startswith('Survey /'):continue
        nt=m.node_tree
        p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        nt.links.new(p.outputs[0],out.inputs[0])
        p.inputs['Emission Strength'].default_value=.085
        # Discard disconnected prototype lighting nodes from the finished graph.
        keep=set()
        def visit(n):
            if n in keep:return
            keep.add(n)
            for sock in n.inputs:
                for link in sock.links:visit(link.from_node)
        visit(out)
        for node in list(nt.nodes):
            if node not in keep:nt.nodes.remove(node)
    archive=json.loads((ROOT/'media/survey/catalog.json').read_text(encoding='utf8'))
    maps=archive['maps']; tall_types=(0,1,2,2,1); low_types=(3,4,4,3,2)
    lib=bpy.data.collections['Building library / Shinjuku photogrammetric survey']
    count=0
    for i,ob in enumerate(sorted(lib.objects,key=lambda o:o.name)):
        me=ob.data;offset=len(me.materials)
        for m in mats:me.materials.append(m)
        v=np.empty((len(me.vertices),3),'f');me.vertices.foreach_get('co',v.ravel())
        l=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',l);tri=l.reshape(-1,3)
        xyz=v[tri]
        normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        normal/=np.maximum(1.e-12,np.linalg.norm(normal,axis=1))[:,None]
        old=np.empty(len(tri),'i');me.polygons.foreach_get('material_index',old)
        # The three large atlas sheets were made chiefly from oblique/aerial
        # images. Keep genuine individual ground photography, roofs and slopes.
        proj=np.isin(old,[k for k,img in enumerate(maps) if img.endswith('_0.jpg')])
        wall=(np.abs(normal[:,2])<.72)&proj
        height=float(np.ptp(v[:,2]))
        choice=(tall_types if height>.044 else low_types)[i%5]
        side=(i+2)%5 if i%6==0 else choice
        angled=np.abs(normal[:,0])<.43
        which=np.where(angled,choice,side)
        primary=me.uv_layers.active
        data=np.empty((len(me.loops),2),'f')
        primary.uv.foreach_get('vector',data.ravel());uv=data.reshape(-1,3,2)
        for k in np.unique(which[wall]):
            selected=(which==k)&wall
            # Project horizontally along the actual wall and vertically up
            # the local z axis. Continuous world elevations keep floors aligned.
            ns=normal[selected];horiz=np.stack((-ns[:,1],ns[:,0]),axis=1)
            horiz/=np.maximum(.001,np.linalg.norm(horiz,axis=1))[:,None]
            width,tile_h,_=SURFACES[keys[k]]
            wall_uv=np.einsum('fij,fj->fi',xyz[selected,:,:2],horiz)/width
            uv[selected,:,0]=wall_uv+.147*(i%7)
            uv[selected,:,1]=xyz[selected,:,2]/tile_h+.082*(i%9)
            old[selected]=offset+k
        me.polygons.foreach_set('material_index',old);primary.uv.foreach_set('vector',uv.ravel());me.update()
        count+=np.count_nonzero(wall)
    # Several original groups keep their original window details. Contrast
    # those with modern offices and inhabited perimeter blocks at real scales.
    for name,key,oldw,oldh in (
            ('City / Curtain-wall offices','Facade010',.038,.041),
            ('City / Smoked glass civic tower','Facade014',.038,.041),
            ('City / Warm aluminium terraces','Facade020B',.038,.041),
            ('District / Recessed oxidised steel','Facade005',.041,.043)):
        m=bpy.data.materials.get(name)
        if m is not None:
            w,h,_=SURFACES[key];attach(m,groups[key],(oldw/w,oldh/h))
    print('Refitted',count,'vertical survey triangles; retained source roofs and dedicated street photography.',flush=True)
