"""Surveyed park parcels and restored margins of the eight existing reservoirs.

Coordinates are kilometres. The point carriers in the Parks department retain
editable tree heights, planting positions and individual rotations. Seven local
tree meshes are instanced, leaving the whole public forest editable.
"""
from array import array
from collections import defaultdict
from itertools import groupby
from math import atan2, cos, floor, hypot, pi, sin, tau
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector


PERIMETER = 8 * pi
LABEL = 'Edition II  /  Parks, orchards and reservoir margins'
BASINS = ((1.35,10.6,1.9), (2.4,9.1,14.03), (7.1,15.8,8.96),
          (10.5,21.2,23.5), (15.3,23.8,11.4), (21.8,30.6,4.8),
          (28.2,38.5,15.9), (35.2,43.6,7.5))
# These are the actual redevelopment footprints used by urban_form.build.
SITES = ((6.88,.83,.245,.184,-.10), (7.27,12.02,.247,.126,.16),
         (6.91,24.08,.252,.156,-.12), (12.4,7.52,.205,.118,.22),
         (5.47,19.304,.186,.089,-.065), (5.86,19.48,.213,.118,.06),
         (5.655,19.659,.457,.244,-.025))


def xyz(x,s,h):
    a=s/4
    return x,(4-h)*cos(a),(4-h)*sin(a)


def signed(s):
    return (s+PERIMETER*.5)%PERIMETER-PERIMETER*.5


class Batch:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.mi=array('i')
        self.sm=array('b')

    def verts(self,pts):
        n=len(self.v)
        self.v.extend(pts)
        return n

    def face(self,ids,mat,smooth=False):
        self.f.append(ids)
        self.mi.append(mat)
        self.sm.append(smooth)

    def polygon(self,pts,m):
        k=self.verts(pts)
        self.face(tuple(range(k,k+len(pts))),m)

    def rings(self,rings,m,smooth=False):
        count=len(rings[0]); offsets=[self.verts(r) for r in rings]
        for low,high in zip(offsets,offsets[1:]):
            for j in range(count):
                k=(j+1)%count
                self.face((low+j,low+k,high+k,high+j),m,smooth)
        return offsets

    def rod(self,start,end,r1,r2,mat,sides=6):
        p,q=Vector(start),Vector(end)
        direction=(q-p).normalized()
        normal=direction.cross(Vector((0,0,1)))
        if normal.length<.03:
            normal=direction.cross(Vector((1,0,0)))
        normal.normalize()
        lateral=direction.cross(normal)
        outline=[normal*cos(tau*j/sides)+lateral*sin(tau*j/sides) for j in range(sides)]
        self.rings([[p+r1*t for t in outline],[q+r2*t for t in outline]],mat,True)

    def finish(self,name,materials,collection=None):
        if not self.v:
            return None
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f,shade_flat=True)
        # Share the material table, so each survey object is independently editable.
        for mat in materials:
            me.materials.append(mat)
        me.polygons.foreach_set('material_index',self.mi)
        me.polygons.foreach_set('use_smooth',np.asarray(self.sm,dtype=np.bool_))
        me.update()
        ob=bpy.data.objects.new(name,me)
        if collection:
            collection.objects.link(ob)
        return ob


def diffuse(name,col,rough=.83,noise=None):
    m=bpy.data.materials.new('Municipal landscape / '+name)
    m.use_nodes=True;m.diffuse_color=(*col,1)
    nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*col,1)
    p.inputs['Roughness'].default_value=rough
    if noise:
        frq,detail,lo,hi=noise
        pos=nt.nodes.new('ShaderNodeNewGeometry')
        tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=frq
        tex.inputs['Detail'].default_value=detail
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        for e,f,posn in zip(ramp.color_ramp.elements,(lo,hi),(.22,.78)):
            e.color=(*[min(1,c*f) for c in col],1);e.position=posn
        nt.links.new(pos.outputs['Position'],tex.inputs['Vector'])
        nt.links.new(tex.outputs['Fac'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
        if frq>2500:
            bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.28
            bump.inputs['Distance'].default_value=.00016
            nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],p.inputs['Normal'])
            nt.links.new(ramp.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.049
            if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    return m


def lamp_material():
    m=diffuse('shielded bronze park lantern',(.94,.62,.29),.42)
    nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Emission Color'].default_value=(1,.61,.28,1)
    p.inputs['Emission Strength'].default_value=1.5
    municipal=bpy.data.node_groups.get('After dusk  /  Municipal lighting')
    if municipal:
        group=nt.nodes.new('ShaderNodeGroup');group.node_tree=municipal
        if group.outputs.get('Dusk'):
            control=nt.nodes.new('ShaderNodeMath');control.operation='MULTIPLY_ADD'
            control.inputs[1].default_value=2.7;control.inputs[2].default_value=.24
            nt.links.new(group.outputs['Dusk'],control.inputs[0]);nt.links.new(control.outputs[0],p.inputs['Emission Strength'])
    if hasattr(m,'cycles'):
        m.cycles.emission_sampling='NONE'
    return m


def reservoir_material():
    # Only the eight public basins and inland park ponds receive this copy.
    source=next(m for m in bpy.data.materials if m.name=='City / Reservoir / low wind')
    m=source.copy();m.name='Municipal landscape / reservoir swell and grazing-angle glints'
    nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Specular IOR Level'].default_value=.24
    p.inputs['Coat Weight'].default_value=.035
    pos=nt.nodes.new('ShaderNodeNewGeometry')
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=18;tex.inputs['Detail'].default_value=2.4
    nt.links.new(pos.outputs['Position'],tex.inputs['Vector'])
    r=nt.nodes.new('ShaderNodeMapRange')
    r.inputs['To Min'].default_value=.23;r.inputs['To Max'].default_value=.52
    nt.links.new(tex.outputs['Fac'],r.inputs['Value']);nt.links.new(r.outputs['Result'],p.inputs['Roughness'])
    ramp=nt.nodes.new('ShaderNodeValToRGB');e0,e1=ramp.color_ramp.elements
    e0.color=(.027,.071,.073,1);e1.color=(.063,.138,.131,1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
    return source,m


def shelf_water(water):
    m=water.copy();m.name='Municipal landscape / shallow water over river gravels'
    nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MIX'
    old_link=p.inputs['Base Color'].links[0].from_socket
    nt.links.new(old_link,tint.inputs[1]);tint.inputs[2].default_value=(.137,.149,.098,1)
    mud=nt.nodes.new('ShaderNodeAttribute');mud.attribute_name='riverbed_visibility'
    nt.links.new(mud.outputs['Fac'],tint.inputs[0]);nt.links.new(tint.outputs[0],p.inputs['Base Color'])
    return m


def reed_mesh(materials):
    b=Batch();rr=random.Random(743)
    # Three to six overlapping bent leaf-blades to each fine upright growing tip.
    # These 1–2 m sedges are planted in groups where the alluvial bar is exposed.
    for j in range(125):
        a=rr.random()*tau; r=.0028 * rr.random()**.55
        x,y=cos(a)*r,sin(a)*r; phase=rr.random()*tau
        height=rr.uniform(.00046,.0022)*(.93-.20*r/.0028)
        for k in range(3):
            t=phase+k*2.1;w=rr.uniform(.000032,.000105);lean=height*rr.uniform(.21,.85)
            side=Vector((-sin(t)*w,cos(t)*w,0))
            stem=Vector((x,y,0));bend=Vector((x+lean*.28*cos(t),y+lean*.28*sin(t),height*.65))
            tip=Vector((x+lean*cos(t),y+lean*sin(t),height*rr.uniform(.70,1.15)))
            mi=(j+k//2)%3
            b.polygon([stem-side*.18,stem+side*.18,bend+side,bend-side],mi)
            b.polygon([bend-side,bend+side,tip],mi)
    return b.finish('Arborist master / bank sedge and rushes',materials)


def transition_to_lawn(m):
    # Match the survey grass at the outside edge of every bed. The inner
    # fraction gradually reveals leaf mould and groundcover under the branches.
    nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    soil=p.inputs['Base Color'].links[0].from_socket
    parcel=nt.nodes.new('ShaderNodeAttribute');parcel.attribute_name='existing_turf'
    soil_weight=nt.nodes.new('ShaderNodeAttribute');soil_weight.attribute_name='planted_fraction'
    pos=nt.nodes.new('ShaderNodeNewGeometry')
    broad=nt.nodes.new('ShaderNodeTexNoise');broad.inputs['Scale'].default_value=85
    broad.inputs['Detail'].default_value=3.3;nt.links.new(pos.outputs['Position'],broad.inputs['Vector'])
    v=nt.nodes.new('ShaderNodeMapRange')
    v.inputs['From Min'].default_value=.20;v.inputs['From Max'].default_value=.80
    v.inputs['To Min'].default_value=.6;v.inputs['To Max'].default_value=1.42
    nt.links.new(broad.outputs['Fac'],v.inputs[0])
    patch=nt.nodes.new('ShaderNodeVectorMath');patch.operation='SCALE'
    nt.links.new(parcel.outputs['Color'],patch.inputs[0]);nt.links.new(v.outputs['Result'],patch.inputs['Scale'])
    fade=nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(soil_weight.outputs['Fac'],fade.inputs[0]);nt.links.new(patch.outputs['Vector'],fade.inputs[1])
    nt.links.new(soil,fade.inputs[2]);nt.links.new(fade.outputs[0],p.inputs['Base Color'])
    nt.links.new(fade.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.068
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'


def coord_info(ob):
    me=ob.data
    co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    s=np.mod(np.arctan2(co[:,2],co[:,1]).astype(np.float64),tau)*4.
    r=np.hypot(co[:,1],co[:,2])
    flags=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',flags)
    lower=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_start',lower)
    vid=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vid)
    return co[:,0],s,r,flags,vid[lower]


def index_of(me,predicate):
    return [i for i,m in enumerate(me.materials) if m and predicate(m.name)]


def loop_xy(poly,x,angle):
    vs=poly.vertices[:];s0=float(angle[vs[0]])
    return [(float(x[v]),s0+signed(float(angle[v])-s0)) for v in vs]


class Restrictions:
    def __init__(self):
        self.cells=defaultdict(list)

    def add(self,polygon):
        x=[p[0] for p in polygon];s=[p[1] for p in polygon]
        bounds=min(x)-.008,max(x)+.008,min(s)-.008,max(s)+.008
        for i in range(floor(bounds[0]/.2),floor(bounds[1]/.2)+1):
            for j in range(floor(bounds[2]/.2),floor(bounds[3]/.2)+1):
                self.cells[i,j].append((bounds,polygon))

    def occupied(self,x,s):
        for sr in (s%PERIMETER,s%PERIMETER-PERIMETER,s%PERIMETER+PERIMETER):
            for (x0,x1,s0,s1),p in self.cells.get((floor(x/.2),floor(sr/.2)),()):
                if not(x0<=x<=x1 and s0<=sr<=s1):
                    continue
                # Pitches and shore landings need a small service clearance, too.
                inside=False
                for (xa,sa),(xb,sb) in zip(p,p[1:]+p[:1]):
                    da,db=xb-xa,sb-sa
                    f=min(1,max(0,((x-xa)*da+(sr-sa)*db)/max(1e-15,da*da+db*db)))
                    if (x-xa-f*da)**2+(sr-sa-f*db)**2<.0063**2:return True
                    if (sa>sr)!=(sb>sr) and x<xa+(sr-sa)*da/db:inside=not inside
                if inside:return True
        return False


class Park:
    def __init__(self,quads):
        # Row-major face order is retained from the municipal survey mesh.
        ref=quads[0][0][1]
        self.cells=[[(x,ref+signed(s-ref)) for x,s in q] for q in quads]
        self.nx=1
        while self.nx<len(self.cells):
            a=self.cells[self.nx-1][1]; b=self.cells[self.nx][0]
            if abs(a[0]-b[0])+abs(a[1]-b[1])>.000015:break
            self.nx+=1
        self.ny=len(quads)//self.nx
        if self.nx*self.ny!=len(quads):raise ValueError('Damaged municipal park patch')
        (x0,s0),(x1,s1),(x2,s2)=self.at(0,0),self.at(1,0),self.at(0,1)
        self.w=hypot(x1-x0,s1-s0);self.d=hypot(x2-x0,s2-s0)

    def at(self,u,v):
        ux=min(max(0,u),1)*self.nx; vy=min(max(v,0),1)*self.ny
        i=min(int(ux),self.nx-1);j=min(int(vy),self.ny-1)
        a,b,c,d=self.cells[i+j*self.nx]
        fu,fv=ux-i,vy-j
        return tuple((p*(1-fu)+q*fu)*(1-fv)+(t*(1-fu)+r*fu)*fv for p,q,r,t in zip(a,b,c,d))


def read_parks(original,still):
    excluded=Restrictions(); parks=[]
    surfaces=[ob for ob in bpy.data.objects if ob.type=='MESH' and ob.name.startswith('Urban forest and basins')]
    for ob in sorted(surfaces,key=lambda o:o.name):
        me=ob.data;x,s,r,flags,first=coord_info(ob)
        lawn=index_of(me,lambda a:a.startswith('City / Grass'))
        pond=index_of(me,lambda a:a==original.name)
        selection=np.flatnonzero(np.isin(flags,lawn)&(np.abs(r[first]-3.9986)<.00002))
        for pond_id in np.flatnonzero(np.isin(flags,pond)):
            excluded.add(loop_xy(me.polygons[int(pond_id)],x,s))
        for _,indices in groupby(enumerate(selection),lambda q:q[1]-q[0]):
            ids=[int(v) for _,v in indices]
            park=Park([loop_xy(me.polygons[id],x,s) for id in ids])
            park.turf=tuple(me.materials[int(flags[ids[0]])].diffuse_color)
            cx,cs=park.at(.5,.5)
            # Waterfront / Eastbank and the new landmarks are built as full sites.
            if any(abs(xx-cx)<w*.5+park.w*.61+.028 and
                   abs(signed(ss-cs))<d*.5+park.d*.61+.028 for xx,ss,w,d,_ in SITES):
                continue
            parks.append(park)
        for i in pond:me.materials[i]=still
    road=[o for o in bpy.data.objects if o.type=='MESH' and
          o.name.startswith(('Road and walking network','Express tramways / crossing'))]
    for ob in road:
        me=ob.data
        x,s,_,flags,_=coord_info(ob)
        mats=index_of(me,lambda a:a=='City / Clay playing surface')
        for idx in np.flatnonzero(np.isin(flags,mats)):
            excluded.add(loop_xy(me.polygons[int(idx)],x,s))
    return parks,excluded


def read_banks(original,still):
    ob=next(o for o in bpy.data.objects if o.name.startswith('Linear parks / eight reservoir'))
    me=ob.data
    x,s,r,flags,_=coord_info(ob)
    water_ids=index_of(me,lambda n:n==original.name)
    grass_ids=index_of(me,lambda n:n.startswith('City / Grass'))
    pool=defaultdict(lambda:defaultdict(list))
    for layer,ids in enumerate((water_ids,grass_ids)):
        # Duplicate survey vertices at panel seams are intentional.
        chosen=np.flatnonzero(np.isin(flags,ids))
        for idx in chosen:
            for k in me.polygons[int(idx)].vertices:
                xx=float(x[k]);ss=float(s[k])
                candidates=[(abs(signed(ss-centre)),i) for i,(lo,hi,centre) in enumerate(BASINS) if lo-.001<=xx<=hi+.001]
                if candidates:
                    _,i=min(candidates)
                    pool[i,round(xx,5)][layer].append(ss)
    for i in water_ids:me.materials[i]=still
    rows=[[] for _ in BASINS]
    for (i,xx),data in sorted(pool.items()):
        if 0 in data and 1 in data:
            rows[i].append((xx,min(data[1]),min(data[0]),max(data[0]),max(data[1])))
    for row in rows:
        if len(row)<64:raise ValueError('Incomplete reservoir shoreline survey')
    return rows


def tree_mesh(seed,h,r,kind,materials):
    rnd=random.Random(1039+seed*977)
    bb=Batch(); trunk=len(materials)-1
    # Crown positions are correlated within branches. The canopy opens towards
    # the trunk, giving gaps, forks and a broken skyline when viewed from ground.
    def crown(cx,cy,cz,w,d,t,shade):
        phase=rnd.random()*tau; sides=9
        footprint=[rnd.uniform(.76,1.20) for _ in range(sides)]
        rings=[]
        for z,f,spin in ((-.94,.20,0),(-.61,.76,.11),(-.08,1,0),(.57,.78,.15),(.94,.25,.11)):
            ring=[]
            for j in range(sides):
                a=tau*j/sides+phase+spin; g=footprint[j]*f*rnd.uniform(.93,1.07)
                ring.append((cx+w*g*cos(a),cy+d*g*sin(a),cz+t*(z+rnd.uniform(-.065,.065))))
            rings.append(ring)
        offsets=bb.rings(rings,shade,True)
        bb.face(tuple(reversed([offsets[0]+i for i in range(sides)])),shade,True)
        bb.face(tuple(offsets[-1]+i for i in range(sides)),shade,True)

    lean=(rnd.uniform(-.08,.08)*r,rnd.uniform(-.08,.08)*r)
    root=(0,0,0);knee=(lean[0],lean[1],h*.34)
    bb.rod(root,knee,r*.048,r*.030,trunk,8)
    bb.rod(knee,(lean[0]*1.6,lean[1]*1.6,h*.79),r*.03,r*.009,trunk,7)
    phase=rnd.random()*tau
    for n in range(12):
        a=phase+n*2.399+rnd.uniform(-.22,.22)
        z=.48+n*.036+rnd.uniform(-.025,.025)
        extent=r*(.86 if kind=='vase' else 1.)*(1.13-.62*(n/12)**1.3)
        if kind=='pyramidal': extent*=1.07-.46*n/12
        cx,cy=cos(a)*extent,sin(a)*extent
        fork=(lean[0]*1.3,lean[1]*1.3,h*(.29+.021*n))
        joint=(cx*.55,cy*.55,h*(z-.09))
        bb.rod(fork,joint,r*.014,r*.008,trunk)
        bb.rod(joint,(cx,cy,z*h),r*.008,r*.002,trunk,5)
        for j in range(4):
            rad=r*rnd.uniform(.16,.34)
            az=a+(j-1.5)*.81+rnd.uniform(-.27,.27)
            dx=cx+rad*cos(az);dy=cy+rad*sin(az)
            dz=z*h+(j%2-.3)*h*rnd.uniform(.025,.073)
            w=r*rnd.uniform(.30,.46)
            height=h*rnd.uniform(.072,.128)
            if kind=='willow':height*=1.4;dz-=height*.34
            if kind=='orchard':w*=.84
            tone=rnd.choices((0,1,2),(.24,.62,.14))[0]
            crown(dx,dy,dz,w,w*rnd.uniform(.81,1.13),height,tone)
            # Small terminal sprays break the silhouette of broad boughs. Their
            # lighter upper leaves separate enclosed crowns in the long shots.
            if j!=1:
                ang=az+rnd.uniform(-.55,.55);radius=w*rnd.uniform(.70,.91)
                crown(dx+radius*cos(ang),dy+radius*sin(ang),dz+height*rnd.uniform(.28,.75),
                      w*rnd.uniform(.30,.50),w*rnd.uniform(.30,.49),height*rnd.uniform(.35,.55),
                      0 if (j+n)%3 else 1)
    crown(lean[0],lean[1],h*.935,r*.42,r*.39,h*.089,1)
    return bb.finish('Arborist master / '+kind+' %02d'%seed,materials)


def point_layer(coll,master,instances):
    if not instances:return
    positions=[xyz(x,s,level) for x,s,level,_,_ in instances]
    me=bpy.data.meshes.new(master.name+' / planting positions')
    me.from_pydata(positions,[],[]);me.update()
    rot=me.attributes.new('orientation',type='FLOAT_VECTOR',domain='POINT')
    rotation=[]
    # At zero spin, local X runs along cylinder, local Y follows growing s
    # and local Z points inward. Multiply local yaw in that tangent plane.
    for _,s,_,sz,yaw in instances:
        rx=s/4+pi*.5
        e=(Matrix.Rotation(rx,3,'X') @ Matrix.Rotation(yaw,3,'Z')).to_euler()
        rotation.extend(e[:])
    rot.data.foreach_set('vector',np.array(rotation,np.float32))
    scale=me.attributes.new('growth',type='FLOAT',domain='POINT')
    scale.data.foreach_set('value',np.array([q[3] for q in instances],np.float32))
    ob=bpy.data.objects.new(master.name.replace('Arborist master','Planting survey'),me)
    coll.objects.link(ob)
    group=bpy.data.node_groups.new(master.name+' / shared trees','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    inp=group.nodes.new('NodeGroupInput');end=group.nodes.new('NodeGroupOutput')
    ref=group.nodes.new('GeometryNodeObjectInfo');ref.inputs['Object'].default_value=master
    ref.transform_space='ORIGINAL'
    ref.inputs['As Instance'].default_value=True
    ins=group.nodes.new('GeometryNodeInstanceOnPoints')
    namedrot=group.nodes.new('GeometryNodeInputNamedAttribute');namedrot.data_type='FLOAT_VECTOR'
    namedrot.inputs['Name'].default_value='orientation'
    namedscale=group.nodes.new('GeometryNodeInputNamedAttribute');namedscale.data_type='FLOAT'
    namedscale.inputs['Name'].default_value='growth'
    for a,b in ((inp.outputs['Geometry'],ins.inputs['Points']),(ref.outputs['Geometry'],ins.inputs['Instance']),
                (namedrot.outputs['Attribute'],ins.inputs['Rotation']),(namedscale.outputs['Attribute'],ins.inputs['Scale']),
                (ins.outputs['Instances'],end.inputs['Geometry'])):group.links.new(a,b)
    mod=ob.modifiers.new('Measured planting / shared master',type='NODES');mod.node_group=group


def ribbon(batch,trail,width,h,m):
    if len(trail)<2:return
    verts=[]
    for i,(x,s) in enumerate(trail):
        a=trail[max(0,i-1)];b=trail[min(len(trail)-1,i+1)]
        dx=b[0]-a[0];ds=b[1]-a[1];length=max(.00001,hypot(dx,ds))
        offx=-ds/length*width*.5;offs=dx/length*width*.5
        z=h[i] if isinstance(h,list) else h
        verts.append((xyz(x-offx,s-offs,z),xyz(x+offx,s+offs,z)))
    k=batch.verts([p for row in verts for p in row])
    for j in range(len(trail)-1):
        n=k+2*j;batch.face((n,n+2,n+3,n+1),m)


def lantern(bb,x,s,h,warm,iron):
    # Full-cutoff lantern, with only its small lower prism made emissive.
    pole=(x,s,h+.0034)
    bb.rod(xyz(x,s,h),xyz(*pole),.000105,.000085,iron,5)
    ex=x+.00054
    bb.rod(xyz(*pole),xyz(ex,s,h+.0036),.00008,.00013,iron,5)
    bb.rod(xyz(ex,s,h+.00337),xyz(ex,s,h+.00355),.0003,.00033,warm,6)


def path_distance(u,v,path,w,d):
    nearest=99.
    for (x,y),(xb,yb) in zip(path,path[1:]):
        du=(xb-x)*w;dv=(yb-y)*d;px=(u-x)*w;py=(v-y)*d
        f=min(1,max(0,(px*du+py*dv)/max(1e-12,du*du+dv*dv)))
        nearest=min(nearest,hypot(px-f*du,py-f*dv))
    return nearest


def safe_branch(park,restriction,a,b,seed):
    mid=((a[0]+b[0])*.5,(a[1]+b[1])*.5)
    ctrl=(mid[0]+.105*cos(seed),mid[1]+.12*sin(seed))
    pts=[]
    for i in range(16):
        t=i/15;g=1-t
        u=g*g*a[0]+2*g*t*ctrl[0]+t*t*b[0];v=g*g*a[1]+2*g*t*ctrl[1]+t*t*b[1]
        if restriction.occupied(*park.at(u,v)):return []
        pts.append((u,v))
    return pts


def plant_parks(parks,restrictions,point_sets,bb):
    planted=0;turf_weights=[]
    # Slots are loam, meadow humus, litter, dry sediment, aquatic shelf,
    # porous paving, dark metal, lantern and weathered bronze bridge deck.
    for i,p in enumerate(parks):
        rnd=random.Random(80731+i*163)
        oldpath=[(.038,.159),(.379,.324),(.687,.764),(.940,.896)]
        paths=[oldpath]
        for gate,junct in [((.99,.17),(.687,.764)),((.17,.99),(.379,.324))][:1+(i%4==0)]:
            branch=safe_branch(p,restrictions,gate,junct,i*1.3)
            if branch:
                paths.append(branch)
                ribbon(bb,[p.at(*uv) for uv in branch],rnd.uniform(.0028,.0044),.00363,5)
                if i%3!=2:
                    for uv in branch[3:-2:5]:
                        x,s=p.at(uv[0]+.005,uv[1]-.004)
                        lantern(bb,x,s,.0036,7,6)

        grove=[]
        for u,v in rnd.sample([(.23,.29),(.73,.25),(.27,.72),(.76,.69),(.47,.48)],3):
            grove.append((u+rnd.uniform(-.065,.065),v+rnd.uniform(-.065,.065),rnd.uniform(.10,.23),rnd.uniform(.09,.19),rnd.uniform(0,tau)))
        # A few working orchards retain deliberately parallel rows, while
        # civic woodland forms off-centre groups with a clear central glade.
        orchard=i%9==3
        budget=max(55,int(p.w*p.d*1100))
        spatial=defaultdict(list)
        def separated(x,s):
            k,j=floor(x/.01),floor(s/.01)
            for a in (k-1,k,k+1):
                for b in (j-1,j,j+1):
                    if any((x-x0)**2+(s-s0)**2<.009**2 for x0,s0 in spatial.get((a,b),())):return False
            spatial[k,j].append((x,s));return True

        for j in range(min(340,budget*2)):
            if orchard and j<budget:
                cols=max(5,round(p.w*.6/.014))
                u=.12+(j%cols)*.014/p.w+rnd.uniform(-.004,.004)
                v=.12+(j//cols)*.020/p.d+rnd.uniform(-.003,.003)
                if u>.88 or v>.83:continue
                index=3
            else:
                u0,v0,w,d,phase=grove[j%3]
                ang=tau*rnd.random();rad=min(1.35,abs(rnd.gauss(0,.58)))
                u=u0+cos(ang)*rad*w+sin(phase)*sin(ang)*rad*d*.47
                v=v0+sin(ang)*rad*d
                index=rnd.choices((0,1,2,3,4,5,6),(4,4,2,.7,2,1,.8))[0]
            if min(u,v,1-u,1-v)<.032:continue
            if any(path_distance(u,v,path,p.w,p.d)<.0064 for path in paths):continue
            x,s=p.at(u,v)
            if restrictions.occupied(x,s) or not separated(x,s):continue
            point_sets[index].append((x,s,.0028,rnd.uniform(.75,1.30),rnd.uniform(0,tau)));planted+=1
        # Multi-tone, irregular open soil beds sit under actual groves.
        for k,(u,v,w,d,phase) in enumerate(grove):
            points=[]
            first=[]
            for j in range(28):
                a=tau*j/28
                n=1+.13*sin(3*a+phase)+.12*cos(5*a-phase)+.08*sin(7*a+.9*phase)
                ou=cos(a)*w*n;ov=sin(a)*d*n
                uv=(u+.78*ou,v+.78*ov)
                first.append(uv)
                points.append(p.at(*uv))
            if any(min(*uv,1-uv[0],1-uv[1])<.02 or restrictions.occupied(*pt) for uv,pt in zip(first,points)):continue
            if restrictions.occupied(*p.at(u,v)):continue
            # Ground-level turf islands are gently mounded; paths remain higher.
            # Perimeter triangles follow cylinder curvature and avoid n-gon spans.
            outer=bb.verts([xyz(*pos,.00172) for pos in points])
            inner=bb.verts([xyz(*p.at(u+.74*(uu-u),v+.74*(vv-v)),.00235) for uu,vv in first])
            center=bb.verts([xyz(*p.at(u,v),.0025)])
            for j in range(len(points)):
                turf_weights.extend(((outer+j,0.0,p.turf),(inner+j,.79,p.turf)))
            turf_weights.append((center,1.0,p.turf))
            for j in range(len(points)):
                n=(j+1)%len(points)
                bb.face((outer+j,outer+n,inner+n,inner+j),k%2,True)
                bb.face((inner+j,inner+n,center),k%2,True)
            for j in range(rnd.randrange(8,24)):
                ang=rnd.uniform(0,tau);rad=rnd.uniform(.47,.99)
                uv=(u+.75*w*rad*cos(ang),v+.75*d*rad*sin(ang))
                x,s=p.at(*uv)
                if any(path_distance(*uv,path,p.w,p.d)<.0048 for path in paths) or restrictions.occupied(x,s):continue
                point_sets[8].append((x,s,.0026,rnd.uniform(.65,1.43),rnd.random()*tau))
    return planted,turf_weights


def interpolate_row(row,t):
    f=max(0,min(1,t))*(len(row)-1);j=min(len(row)-2,int(f));a=f-j
    return tuple(v*(1-a)+w*a for v,w in zip(row[j],row[j+1]))


def shore_bridge(bb,row,t):
    xx,bl,wl,wr,br=interpolate_row(row,t)
    low=wl+.20*(bl-wl);high=wr+.20*(br-wr)
    width=high-low
    path=[(xx+.011*sin(pi*i/24),low+width*i/24) for i in range(25)]
    z=[.00395+.0073*sin(pi*i/24)**1.15 for i in range(25)]
    ribbon(bb,path,.0055,z,8)
    for side in (-1,1):
        guard=[]
        for (x,s),height in zip(path,z):guard.append(xyz(x+side*.00272,s,height+.00127))
        for j in range(24):
            bb.rod(guard[j],guard[j+1],.00008,.00008,6,5)
            if j%2==0:bb.rod(guard[j],xyz(path[j][0]+side*.00272,path[j][1],z[j]),.00009,.00009,6,5)
    for j in range(0,24,3):
        for side in (-1,1):
            q=j+3
            bb.rod(xyz(path[j][0]+side*.00198,path[j][1],z[j]-.00024),
                   xyz(path[q][0]+side*.00198,path[q][1],z[q]-.00024),.00023,.00023,6,5)
    for j in (4,19):
        lantern(bb,path[j][0]+.00255,path[j][1],z[j],7,6)
    for j in (7,16):
        xx,ss=path[j]
        for side in (-1,1):
            bb.rod(xyz(xx+side*.00195,ss,.0010),xyz(xx+side*.00195,ss,z[j]),.00032,.00032,6)
    return 1


def shores(allrows,restrictions,point_sets,bb):
    planted=0;crossings=0;wet_edge=[]
    for i,rows in enumerate(allrows):
        rnd=random.Random(92831+i*377)
        # Reed fringes disappear at landings and concentrate around sheltered
        # coves. Break every original 54 m edge at intermediate points.
        bridge_ts=[]
        for candidate in (.155,.43,.73,.91):
            xx,bl,wl,wr,br=interpolate_row(rows,candidate)
            if i==1 and 7.48<xx<8.14:continue  # Express 1 bridge and station approach
            if .012<wr-wl<.135 and br-bl<.46:
                bridge_ts.append(candidate)
                crossings+=shore_bridge(bb,rows,candidate)
                if len(bridge_ts)==2:break
        for side in (-1,1):
            shore_vertices=[]
            for j in range((len(rows)-1)*4+1):
                t=j/((len(rows)-1)*4);xx,bl,wl,wr,br=interpolate_row(rows,t)
                edge=wl if side==-1 else wr;bank=bl if side==-1 else br
                shoulder=abs(bank-edge);waterwidth=wr-wl
                # Slender shoals with one meandering inner edge and fading ends.
                current=.5+.23*sin(1.9*xx+i+side)+.18*sin(5.6*xx-.6*side)+.095*sin(12.4*xx+i)
                shoal=max(.0008,min(waterwidth*.18,(.002+.019*max(0,current+.15*sin(19*xx+i)+.08*cos(41*xx-side))**1.4)))
                soil=min(shoulder*.087,.0015+.009*max(0,current)**1.6)
                positions=((edge-side*shoal,.00325),(edge-side*shoal*.23,.00333),
                           (edge+side*.0006,.00375),(edge+side*soil,.00337))
                shore_vertices.append([xyz(xx,ss,h) for ss,h in positions])
                # Lacustrine emergent vegetation occurs in discrete patches at
                # the protective side of meanders. Alternate inundated sedges
                # with low willow scrub beside the raised existing path.
                reach=current+.22*sin(8.2*xx+side*2)+.16*cos(16*xx+i)
                near_rail=i==1 and 7.532<xx<8.095 and abs(edge-14.07)<.032
                if reach>.57 and not near_rail and waterwidth>.035 and shoulder>.018:
                    for n in range(rnd.randrange(2,9) if reach>.8 else rnd.randrange(1,4)):
                        cell_x=xx+rnd.uniform(-.005,.005)
                        across=rnd.uniform(-.50*shoal,.88*soil)
                        point_sets[7].append((cell_x,edge+side*across,.00335,rnd.uniform(.73,1.7),rnd.random()*tau))
                    if j%3==1 and shoulder>.029:
                        for n in range(rnd.randrange(1,4)):
                            across=rnd.uniform(soil*.48,min(shoulder*.13,soil*1.36))
                            point_sets[8].append((xx+rnd.uniform(-.004,.004),edge+side*across,.00362,rnd.uniform(.65,1.40),rnd.random()*tau))
                if j==0 or j%3:continue
                sidewalk=edge+side*shoulder*.20
                if j%12==0 and .02<t<.98 and not restrictions.occupied(xx,sidewalk):
                    lantern(bb,xx,sidewalk+side*.0049,.0033,7,6)
                u=.56+.27*sin(xx*1.30+side+i)+.17*cos(3.6*xx+side)
                for group in range(rnd.randint(2,9) if u>.31 else rnd.randint(0,2)):
                    px=xx+rnd.uniform(-.020,.020)
                    outer=shoulder*rnd.uniform(.31,.89)
                    ss=edge+side*outer
                    if any(abs(t-ft)*(rows[-1][0]-rows[0][0])<.024 for ft in (.26,.62,.82,*bridge_ts)):continue
                    if i==1 and 7.532<px<8.095 and abs(ss-14.07)<.032:continue
                    if restrictions.occupied(px,ss):continue
                    which=rnd.choices((0,1,2,4,5,6),(1,1.3,.65,1.1,3.4,1.0))[0]
                    point_sets[which].append((px,ss,.0038,rnd.uniform(.70,1.24),rnd.random()*tau));planted+=1
                # Low multi-stem alder and willow in stable shelves; leave the
                # riverside walk open. They occupy isolated reaches, not a hedge.
                if current>.69 and j%9==0 and shoulder>.07 and not (i==1 and 7.532<xx<8.095 and abs(edge-14.07)<.032):
                    point_sets[5].append((xx+.002,edge+side*soil*.8,.0033,rnd.uniform(.43,.65),rnd.random()*tau));planted+=1
            for a,b in zip(shore_vertices,shore_vertices[1:]):
                for j,mi in enumerate((4,3,2)):
                    pts=[a[j],b[j],b[j+1],a[j+1]]
                    if j==0:
                        off=len(bb.v)
                        weights=(.015,.015,.77,.77)
                        wet_edge.extend((off+n,value) for n,value in enumerate(weights if side==1 else weights[::-1]))
                    bb.polygon(pts if side==1 else pts[::-1],mi)
    return planted,crossings,wet_edge


def launches(allrows,coll,mats):
    # Small electric maintenance launches. Speed stays around 6–9 m/s.
    for i in (0,2,4,5):
        rows=allrows[i]
        bb=Batch()
        frames=[(-.0080,.00070,.00062),(-.006,.00205,.00069),(.003,.0021,.00077),(.006,.00175,.00104),(.0086,.00012,.00124)]
        for (x0,w0,h0),(x1,w1,h1) in zip(frames,frames[1:]):
            for side in (-1,1):
                bb.polygon([(x0,0,.00006),(x1,0,.00006),(x1,w1*side,h1),(x0,w0*side,h0)],6)
            bb.polygon([(x0,-w0,h0),(x1,-w1,h1),(x1,w1,h1),(x0,w0,h0)],8)
        for side in (-1,1):
            bb.rod((.0003,side*.0015,.0011),(.0003,side*.00123,.00281),.0001,.0001,6)
            bb.rod((-.003,side*.0015,.0011),(-.003,side*.00123,.00281),.0001,.0001,6)
        bb.polygon([(-.0036,-.00158,.00286),(.0009,-.00158,.00286),(.0009,.00158,.00286),(-.0036,.00158,.00286)],8)
        bb.rod((.00075,0,.00285),(.00075,0,.00329),.00022,.00019,7)
        ob=bb.finish('Water authority launch / reach %02d'%(i+1),mats,coll)
        start=.345+.031*(i%3);dist=(.007+.0004*i)*24
        travel=dist/(rows[-1][0]-rows[0][0])
        for f in (1,97,193,289,385,481,576):
            t=start+travel*(f-1)/575
            x,_,lo,hi,_=interpolate_row(rows,t)
            _,_,lo1,hi1,_=interpolate_row(rows,t+.002)
            s=lo+.43*(hi-lo);s1=lo1+.43*(hi1-lo1)
            az=atan2(s1-s,(rows[-1][0]-rows[0][0])*.002)
            ob.location=xyz(x,s,.003);
            ob.rotation_euler=(Matrix.Rotation(s/4+pi*.5,3,'X') @ Matrix.Rotation(az,3,'Z')).to_euler()
            ob.keyframe_insert(data_path='location',frame=f)
            ob.keyframe_insert(data_path='rotation_euler',frame=f)
        ob['Purpose']='Electric basin inspection / follows the surveyed fairway'


def build():
    root=bpy.data.collections.get(LABEL)
    if root:return root
    root=bpy.data.collections.new(LABEL)
    host=next(c for c in bpy.data.collections if 'Parks and urban forest' in c.name)
    host.children.link(root)
    source,still=reservoir_material()
    parks,restrictions=read_parks(source,still)
    basins=read_banks(source,still)
    if not parks:raise ValueError('No surveyed municipal park parcels found')
    pp=[[] for _ in range(9)]
    materials=[diffuse('mixed grass and leaf litter',(.112,.132,.066),noise=(335,3,.65,1.3)),
               diffuse('shade tolerant groundcover',(.097,.147,.086),noise=(423,3,.67,1.31)),
               diffuse('sedge tussock and humus',(.130,.133,.068),noise=(580,3,.6,1.38)),
               diffuse('fine alluvial gravel and wet silt',(.147,.129,.089),.81,(750,3,.68,1.32)),
               shelf_water(still),
               diffuse('permeable limestone footpath',(.307,.280,.213),.83,(830,2,.76,1.21)),
               diffuse('gunmetal and marine paint',(.068,.085,.082),.46),
               lamp_material(),diffuse('oiled hardwood and bronze nosing',(.226,.176,.112),.56)]
    park_art=Batch();shore_art=Batch()
    for m in materials[:2]:transition_to_lawn(m)
    land_count,turf_weights=plant_parks(parks,restrictions,pp,park_art)
    river_count,bridges,wet_edge=shores(basins,restrictions,pp,shore_art)
    park=park_art.finish('Park estates / woodland floors, footpath branches and lanterns',materials,root)
    coverage=park.data.attributes.new('planted_fraction',type='FLOAT',domain='POINT')
    coverage_values=np.zeros(len(park.data.vertices),dtype=np.float32)
    turf_values=np.zeros((len(park.data.vertices),4),dtype=np.float32)
    for idx,f,tint in turf_weights:coverage_values[idx]=f;turf_values[idx]=tint
    coverage.data.foreach_set('value',coverage_values)
    turf=park.data.color_attributes.new(name='existing_turf',type='FLOAT_COLOR',domain='POINT')
    turf.data.foreach_set('color',turf_values.ravel())
    bank=shore_art.finish('Eight reservoirs / shoals, sedge banks, pedestrian crossings and lamps',materials,root)
    riverbed=bank.data.attributes.new('riverbed_visibility',type='FLOAT',domain='POINT')
    weights=np.zeros(len(bank.data.vertices),dtype=np.float32)
    for vid,val in wet_edge:weights[vid]=val
    riverbed.data.foreach_set('value',weights)
    bark=diffuse('rough poplar bark',(.140,.111,.073),.89,(3700,2,.68,1.3))
    tree_designs=(('spreading plane',.018,.0071,(.128,.196,.095)),
                  ('white oak',.020,.0078,(.104,.172,.079)),
                  ('pyramidal',.023,.0052,(.110,.186,.116)),
                  ('orchard',.0089,.0046,(.170,.230,.098)),
                  ('vase',.016,.0062,(.164,.208,.088)),
                  ('willow',.015,.0075,(.145,.194,.121)),
                  ('field maple',.013,.0061,(.205,.193,.083)))
    for i,(kind,h,r,col) in enumerate(tree_designs):
        palettes=[diffuse(kind+' / '+name,tuple(c*t for c in col),.87,(3100,3,.77,1.25)) for name,t in (('outer leaves',1.12),('green crown',.92),('shaded leaf mass',.71))]
        master=tree_mesh(i,h,r,kind,palettes+[bark]);point_layer(root,master,pp[i])
    rush_colors=[diffuse('rush blades '+str(i),c,.83) for i,c in enumerate(((.164,.200,.084),(.132,.172,.071),(.284,.254,.116)))]
    point_layer(root,reed_mesh(rush_colors),pp[7])
    willow_colors=[diffuse('alder coppice '+str(i),c,.85,(4160,2,.71,1.27)) for i,c in enumerate(((.176,.197,.089),(.139,.175,.081),(.111,.143,.065)))]
    shrub=tree_mesh(8,.00315,.00225,'alder coppice',willow_colors+[bark]);point_layer(root,shrub,pp[8])
    launches(basins,root,materials)
    root['Emergent reed patches']=len(pp[7]);root['Shrub groups']=len(pp[8])
    root['Surveyed park parcels']=len(parks);root['Trees / park parcels']=land_count
    root['Trees / reservoir margins']=river_count;root['Pedestrian bridges']=bridges
    root['Basis']='Existing grass and reservoir mesh survey, residential plots excluded. Units km.'
    print('GREENBELT',len(parks),'parks,',land_count+river_count,'trees,',bridges,'footbridges',flush=True)
    return root

