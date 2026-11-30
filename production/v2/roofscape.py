"""Refit the broad northern roof decks with surveyed service access and plant."""
from pathlib import Path
import math
import random
import bpy
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from exterior import MeshBatch
from surveyed_blocks import mesh_arrays


ROOT=Path(__file__).resolve().parents[2]
ROOFS=('City / Service roof','City / Standing-seam roof','City / Pale skylight roof')


def scan_roofs():
    for name,key,scale,tint in (
            (ROOFS[0],'bitumen',3.2,(.14,.15,.145)),
            (ROOFS[1],'box_profile_metal_sheet',13.,(.265,.285,.29)),
            (ROOFS[2],'bitumen',3.2,(.475,.49,.49)),
            ('District / Oxidised zinc / northlight','box_profile_metal_sheet',13.,(.23,.25,.256))):
        m=bpy.data.materials.get(name)
        if not m:continue
        nt=m.node_tree;n=nt.nodes;link=nt.links.new
        p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
        uv=n.new('ShaderNodeUVMap')
        mapping=n.new('ShaderNodeVectorMath');mapping.operation='SCALE';mapping.inputs['Scale'].default_value=scale
        link(uv.outputs[0],mapping.inputs[0])
        outputs=[]
        for channel in ('diff','rough','disp'):
            f=ROOT/'media/roofing'/f'{key}_{channel}_2k.jpg'
            im=bpy.data.images.load(str(f),check_existing=True)
            im.colorspace_settings.name='sRGB' if channel=='diff' else 'Non-Color'
            im.pack();im.filepath='//../media/roofing/'+f.name
            tex=n.new('ShaderNodeTexImage');tex.image=im;link(mapping.outputs[0],tex.inputs[0]);outputs.append(tex.outputs[0])
        saturation=n.new('ShaderNodeHueSaturation')
        saturation.inputs['Saturation'].default_value=.31
        link(outputs[0],saturation.inputs['Color'])
        tone=n.new('ShaderNodeMixRGB');tone.blend_type='MIX'
        tone.inputs[0].default_value=.40 if key=='bitumen' else .60
        tone.inputs[1].default_value=(*tint,1);link(saturation.outputs[0],tone.inputs[2])
        link(tone.outputs[0],p.inputs['Base Color']);link(outputs[1],p.inputs['Roughness'])
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.26
        bump.inputs['Distance'].default_value=.000045 if key=='box_profile_metal_sheet' else .000012
        link(outputs[2],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])


def material(name,rgb,metal,rough):
    m=bpy.data.materials.new('Building services / '+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    for name,val in (('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough)):
        p.inputs[name].default_value=val
    return m


def library(col):
    pale=material('aged aluminium jackets',(.44,.46,.44),.68,.37)
    dark=material('tar curb and rubber',(.065,.07,.068),.09,.75)
    rail=material('galvanised steel support',(.21,.235,.23),.65,.46)
    glass=material('wired skylight glass',(.12,.22,.237),.48,.25)
    green=material('roof sedum and nursery',(.105,.144,.08),.01,.88)
    gravel=material('washed service gravel',(.34,.315,.249),.05,.76)
    X,Y,Z=[Vector(v)*.001 for v in ((1,0,0),(0,1,0),(0,0,1))]
    def box(b,x,y,z,w,d,h,mat):
        b.box(X*x+Y*y+Z*z,X*(w*.5),Y*(d*.5),Z*(h*.5),mat)
    def drum(b,x,y,z,r,h,mat):
        pts=[X*(x+r*math.cos(math.tau*i/18))+Y*(y+r*math.sin(math.tau*i/18))+Z*(z+q*h) for q in (0,1) for i in range(18)]
        faces=[tuple(range(17,-1,-1)),tuple(range(18,36))]
        faces += [(i,(i+1)%18,18+(i+1)%18,18+i) for i in range(18)]
        b.append(pts,faces,mat)
    masters=[]
    for typ,name in enumerate(('Twin heat rejection bank','Laundry daylight monitor','Service cistern and inspection stair','Nursery and roof access')):
        b=MeshBatch()
        box(b,0,0,.06,12.2,6.0,.12,dark)
        box(b,0,-2.48,.16,11.3,.66,.13,gravel)
        for xx in (-5.55,0,5.55):box(b,xx,0,.19,.28,5.25,.24,rail)
        if typ==0:
            for xx in (-3.42,.08,3.58):
                box(b,xx,.18,1.0,3.15,3.85,1.58,pale)
                for yy in (-.70,1.08):
                    drum(b,xx,yy,1.78,.77,.12,dark)
                    for k in range(5):
                        a=k*math.tau/5
                        c=X*(xx+.34*math.cos(a))+Y*(yy+.34*math.sin(a))+Z*1.915
                        b.box(c,(X*math.cos(a)+Y*math.sin(a))*.27,(-X*math.sin(a)+Y*math.cos(a))*.075,Z*.018,rail)
                for k in range(6):box(b,xx,-1.765,.53+k*.175,2.97,.04,.062,rail)
            box(b,0,2.32,.64,11.6,.38,.43,rail)
        elif typ==1:
            for a in range(3):
                xx=-3.75+a*3.7
                box(b,xx,.17,.70,3.44,3.65,1.02,pale)
                box(b,xx,.17,1.25,3.24,3.52,.12,glass)
                for i in range(4):box(b,xx-1.5+i,0,1.35,.065,3.56,.11,rail)
            box(b,4.3,2.24,.70,2.35,.86,1.12,rail)
        elif typ==2:
            for x,r in ((-2.75,1.69),(.91,1.46)):
                drum(b,x,.15,.33,r,3.04,pale)
                for j in (0,1.47,2.9):drum(b,x,.15,.41+j,r+.035,.07,rail)
                drum(b,x,.15,3.37,r*.90,.106,rail)
                drum(b,x,.15,3.47,.38,.11,dark)
            box(b,4.53,.28,1.53,1.28,3.76,2.52,rail)
            for k in range(8):box(b,4.53,-1.73+.345*k,.23+.27*k,1.13,.36,.22,gravel)
        else:
            for i in range(3):
                box(b,-2.15+i*.08,-1.31+i*1.62,.30,6.59,1.25,.37,rail)
                box(b,-2.15+i*.08,-1.31+i*1.62,.565,6.36,1.06,.20,green)
            box(b,3.53,.14,1.31,3.04,3.67,2.15,pale)
            box(b,3.53,.14,2.47,3.35,3.92,.22,rail)
            box(b,3.52,-1.72,1.18,1.21,.06,2.0,dark)
        masters.append(b.make(name,col))
    return masters


def build():
    scan_roofs()
    city=bpy.data.collections['ASIA ONE  /  CIVIL HABITAT']
    col=bpy.data.collections.new('Roofscape / occupied service decks');city.children.link(col)
    lib=bpy.data.collections.new('Roof engineering / four editable masters');lib.use_fake_user=True
    masters=library(lib);rng=random.Random(1132)
    groups=[([],[]) for m in masters]
    for obj in list(city.all_objects):
        if not obj.name.startswith(('Building fabric  /','Renewed city blocks  /')):continue
        inds=[i for i,m in enumerate(obj.data.materials) if m and m.name in ROOFS]
        if not inds:continue
        v,l,start,nr,mi=mesh_arrays(obj)
        candidates=np.flatnonzero(np.isin(mi,inds)&(nr==4))
        if not len(candidates):continue
        pts=v[l[start[candidates,None]+np.arange(4)]]
        centers=pts.mean(axis=1)
        edge0=pts[:,1]-pts[:,0];edge1=pts[:,3]-pts[:,0]
        wide=np.linalg.norm(edge0,axis=1);deep=np.linalg.norm(edge1,axis=1)
        active=(wide>.019)&(deep>.014)&(wide<.20)&(deep<.18)&(centers[:,0]<18.)
        if not np.any(active):continue
        bvh=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())
        for j in np.flatnonzero(active):
            if rng.random()>.46:continue
            center=Vector(centers[j]);up=Vector((0,-center.y,-center.z)).normalized()
            t=Vector(edge0[j]).normalized();t=(t-up*t.dot(up)).normalized()
            y=up.cross(t).normalized()
            toward=Vector(edge1[j]).normalized()
            center+=t*rng.uniform(-.14,.14)*wide[j]+toward*rng.uniform(-.13,.13)*deep[j]
            # Remove islands beneath stepped wings or overlapping headhouses.
            if any(bvh.ray_cast(center+t*dx+y*dy+up*.00013,up,.044)[0] is not None
                   for dx,dy in ((0,0),(.0052,.0024),(-.0052,.0024),(.0052,-.0024),(-.0052,-.0024))):continue
            kind=rng.choices(range(4),weights=(.43,.22,.14,.21))[0]
            places,rots=groups[kind];places.append(center)
            rots.extend(Matrix((t,y,up)).transposed().to_euler())
    for master,(places,rots) in zip(masters,groups):
        m=bpy.data.meshes.new(master.name+' / positions');m.from_pydata(places,[],[])
        m.attributes.new('deck axes','FLOAT_VECTOR','POINT').data.foreach_set('vector',rots)
        ob=bpy.data.objects.new('Rooftops / '+master.name,m);col.objects.link(ob)
        g=bpy.data.node_groups.new(ob.name,'GeometryNodeTree')
        for side in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
        fi=g.nodes.new('NodeGroupInput');fo=g.nodes.new('NodeGroupOutput')
        ref=g.nodes.new('GeometryNodeObjectInfo');ref.inputs['Object'].default_value=master;ref.inputs['As Instance'].default_value=True
        inst=g.nodes.new('GeometryNodeInstanceOnPoints');at=g.nodes.new('GeometryNodeInputNamedAttribute')
        at.data_type='FLOAT_VECTOR';at.inputs['Name'].default_value='deck axes'
        for a,b in ((fi.outputs[0],inst.inputs['Points']),(ref.outputs['Geometry'],inst.inputs['Instance']),(at.outputs['Attribute'],inst.inputs['Rotation']),(inst.outputs[0],fo.inputs[0])):g.links.new(a,b)
        ob.modifiers.new('Editable rooftop service banks','NODES').node_group=g
    count=sum(len(p) for p,r in groups)
    col['Service installations']=count
    print('ROOFSCAPE',count,'clear, oriented service banks.',flush=True)
    return col
