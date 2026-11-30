"""Rebuild the two inhabited Liangtan courtyards on the surveyed north bank.

Call after surveyed_blocks.build(). Replaces two verified GN addresses, without
changing the shared municipal prototype. Dimensions inside each site are metres.
The master kit is James Ray Cock's CC0 Modular Urban Apartments Facade.
"""
from collections import defaultdict
import math
from pathlib import Path
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'media'/'residence'
KIT=SOURCE/'modular_urban_apartments_facade_1k.gltf'
NAME='Edition II / Liangtan waterside housing'
SITES=((7.66270,14.21210,'West / laundry courtyard'),(7.74286,14.21465,'East / terrace houses'))
MODULES=('door_centered_small_01','wall_door_centered_small_01','wall_standard_standard_01',
         'wall_window_centered_double_02','window_centered_double_02','wall_window_centered_large_03',
         'window_centered_large_03','wall_window_centered_small_03','window_centered_small_03',
         'cornice_standard_standard_01','dado_standard_standard_01','base_standard_01')


def recolor_kit(m):
    nt=m.node_tree
    p=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p:return
    if m.name.endswith('_glass'):
        for k in list(p.inputs['Alpha'].links):nt.links.remove(k)
        p.inputs['Alpha'].default_value=.28
        return
    base=p.inputs['Base Color']
    if not base.is_linked:return
    old=base.links[0].from_socket
    h=nt.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.5
    nt.links.new(old,h.inputs['Color']);nt.links.new(h.outputs['Color'],base)
    nt.links.new(h.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.044
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'


def import_kit():
    before=set(bpy.data.objects);images=set(bpy.data.images);mats=set(bpy.data.materials);collections=set(bpy.data.collections)
    bpy.ops.import_scene.gltf(filepath=str(KIT))
    fresh=set(bpy.data.objects)-before;source={o.name:o for o in fresh}
    if not all(n in source for n in MODULES):raise ValueError('Unexpected residential kit revision')
    # The glTF importer honours Blender's scene.scale_length (1000 in the
    # habitat). Our per-estate tangent transform scales metres to km once.
    # Use a surveyed 3 m panel as ruler so import unit settings cannot double-scale.
    tile=source['wall_standard_standard_01'].data.vertices
    metres=3./(max(v.co.x for v in tile)-min(v.co.x for v in tile))
    for mesh in {source[n].data for n in MODULES}:
        mesh.transform(Matrix.Scale(metres,4))
    library=bpy.data.collections.new('Liangtan / modular wall and casement masters')
    library.use_fake_user=True
    for i,n in enumerate(MODULES):
        o=source[n]
        for c in list(o.users_collection):c.objects.unlink(o)
        library.objects.link(o);o.matrix_world=Matrix.Identity(4)
        o.name='%02d / %s'%(i,n);o['Attribution']='James Ray Cock / Poly Haven / CC0'
    for o in fresh-set(library.objects):bpy.data.objects.remove(o,do_unlink=True)
    for c in set(bpy.data.collections)-collections:
        if c!=library and not len(c.all_objects):bpy.data.collections.remove(c)
    for im in set(bpy.data.images)-images:
        if im.filepath:
            path=Path(bpy.path.abspath(im.filepath))
            if path.is_file():
                if not im.packed_file:im.pack()
                im.filepath='//../media/residence/textures/'+path.name
    for m in set(bpy.data.materials)-mats:recolor_kit(m)
    return library


def kit_graph(library):
    ng=bpy.data.node_groups.new('Liangtan / measured facade bays','GeometryNodeTree')
    ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    source=ng.nodes.new('NodeGroupInput');out=ng.nodes.new('NodeGroupOutput')
    ref=ng.nodes.new('GeometryNodeCollectionInfo');ref.inputs['Collection'].default_value=library
    ref.inputs['Separate Children'].default_value=True;ref.inputs['Reset Children'].default_value=True
    ins=ng.nodes.new('GeometryNodeInstanceOnPoints');ins.inputs['Pick Instance'].default_value=True
    ng.links.new(ref.outputs['Instances'],ins.inputs['Instance']);ng.links.new(source.outputs[0],ins.inputs['Points'])
    for nm,dt,sock in (('component','INT','Instance Index'),('bearing','FLOAT_VECTOR','Rotation'),('dimension','FLOAT_VECTOR','Scale')):
        v=ng.nodes.new('GeometryNodeInputNamedAttribute');v.data_type=dt;v.inputs['Name'].default_value=nm
        ng.links.new(v.outputs['Attribute'],ins.inputs[sock])
    ng.links.new(ins.outputs[0],out.inputs[0])
    return ng


def material(name,rgb,metal,rough,emission=0,noise=0):
    m=bpy.data.materials.new('Liangtan / '+name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    p.inputs['Emission Color'].default_value=(*rgb,1);p.inputs['Emission Strength'].default_value=emission
    if noise:
        uv=nt.nodes.new('ShaderNodeTexCoord');t=nt.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=noise;t.inputs['Detail'].default_value=3.
        nt.links.new(uv.outputs['Object'],t.inputs[0])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        for e,w in zip(ramp.color_ramp.elements,(.74,1.2)):e.color=(*[min(1,k*w) for k in rgb],1)
        nt.links.new(t.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    return m


def foundation(x,s):
    a=s/4;angle=math.radians(1.823)
    xaxis=Vector((1,0,0));saxis=Vector((0,-math.sin(a),math.cos(a)));up=Vector((0,-math.cos(a),-math.sin(a)))
    f=xaxis*math.cos(angle)+saxis*math.sin(angle);q=-xaxis*math.sin(angle)+saxis*math.cos(angle)
    m=Matrix((f*.001,q*.001,up*.001)).transposed().to_4x4()
    m.translation=Vector((x,3.9988*math.cos(a),3.9988*math.sin(a)))
    return m


def clear_addresses():
    matches=defaultdict(list)
    # Site identity is spatial: vertex indices change if other districts are edited.
    for ob in bpy.data.objects:
        if not ob.name.startswith('Surveyed neighbourhood'):continue
        for v in ob.data.vertices:
            x,y,z=v.co
            for sx,ss,name in SITES:
                if abs(x-sx)>.000025:continue
                arc=(math.atan2(z,y)%math.tau)*4
                if abs(arc-ss)<.000025:matches[name].append((ob,v.index))
    if any(len(matches.get(n,()))!=1 for _,_,n in SITES):
        raise ValueError('Expected exactly the two surveyed Liangtan addresses; run after surveyed_blocks.')
    per=defaultdict(list)
    for entries in matches.values():
        for ob,idx in entries:per[ob].append(idx)
    for ob,ids in per.items():
        bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in ids],context='VERTS')
        bm.to_mesh(ob.data);bm.free();ob.data.update()


class Fabric:
    def __init__(self):
        self.v=[];self.faces=[];self.mi=[]
    def box(self,x,y,z,dx,dy,dz,mat,rot=0):
        span=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)*[dx/2,dy/2,dz/2]
        ca,sa=math.cos(rot),math.sin(rot);a=span[:,0].copy();b=span[:,1].copy()
        span[:,0]=a*ca-b*sa+x;span[:,1]=a*sa+b*ca+y;span[:,2]+=z
        i=len(self.v);self.v.extend(span.tolist())
        for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.faces.append(tuple(i+j for j in f));self.mi.append(mat)

    def potplant(self,x,y,z,rx,ry,rz,mat,rnd):
        count=10;shape=[rnd.uniform(.78,1.13) for _ in range(count)]
        phase=rnd.uniform(0,math.tau)
        rings=[]
        for zz,rate,spin in ((-.74,.52,.19),(-.12,1,0),(.52,.85,.17),(.94,.33,.07)):
            ids=[]
            for j in range(count):
                ang=phase+j*math.tau/count+spin;f=rate*shape[j]*rnd.uniform(.92,1.08)
                ids.append(len(self.v));self.v.append((x+rx*f*math.cos(ang),y+ry*f*math.sin(ang),z+rz*(zz+rnd.uniform(-.07,.07))))
            rings.append(ids)
        for a,b in zip(rings,rings[1:]):
            for j in range(count):
                k=(j+1)%count;self.faces.append((a[j],a[k],b[k],b[j]));self.mi.append(mat)
        self.faces.append(tuple(rings[-1]));self.mi.append(mat)

    def fan(self,x,y,z,r,h,mat):
        rings=[]
        for zz,rad in ((z,r*1.06),(z+.12,r),(z+h,r),(z+h+.04,r*.91)):
            ids=[]
            for j in range(20):
                a=j*math.tau/20;ids.append(len(self.v));self.v.append((x+rad*math.cos(a),y+rad*math.sin(a),zz))
            rings.append(ids)
        for a,b in zip(rings,rings[1:]):
            for j in range(20):
                k=(j+1)%20;self.faces.append((a[j],a[k],b[k],b[j]));self.mi.append(mat)
        self.faces.append(tuple(rings[-1]));self.mi.append(6)
        for j in range(-3,4):
            off=j*r*.21
            self.box(x+off,y,z+h+.075,.045,2*math.sqrt((r*.89)**2-off**2),.055,mat)

    def finish(self,name,coll,matrix,mats):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.faces,shade_flat=True)
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.array(self.mi,dtype=np.int32));me.update()
        o=bpy.data.objects.new(name,me);coll.objects.link(o);o.matrix_world=matrix


class Estate:
    def __init__(self,index,coll,matrix,mats,graph):
        self.i=index;self.coll=coll;self.matrix=matrix;self.mats=mats;self.graph=graph
        self.arch=Fabric();self.life=Fabric();self.roof=Fabric();self.mods=[]
        self.r=random.Random(7849+index*909)
    def kit(self,n,x,y,z,phi,sx,sy,sz):
        self.mods.append((MODULES.index(n),(x,y,z),(0,0,phi),(sx,sy,sz)))

    def finish(self):
        for ob,name in ((self.arch,'Stepped wings, inset rooms and open loggias'),(self.life,'Windows, dwelling interiors and gallery rails'),(self.roof,'Roof services, screens and shared terraces')):
            ob.finish(self.coll.name+' / '+name,self.coll,self.matrix,self.mats)
        me=bpy.data.meshes.new(self.coll.name+' / module positions')
        me.from_pydata([v[1] for v in self.mods],[],[])
        for name,kind,idx in [('component','INT',0),('bearing','FLOAT_VECTOR',2),('dimension','FLOAT_VECTOR',3)]:
            attr=me.attributes.new(name,type=kind,domain='POINT')
            attr.data.foreach_set('value' if idx==0 else 'vector',np.array([v[idx] for v in self.mods],dtype='i' if idx==0 else 'f').ravel())
        me.update()
        ob=bpy.data.objects.new(self.coll.name+' / original Poly Haven casements and wall cassettes',me)
        self.coll.objects.link(ob);ob.matrix_world=self.matrix
        n=ob.modifiers.new('Individual surveyed bays',type='NODES');n.node_group=self.graph
        self.coll['Native kit placements']=len(self.mods)

    def elevation(self,x0,y0,length,phi,z,story,floor,side,style):
        n=max(2,round(length/3.12));bay=length/n;ca=math.cos(phi);sa=math.sin(phi)
        def loc(u,v):return x0+u*ca-v*sa,y0+u*sa+v*ca
        def bx(batch,u,v,cz,dx,dy,dz,m):batch.box(*loc(u,v),cz,dx,dy,dz,m,phi)
        def put(name,u,v,zz):
            self.kit(name,*loc(u,v),zz,phi,bay/3,1,story/3)
        # Room fronts are recessed behind the slabs. Balcony intervals follow
        # three or four dwellings, with full-depth party walls between them.
        for j in range(n):
            u=(j+1)*bay;center=u-bay*.5
            active=1<=j<n-1
            loggia=floor>0 and side in (0,3) and active and ((j//3+style)%3!=1)
            inset=.87 if loggia else .12
            variant='centered_double_02' if loggia else ('centered_small_03' if (j+style)%5==1 else 'centered_large_03')
            if floor==0 and j%5==2:
                put('wall_door_centered_small_01',u,inset,z);put('door_centered_small_01',u,inset,z)
            elif floor>0 and j%9==0 and side in (1,3):
                put('wall_standard_standard_01',u,inset,z)
                bx(self.arch,center,inset-.06,z+story*.53,bay*.58,.1,story*.64,7);continue
            else:
                put('wall_window_'+variant,u,inset,z);put('window_'+variant,u,inset,z)
            for edge in (-.5,.5):
                bx(self.arch,center+edge*(bay-.065),.61,z+story*.5,.085,1.78,story-.11,6)
            # Each casement sees a shallow interior with a room wall, side
            # partition and occasional half-drawn curtain instead of a flat emitter.
            shade=self.r.choices((8,9,10,11,12),(.37,.20,.22,.13,.08))[0]
            bx(self.life,center,inset+.86,z+story*.49,bay-.06,.12,story-.12,shade)
            if shade!=8:
                bx(self.life,center+self.r.uniform(-.6,.6),inset+.54,z+story*.59,.10,.58,story*.72,6)
                if self.r.random()<.56:
                    bx(self.life,center-bay*.19,inset+.32,z+story*.55,bay*.25,.06,story*.68,13)
                if self.r.random()<.27:
                    for strip in range(self.r.randint(2,5)):
                        bx(self.life,center,inset+.25,z+story*.73-strip*.097,bay*.6,.053,.069,13)
            if loggia:
                ext=1.42
                bx(self.arch,center,-.39,z+.108,bay,2.17,.215,0)
                if j%3==1:bx(self.arch,u-bay+.095,-.27,z+story*.49,.19,2.47,story-.14,0)
                bx(self.life,center,-ext,z+.57,bay-.02,.078,.73,2 if (j//3+style)%3==0 else 7)
                bx(self.life,center,-ext,z+1.14,bay,.068,.078,4)
                for o in (-.45,.0,.45):
                    bx(self.life,center+o*bay,-ext,z+.87,.045,.06,.50,4)
                if self.r.random()<.28:
                    bx(self.life,center+.42,-.72,z+.40,.91,.34,.49,14)
                    self.life.potplant(*loc(center+.42,-.72),z+.70,.39,.21,.24,15,self.r)
                elif self.r.random()<.14:
                    bx(self.life,center+.4,-.59,z+.56,.38,.42,.073,14)
                    bx(self.life,center+.4,-.41,z+.80,.38,.08,.48,14)
            elif floor>=1 and side in (0,3):
                bx(self.arch,center,inset-.17,z+story*.80,bay*.81,.46,.105,3)
            if floor==0 and j%2==0:
                bx(self.life,center,inset-.28,z+story*.85,.47,.29,.09,16)
        for end in (.08,length-.08):
            bx(self.arch,end,.65,z+story*.5,.19,1.85,story-.07,0)
        bx(self.arch,length*.5,-.009,z+story-.115,length,.32,.23,0)
        if floor==0:
            bx(self.arch,length*.5,-.36,z+.15,length+.12,.81,.30,0)
        if style==0 and side==0 and floor==0:
            # A shelter over the ground-floor common room binds three front doors.
            ln=min(length-1,12.8);u=length*.49
            bx(self.arch,u,-1.76,z+story-.36,ln,3.66,.39,2)
            for p in (u-ln*.415,u+ln*.415):
                bx(self.arch,p,-3.10,z+(story-.55)*.5,.22,.25,story-.55,4)
            bx(self.life,u,-2.96,z+story-.586,ln*.88,.058,.053,16)

    def wing(self,cx,cy,width,depth,z0,floors,style,topstep=0):
        level=z0;a=self.arch
        for floor in range(floors):
            high=4.06 if floor==0 and z0==0 else 3.14
            near=cy-depth/2+(topstep if topstep and floor>=floors-2 else 0)
            far=cy+depth/2
            # Solid service core is set behind all window backings.
            a.box(cx,(near+far)/2,level+high*.5,width-2.7,far-near-2.7,high,6)
            if topstep and floor==floors-2:
                self.roof.box(cx,near-topstep*.52,level+.08,width+.34,topstep+.41,.22,1)
                self.roof.box(cx,near-topstep,level+.66,width+.28,.16,1.19,0)
            for x,y,ln,phi,side in ((cx-width/2,near,width,0.,0),(cx+width/2,near,far-near,math.pi/2,1),
                (cx+width/2,far,width,math.pi,2),(cx-width/2,far,far-near,-math.pi/2,3)):
                self.elevation(x,y,ln,phi,level,high,floor,side,style)
            a.box(cx,(near+far)/2,level+high-.13,width+.25,far-near+.23,.26,1)
            level+=high
        return level

    def plantroom(self,x,y,z,w,d):
        b=self.roof
        b.box(x,y,z+1.48,w,d,2.96,2)
        b.box(x,y,z+3.01,w+.43,d+.47,.16,1)
        for j in range(9):
            b.box(x,y-d*.5-.07,z+.36+j*.26,w-.33,.14,.098,4)
        for j in (-.25,.25):
            b.fan(x+j*w,y+.12,z+3.39,.79,.32,5)
            b.box(x+j*w,y,z+3.23,1.43,1.43,.40,5)
            for side in (-1,1):
                b.box(x+j*w,y+side*1.06,z+2.74,2.35,.2,.41,5)
        b.box(x-w*.16,y+d*.5+.58,z+1.26,3.,1.28,1.03,5)
        for j in range(5):
            b.box(x-w*.16-1.26+j*.61,y+d*.5+.59,z+1.26,.067,1.33,1.09,4)
        for j in (-1,1):
            b.box(x+w*.5+.22,y+j*d*.26,z+.60,.38,.20,1.14,4)

    def screen(self,x,y,z,length,axis,levels):
        for end in (-1,1):self.roof.box(x+end*math.cos(axis)*length/2,y+end*math.sin(axis)*length/2,z+levels*.5,.17,.17,levels,4)
        for k in range(6):
            self.roof.box(x,y,z+.30+levels*(k/7),length,.12,.085,7,axis)

    def garden(self,x,y,z,dx,dy):
        self.roof.box(x,y,z+.26,dx,dy,.52,2)
        for k in range(max(3,int(dx/1.3))):
            px=x-dx*.45+dx*.90*(k+.5)/max(3,int(dx/1.3))
            for n in range(4):
                self.roof.potplant(px+self.r.uniform(-.41,.41),y+self.r.uniform(-.23,.23),z+self.r.uniform(.77,1.08),
                            self.r.uniform(.37,.69),self.r.uniform(.31,.54),self.r.uniform(.35,.58),15,self.r)

    def roof_laundry(self,x,y,z,length):
        roof=self.roof
        roof.box(x,y,z+.19,length+.65,3.3,.37,2)
        roof.box(x,y,z+1.31,length,2.6,2.18,6)
        roof.box(x,y-1.32,z+1.35,length-.18,.08,1.59,9)
        roof.box(x,y,z+2.56,length+.65,3.08,.22,1)
        for p in range(6):
            roof.box(x-length*.5+p*length/5,y-1.38,z+1.38,.09,.19,1.94,5)
        roof.box(x,y-1.41,z+1.60,length,.12,.075,5)
        for p in range(3):
            roof.box(x+.9*p-1.5,y+.5,z+2.90,.16,.19,.61,5)
        roof.box(x,y+2.7,z+.43,length+.2,.48,.36,5)
        for k in range(9):
            roof.box(x-length*.48+k*length*.12,y+2.7,z+.43,.06,.55,.43,4)
        # A drying terrace shares the roof with the mechanical room.
        for py in (-1.7,1.7):
            for px in (-3.2,3.2):roof.box(x+px,y+6.2+py,z+1.28,.12,.12,2.56,4)
        for k in range(12):
            roof.box(x-3.35+k*.61,y+6.2,z+2.6,.16,3.94,.17,3)

    def address(self,word,x,y,z):
        self.life.box(x,y+.11,z+.1,8.1,.22,.86,2)
        cu=bpy.data.curves.new(word,type='FONT');cu.body=word;cu.size=.58
        cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.012;cu.materials.append(self.mats[16])
        o=bpy.data.objects.new(word,cu);self.coll.objects.link(o)
        o.matrix_world=self.matrix@Matrix.Translation((x,y-.032,z+.11))@Matrix.Rotation(math.pi/2,4,'X')

    def build(self):
        if self.i==1:
            # Two compact wings around an open, daylit stair slot. The lower
            # wing gives the arch hangers a clear skyline.
            w=self.wing(-18.4,-.5,23.2,34.8,0,7,1,2.6)
            e=self.wing(9.4,.1,26.2,42.,0,9,0,3.1)
            self.plantroom(11.8,6.9,e,8.3,4.6);self.plantroom(-20.3,7.8,w,6.1,3.5)
            self.garden(7.8,-13.5,e,11.2,1.5);self.garden(-19.,-11.8,w,8.8,1.55)
            self.screen(9.2,12.1,e,20.8,0,1.7)
            self.roof_laundry(-18.65,-2.8,w,6.8)
            self.address('LIANGTAN COURT',8.7,-22.75,3.58)
            self.gangways(-6.75,-3.70,-1.0,6)
        else:
            # The taller north wing stands behind a lower, west-facing terrace.
            front=self.wing(-5.7,-10.6,44.6,16.8,0,5,1,2.1)
            back=self.wing(1.9,12.1,49.8,18.0,0,11,2,2.4)
            self.plantroom(7.1,15.9,back,13.5,4.4)
            self.plantroom(-15.,-8.8,front,5.5,3.0)
            self.garden(-8.8,-13.1,front,10.8,1.35);self.garden(-9.4,8.1,back,12.4,1.40)
            self.screen(2.1,18.6,back,31,0,2.1)
            self.roof_laundry(-14.9,12.,back,8.4)
            self.address('WEST COURT  /  01',-7.7,-20.92,3.55)
            for j in range(3):
                self.roof.box(18.+j*1.12,13.,back+1.65,.26,.27,3.2+(.33 if j==1 else 0),5)
            self.gangways(-10.4,-6.7,.58,4,True)
        # The foundations, covered refuse stores and access ramps stay within
        # the reclaimed footprints, inland of the existing riverside paths.
        self.arch.box(0,0,-.16,61,46,.37,1)
        self.arch.box(-.8,-21.55,.11,31.5,3.4,.21,0)
        for j in range(3):
            self.arch.box(2.8,-22.4-j*.34,.075*(3-j),8.4,.53,.15*(3-j),0)
        self.finish()

    def gangways(self,x0,x1,y,levels,turn=False):
        for j in range(levels):
            z=4.06+j*3.14
            x=(x0+x1)*.5
            self.arch.box(x,y,z+.025,(x1-x0)+.46,5.5,.25,1)
            self.life.box(x,y-2.65,z+.64,x1-x0,.075,1.2,2)
            self.life.box(x,y-2.65,z+1.32,x1-x0,.085,.069,4)
            if not turn:
                self.life.box(x,y+2.65,z+.61,x1-x0,.075,1.16,2)


def build():
    existing=bpy.data.collections.get(NAME)
    if existing:return existing
    library=import_kit();graph=kit_graph(library)
    root=bpy.data.collections.new(NAME)
    bpy.data.collections['ASIA ONE  /  CIVIL HABITAT'].children.link(root)
    mats=[material('river gravel concrete',(.37,.37,.33),.06,.76,.052,1.22),
          material('light zinc slab and roof apron',(.39,.416,.394),.54,.40,.044,.65),
          material('patinated bronze infill',(.136,.185,.16),.51,.42,.040,.86),
          material('anodised champagne sunshade',(.38,.334,.246),.66,.37,.062),
          material('graphite 316 rails',(.107,.13,.133),.66,.36,.048),
          material('galvanized mechanical plant',(.39,.409,.402),.57,.41,.047),
          material('shadowed recessed passage',(.099,.117,.113),.07,.74,.055,.72),
          material('corrugated bronze louvres',(.184,.164,.123),.49,.52,.042),
          material('unlit room',(.058,.075,.079),.16,.47,.15),
          material('cool curtained room',(.24,.31,.33),.02,.72,.65),
          material('occupied room / warm paper',(.82,.49,.241),.03,.7,1.32),
          material('occupied room / parchment',(.72,.64,.47),.03,.75,.94),
          material('occupied living room / keyed light',(.96,.67,.37),.025,.72,1.68),
          material('half-drawn linen',(.39,.32,.223),.01,.91,.29),
          material('timber furniture',(.221,.158,.095),.02,.61,.075,.78),
          material('balcony shrubs',(.111,.167,.087),.01,.81,.071,2.8),
          material('low-level opal luminaire',(.98,.72,.41),0,.36,3.1)]
    for i,(x,s,name) in enumerate(SITES):
        c=bpy.data.collections.new(name);root.children.link(c);c['Survey centre X s km']=(x,s)
        Estate(i,c,foundation(x,s),mats,graph).build()
    clear_addresses()
    root['Credit']='Modular Urban Apartments Facade by James Ray Cock, Poly Haven, CC0. Original assembly, structure, interiors, lighting and roofscape for Asia One.'
    print('RESIDENCE / 2 exact surveyed addresses replaced; native physical-scale Poly Haven modules:',sum(c['Native kit placements'] for c in root.children),flush=True)
    return root
