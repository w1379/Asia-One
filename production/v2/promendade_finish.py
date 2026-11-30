"""Finish the occupied Luyin promenade after surface_library and quay_gardens.

The old city furniture is a single batched mesh, so repairs use the surveyed
coordinates in city.py. The camera and the elevator track are left untouched.
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector


NAME='Edition II / Luyin promenade in use'
CENTRE=4.826
TAU=math.tau


def shore(x):
    return -35+12*math.sin((CENTRE+x/1000-4.6)*4.2)


def wrap(x,y,h):
    a=y/4000
    return x,(4000-h)*math.sin(a),4000-(4000-h)*math.cos(a)


def world(x,y,h):
    u,v,w=wrap(x,y,h)
    return Vector((CENTRE+u*.001,v*.001,-4+w*.001))


def meters(p):
    return (p.x-CENTRE)*1000,4000*math.atan2(p.y,-p.z),4000-1000*math.hypot(p.y,p.z)


def paving_material(m):
    nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    if m.get('Promenade hydrology'):return
    p.inputs['Metallic'].default_value=.014
    p.inputs['Specular IOR Level'].default_value=.245;p.inputs['IOR'].default_value=1.44
    if 'Coat Weight' in p.inputs:p.inputs['Coat Weight'].default_value=0.
    base=p.inputs['Roughness'].links
    keep=base[0].from_socket if base else None
    def node(kind,label):
        q=nt.nodes.new(kind);q.label=label
        return q
    def calc(op,a,b=0):
        q=node('ShaderNodeMath',op.lower());q.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(float,int)):q.inputs[i].default_value=v
            elif v is not None:nt.links.new(v,q.inputs[i])
        return q.outputs[0]
    xyz=node('ShaderNodeNewGeometry','Surface position in habitat kilometres')
    sep=node('ShaderNodeSeparateXYZ','Axial and bank coordinates');nt.links.new(xyz.outputs['Position'],sep.inputs[0])
    # The bank wash dries first inland. A soft discontinuous strip along the
    # existing drain retains the last moisture. At most 31% specular roughness
    # change, with the high-frequency information from the actual granite scan.
    line=calc('MULTIPLY',calc('SINE',calc('MULTIPLY',calc('SUBTRACT',sep.outputs['X'],4.6),4.2)),12)
    delta=calc('SUBTRACT',calc('ADD',calc('MULTIPLY',sep.outputs['Y'],1000),38.04),line)
    dist=calc('ABSOLUTE',delta)
    shp=node('ShaderNodeMapRange','Water retained along drainage channel')
    shp.interpolation_type='SMOOTHSTEP';shp.inputs['From Min'].default_value=.16;shp.inputs['From Max'].default_value=2.6
    shp.inputs['To Min'].default_value=1;shp.inputs['To Max'].default_value=0;nt.links.new(dist,shp.inputs['Value'])
    t=node('ShaderNodeTexNoise','Irregular runoff along the quay')
    t.inputs['Scale'].default_value=275.;t.inputs['Detail'].default_value=3.2;nt.links.new(xyz.outputs['Position'],t.inputs[0])
    dry=node('ShaderNodeMapRange','Bush-hammered granite friction')
    dry.inputs['From Min'].default_value=.29;dry.inputs['From Max'].default_value=.70
    dry.inputs['To Min'].default_value=.70;dry.inputs['To Max'].default_value=.89
    if keep:nt.links.new(keep,dry.inputs[0])
    else:dry.inputs[0].default_value=.49
    wet=calc('MULTIPLY',shp.outputs[0],calc('ADD',.086,calc('MULTIPLY',t.outputs['Fac'],.24)))
    nt.links.new(calc('SUBTRACT',dry.outputs[0],wet),p.inputs['Roughness'])
    m['Promenade hydrology']='Dry shared walk; localized wash-water at the surveyed drain.'


def finish_ground():
    materials=[m for m in bpy.data.materials if m.name.startswith('LUYIN 02 / wet-cut promenade granite')]
    for m in materials:paving_material(m)
    old=bpy.data.objects.get('Luyin / contoured reservoir, quay and promenade')
    if old:
        for i,m in enumerate(old.data.materials):
            if m and m.name=='City / Flamed granite / staggered setts':
                local=m.copy();local.name='Promenade / distant granite path'
                old.data.materials[i]=local;paving_material(local)
    return len(materials)


def reset_furniture(surface):
    ob=bpy.data.objects['Luyin / shop windows, handrails, benches and residents'];me=ob.data
    verts=np.empty((len(me.vertices),3),'f');me.vertices.foreach_get('co',verts.ravel())
    x=(verts[:,0].astype('d')-CENTRE)*1000
    y=4000*np.arctan2(verts[:,1].astype('d'),-verts[:,2].astype('d'))
    h=4000-1000*np.hypot(verts[:,1].astype('d'),verts[:,2].astype('d'))
    off=y-(-35.+12*np.sin((CENTRE+x/1000-4.6)*4.2))
    lamp=0;bench=0
    def apply(mask,xx,yy,hh):
        n=int(mask.sum())
        if n:
            a=yy/4000
            verts[mask]=np.column_stack((CENTRE+xx/1000,(4.-hh/1000)*np.sin(a),-(4.-hh/1000)*np.cos(a)))
        return n
    for i in range(30,36):
        xx=(3.88+i*.0323-CENTRE)*1000
        marker=(abs(x-xx)<.48)&(off>-21.64)&(off<-20.02)&(h>5.12)&(h<10.06)
        if marker.any():
            move_x=1.8 if i==30 else .68
            # A shorter full-cutoff lamp on a furniture band shared with the
            # garden seating. Pole and lens move together as one piece.
            xp=x[marker]+move_x
            yp=y[marker]-1.65+(shore(xx+move_x)-shore(xx))
            zp=5.174+(h[marker]-5.20)*(.829 if i==30 else .94)
            lamp+=apply(marker,xp,yp,zp)
        if i%2==0:
            fixed=(abs(x-xx)<1.11)&(off>-19.90)&(off<-19.19)&(h>5.10)&(h<6.04)
            if fixed.any():
                cx=xx+3.80;cy=shore(cx)-22.38;theta=math.radians(39)
                u=x[fixed]-xx;v=y[fixed]-(shore(xx)-19.5)
                xp=cx+np.cos(theta)*u-np.sin(theta)*v
                yp=cy+np.sin(theta)*u+np.cos(theta)*v
                bench+=apply(fixed,xp,yp,h[fixed]+surface.at(cx,cy)-5.15)
    me.vertices.foreach_set('co',verts.ravel());me.update()
    if not lamp or not bench:raise ValueError('Expected original lamps and park benches in Luyin furniture.')
    return lamp,bench


class Surface:
    def __init__(self):
        deps=bpy.context.evaluated_depsgraph_get()
        self.targets=[]
        names=('Luyin 02 / hammered granite courses','Luyin / contoured reservoir',
               'Luyin 02 / promenade tea counters','Garden | terraced public seating')
        for o in bpy.data.objects:
            if o.type=='MESH' and o.name.startswith(names):
                ev=o.evaluated_get(deps);self.targets.append((ev,ev.matrix_world.inverted(),ev.matrix_world))
        self.hits=[]

    def at(self,x,y):
        u=world(x,y,7.0);v=world(x,y,4.85);levels=[]
        for ob,inv,mat in self.targets:
            local=inv@u;down=inv@v-local
            ok,p,normal,_=ob.ray_cast(local,down.normalized(),distance=down.length)
            if ok:
                level=meters(mat@p)[2]
                if 4.9<level<5.28:levels.append(level)
        if not levels:raise ValueError('No public walkable surface at '+str((x,y)))
        self.hits.append((x,y,max(levels)))
        return max(levels)


class Mesh:
    def __init__(self):self.v=[];self.f=[];self.mi=[];self.smooth=[]
    def points(self,p):
        k=len(self.v);self.v.extend(tuple(q) for q in p);return k
    def face(self,idx,m,sm=False):
        self.f.append(tuple(idx));self.mi.append(m);self.smooth.append(sm)
    def box(self,x,y,z,dx,dy,dz,m,angle=0):
        cs,sn=math.cos(angle),math.sin(angle)
        pts=[]
        for zz in (-.5,.5):
            for xx,yy in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)):
                px,py=xx*dx,yy*dy
                pts.append((x+px*cs-py*sn,y+px*sn+py*cs,z+zz*dz))
        k=self.points(pts)
        for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face([k+i for i in f],m)
    def loft(self,rings,m,sm=True):
        offs=[self.points(p) for p in rings];n=len(rings[0])
        for a,b in zip(offs,offs[1:]):
            for j in range(n):
                k=(j+1)%n;self.face((a+j,a+k,b+k,b+j),m,sm)
        self.face(reversed([offs[0]+j for j in range(n)]),m);self.face([offs[-1]+j for j in range(n)],m)
    def rod(self,p,q,r,m,rt=None,n=10):
        a,b=Vector(p),Vector(q);d=(b-a).normalized()
        u=d.cross(Vector((0,0,1)))
        if u.length<.06:u=d.cross(Vector((0,1,0)))
        u.normalize();v=d.cross(u);cs=[u*math.cos(TAU*i/n)+v*math.sin(TAU*i/n) for i in range(n)]
        self.loft([[a+k*r for k in cs],[b+k*(r if rt is None else rt) for k in cs]],m)
    def elliptical(self,rows,m,n=14):
        self.loft([[(x+rx*math.cos(TAU*i/n),y+ry*math.sin(TAU*i/n),z) for i in range(n)]
                   for x,y,z,rx,ry in rows],m)
    def place(self,other,x,y,z,heading,scale=1.):
        c,s=math.cos(heading),math.sin(heading);base=len(self.v)
        for xx,yy,hh in other.v:
            self.v.append(wrap(x+scale*(xx*c-yy*s),y+scale*(xx*s+yy*c),z+hh*scale))
        self.f.extend(tuple(k+base for k in f) for f in other.f);self.mi.extend(other.mi);self.smooth.extend(other.smooth)
    def finish(self,name,group,datum,mats):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f,shade_flat=True)
        for m in mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',np.asarray(self.mi,np.int32))
        mesh.polygons.foreach_set('use_smooth',np.asarray(self.smooth,np.bool_));mesh.update()
        o=bpy.data.objects.new(name,mesh);group.objects.link(o);o.parent=datum;return o


def fabric(name,rgb,rough,metal=0,emit=.035):
    m=bpy.data.materials.new('Promenade / '+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    p.inputs['Emission Color'].default_value=(*rgb,1);p.inputs['Emission Strength'].default_value=emit
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    return m


def person(coat,pose='still',child=False,cap=False,bag=False):
    b=Mesh();pants=5 if coat in (0,4) else 6
    # Variations in hip, shoulder, head and arm axes keep each silhouette
    # legible even when a resident occupies fewer than twenty screen pixels.
    wide=.93 if child else 1
    lean=.07 if pose in ('stroller','crates') else 0
    ax=.09 if pose=='ferry' else 0
    b.elliptical([(0,0,.78,.14,.171*wide),(0,0,.90,.153,.189*wide),(.02,0,1.09,.127,.17*wide),
                  (.03+lean*.5,0,1.26,.14,.199*wide),(.044+lean,0,1.37,.113,.20*wide),
                  (.04+lean,0,1.42,.084,.11*wide)],coat)
    if coat in (0,3):
        b.elliptical([(.015,0,.66,.158,.216*wide),(.016,0,.75,.15,.179*wide),(.019,0,1.035,.12,.160*wide)],coat)
    b.elliptical([(.041+lean,0,1.40,.056,.059),(.049+lean,0,1.51,.062,.06)],7)
    b.elliptical([(.067+lean,-.009,1.475,.033,.048),(.065+lean,0,1.519,.076,.081),
                  (.065+lean,0,1.579,.092,.085),(.06+lean,ax*.05,1.663,.093,.081),
                  (.05+lean,.009,1.707,.047,.052)],7,16)
    b.elliptical([(.002+lean,.006,1.581,.077,.085),(.037+lean,.009,1.644,.106,.096),
                  (.046+lean,.006,1.705,.088,.075),(.044+lean,.005,1.729,.043,.045)],8)
    if cap:
        b.elliptical([(.043+lean,.004,1.653,.099,.099),(.046+lean,.005,1.706,.098,.096),
                      (.052+lean,.006,1.747,.055,.058)],9)
        b.box(.126+lean,0,1.675,.135,.142,.02,9)
    for side in (-1,1):
        step=.055*side+(.068 if pose in ('stroller','crates') else 0)
        knee=(step+.036,side*.099,.435);hip=(0,side*.086,.844);ankle=(step-.027,side*.105,.09)
        b.rod(hip,knee,.094,pants,.066);b.rod(knee,ankle,.064,pants,.047)
        b.elliptical([(step+.03,.102*side,.012,.113,.05),(step+.039,.102*side,.048,.118,.057),
                      (step+.014,.102*side,.095,.085,.058)],10,12)
        shoulder=(.038+lean,side*.17*wide,1.332)
        if pose=='ferry' and side==1:
            elbow=(.21+lean,.245,1.268);hand=(.47+lean,.34,1.405)
        elif pose=='hand' and side==1:
            elbow=(.019,.256,1.087);hand=(.089,.414,.843)
        elif pose=='hold' and side==-1:
            elbow=(.09,-.27,1.15);hand=(.18,-.39,1.25)
        elif pose=='stroller':
            elbow=(.123+lean,side*.232,1.086);hand=(.41+lean,side*.215,1.00)
        elif pose=='crates':
            elbow=(.124+lean,side*.248,1.066);hand=(.31+lean,side*.209,1.02)
        else:
            elbow=(-.019+lean,.218*side,1.085);hand=(.051+lean,side*.223,.868)
        b.rod(shoulder,elbow,.084*wide,coat,.065*wide);b.rod(elbow,hand,.067*wide,coat,.043)
        b.elliptical([(hand[0],hand[1],hand[2]-.047,.03,.029),(hand[0]+.006,hand[1],hand[2]+.018,.043,.034),
                      (hand[0],hand[1],hand[2]+.064,.030,.029)],7,10)
    if bag:
        b.rod((-.07,-.172,1.36),(.02,.193,.96),.017,11,n=6)
        b.box(.008,.225,.94,.20,.094,.25,11,-.12)
    return b


def wheel(b,x,y,z,r,width):
    b.rod((x,y-width/2,z),(x,y+width/2,z),r,10,n=24)
    for side in (-1,1):
        yy=y+side*(width*.5+.004)
        b.rod((x,yy,z),(x,yy+side*.009,z),r*.66,13,n=16)
        b.rod((x,yy+side*.009,z),(x,yy+side*.024,z),r*.22,12,n=14)


def stroller():
    b=Mesh()
    for xx,r in ((-.20,.115),(.47,.090)):
        for ss in (-1,1):wheel(b,xx,.245*ss,r,r,.052)
    for sign in (-1,1):
        y=sign*.22
        b.rod((.47,y,.108),(-.31,y,1.002),.019,12)
        b.rod((-.20,y,.128),(.31,y,.69),.016,13)
        b.rod((-.31,y,1.002),(-.40,y,.995),.023,10)
        b.rod((-.092,y,.478),(.318,y,.685),.011,13)
    b.rod((-.40,-.222,.995),(-.40,.222,.995),.023,10,n=14)
    b.box(.065,0,.467,.50,.41,.056,1);b.box(-.12,0,.56,.082,.39,.242,1)
    b.elliptical([(.028,0,.685,.012,.189),(-.012,0,.761,.11,.226),(-.052,0,.805,.121,.235),
                  (-.094,0,.83,.10,.16)],1)
    return b


def cart():
    b=Mesh()
    for xx in (-.89,.84):
        for side in (-1,1):wheel(b,xx,.48*side,.215,.215,.13)
    b.box(0,0,.35,2.60,.96,.23,12)
    b.box(-.10,0,.52,2.58,1.04,.18,14)
    b.box(-.60,0,.63,1.32,1.05,.08,13)
    for sign in (-1,1):
        b.box(-.60,.503*sign,.827,1.49,.071,.39,14)
        for x in (-1.14,-.72,-.31):
            b.box(x,.545*sign,.829,.049,.03,.36,13)
        b.box(.98,.492*sign,.64,.34,.056,.13,16)
        b.rod((.072,.408*sign,.65),(.08,.410*sign,1.77),.032,12)
        b.rod((1.15,.416*sign,.83),(.92,.406*sign,1.77),.028,12)
    b.box(-1.32,0,.814,.065,1.01,.37,14)
    b.box(.81,0,.72,.91,.9,.37,14)
    b.box(.36,0,.794,.48,.78,.16,10);b.box(.145,0,.979,.09,.77,.37,10)
    b.box(.51,0,1.80,1.33,1.11,.09,15)
    b.box(1.245,0,.584,.11,1.02,.121,10)
    for sign in (-1,1):b.box(1.228,.331*sign,.76,.04,.20,.080,17)
    for x,y,h in ((-.96,.16,.34),(-.40,-.13,.28),(-.85,-.15,.29)):
        b.box(x,y,.71+h*.5,.47,.40,h,11)
        for side in (-1,1):
            b.box(x,y+side*.205,.71+h*.54,.43,.025,.041,13)
    b.rod((.75,.13,.90),(.63,.12,1.14),.023,12)
    b.rod((.63,-.01,1.14),(.63,.27,1.14),.019,10)
    return b


def repair_bike(group,datum,mats,surface):
    bike=bpy.data.objects['Promenade / step-through bicycle, basket and hoop']
    # The new inlaid granite lies ~24 mm above the preceding surface. Probe
    # both tyre contact patches and raise the fully modelled bicycle + stand.
    cx,cy,oldh=meters(bike.matrix_world.translation);yaw=1.18
    heights=[surface.at(cx+t*math.cos(yaw),cy+t*math.sin(yaw)) for t in (-.55,.55)]
    target=sum(heights)*.5
    # The two wheels are ~1.1 m apart. Orient the bicycle to the actual tangent
    # plane and remove the finite clearance below the edge of the rubber tyre.
    def contact(t,h):return world(cx+t*math.cos(yaw),cy+t*math.sin(yaw),h)
    fore=(contact(.55,heights[1])-contact(-.55,heights[0])).normalized()
    up=(world(cx,cy,target+.4)-world(cx,cy,target)).normalized()
    side=up.cross(fore).normalized();fwd=side.cross(up).normalized()
    rotation=Matrix((fwd,side,fwd.cross(side))).transposed()@Matrix.Rotation(-yaw,3,'Z')
    tire=next(i for i,m in enumerate(bike.data.materials) if m and 'tire and grips' in m.name)
    indices={k for f in bike.data.polygons if f.material_index==tire for k in f.vertices}
    bottom=min(bike.data.vertices[k].co.z for k in indices)
    new_world=rotation.to_4x4()@Matrix.Scale(.001,4);new_world.translation=world(cx,cy,target-bottom)
    bike.matrix_world=new_world
    b=Mesh();master=Mesh()
    # Recessed stainless base plates and a cable lock complete the existing hoop.
    for u in (-.71,-.08):
        master.box(u,.154,.005,.112,.096,.017,13)
        for xx,yy in ((-.033,-.027),(.033,.027)):
            master.rod((u+xx,.154+yy,.01),(u+xx,.154+yy,.024),.011,12,n=6)
    route=[(-.49,.113,.41),(-.41,.153,.62),(-.25,.174,.69),(-.16,.125,.66),
           (-.22,.015,.57),(-.40,-.012,.44),(-.49,.113,.41)]
    for p,q in zip(route,route[1:]):master.rod(p,q,.009,10,n=8)
    master.box(-.49,.111,.43,.059,.032,.054,12)
    b.place(master,cx,cy,target+.002,yaw)
    b.finish('Ferry / grounded cycle hoop, anchor plates and locking cable',group,datum,mats)


def open_threshold(group,datum,mats,surface):
    # The V1 concrete coping is a continuous 2 m strip at 5.40 m elevation.
    # Two local cuts allow the lower V2 boarding ramp to reach the promenade.
    quay=bpy.data.objects['Luyin / contoured reservoir, quay and promenade']
    me=quay.data
    stone=next(i for i,m in enumerate(me.materials) if m and m.name=='City / Structural pier silver')
    bm=bmesh.new();bm.from_mesh(me)
    def target(f):
        if f.material_index!=stone:return False
        x,y,h=meters(f.calc_center_median())
        return 0<x<52 and abs(y-shore(x)+1)<.38 and abs(h-5.4)<.22
    a,b=20.39,27.19
    for x in (a,b):
        fs=[f for f in bm.faces if target(f)]
        geom=set(fs)
        for f in fs:geom.update(f.edges);geom.update(f.verts)
        bmesh.ops.bisect_plane(bm,geom=list(geom),plane_co=(CENTRE+x/1000,0,0),
                              plane_no=(1,0,0),dist=1e-8)
    sl=[f for f in bm.faces if target(f) and a<meters(f.calc_center_median())[0]<b]
    if not sl:bm.free();raise ValueError('Original coping section not found at ferry boarding gap')
    bmesh.ops.delete(bm,geom=sl,context='FACES');bm.to_mesh(me);bm.free();me.update()
    # The first and last survey bays have a 2.27 m module. Draw their ends
    # back onto the actual ramp side rails and terminate the top rail cleanly.
    rail=next(o for o in bpy.data.objects if o.name.startswith('Luyin 02 / reservoir parapet'))
    m=rail.data;v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel())
    xx,yy,hh=v[:,0].copy(),4000*np.arctan2(v[:,1].astype(float),4000-v[:,2].astype(float)),4000-np.hypot(v[:,1].astype(float),4000-v[:,2].astype(float))
    for end,target_x in ((21.02,20.45),(27.83,27.14)):
        mask=np.abs(xx-end)<.114
        if not np.any(mask):raise ValueError('Expected measured railing terminal')
        shift=target_x-end;tx=xx[mask]+shift;ty=yy[mask]+shore(target_x)-shore(end)
        v[mask]=np.array([wrap(x,y,z) for x,y,z in zip(tx,ty,hh[mask])])
    m.vertices.foreach_set('co',v.ravel());m.update()

    curb=Mesh();x=24.;y=shore(x)
    for xx in (20.45,):
        path_y=shore(xx)-1.24
        pin=Mesh();pin.box(0,0,.021,.21,.20,.042,13);pin.rod((0,0,.025),(0,0,1.181),.041,12,n=12)
        curb.place(pin,xx,path_y,5.396,0)
    for xx in (20.45,27.14):
        pin=Mesh();dy=y-shore(xx)
        pin.rod((0,0,1.179),(0,dy+.235,1.115),.043,13,n=12)
        pin.rod((0,dy+.235,1.115),(0,dy+.49,.984),.041,13,n=12)
        curb.place(pin,xx,shore(xx)-1.24,5.396,0)
    # Transition plate rises approximately 0.116 m in 1.8 m. Its lower lip
    # bears on surveyed granite; the upper edge overlaps the first ramp tread.
    y0=y-3.11;y1=y-1.29
    h0=surface.at(x,y0)+.004;h1=5.296
    def height(yy):return h0+(h1-h0)*(yy-y0)/(y1-y0)
    for j in range(4):
        x0=20.52+j*1.63;x1=x0+1.625
        k=curb.points([wrap(xx,yy,height(yy)) for xx,yy in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))])
        curb.face((k,k+1,k+2,k+3),13)
        for n in range(8):
            gy=y0+.16+n*.208
            k=curb.points([wrap(xx,yy,height(yy)+.0022) for xx,yy in ((x0+.04,gy),(x1-.04,gy),(x1-.04,gy+.019),(x0+.04,gy+.019))])
            curb.face((k,k+1,k+2,k+3),10)
    curb.finish('Ferry / threshold bridge plates and returned gangway rail',group,datum,mats)


def build():
    if bpy.data.collections.get(NAME):return bpy.data.collections[NAME]
    root=bpy.data.collections.new(NAME);parent=bpy.data.collections['V2 / Luyin public waterfront'];parent.children.link(root)
    datum=bpy.data.objects['Waterfront / metric survey datum']
    mats=[fabric('plum waterproof',(.28,.092,.094),.78),fabric('deep teal canvas',(.062,.144,.153),.81),
          fabric('ochre cotton',(.48,.287,.118),.83),fabric('stone cardigan',(.50,.452,.353),.89),
          fabric('worn indigo jacket',(.13,.192,.26),.84),fabric('charcoal trousers',(.075,.083,.084),.82),
          fabric('stone washed denim',(.096,.14,.171),.81),fabric('skin in dusk',(.53,.325,.225),.67),
          fabric('dark brown hair',(.064,.041,.032),.72),fabric('saffron cap',(.64,.374,.158),.73),
          fabric('rubber, shoes and tyres',(.045,.046,.043),.76),fabric('waxed work bag and wood',(.31,.23,.15),.73),
          fabric('graphite tubular steel',(.085,.11,.113),.36,.56),fabric('steel fittings',(.44,.47,.46),.41,.60),
          fabric('milk green utility enamel',(.22,.38,.323),.44,.37),fabric('service cart silver roof',(.52,.54,.50),.46,.40),
          fabric('small amber reflector',(.78,.31,.075),.34,.11,.16),fabric('opal front lamps',(.83,.77,.56),.36,.12,.25)]
    surface=Surface()
    patches=finish_ground();moved_lamps,moved_benches=reset_furniture(surface)
    def place(field,asset,x,y,a,scale=1):
        field.place(asset,x,y,surface.at(x,y)+.002,a,scale)
    # A ferry-bound household waits inland of the gate, leaving the tactile
    # strip and the route from the accessible ramp to the landing clear.
    family=Mesh();x=25.4;y=shore(x)-7.0
    place(family,person(0,'hand'),x,y,.35,.98)
    handx=x+.98*(.089*math.cos(.35)-.414*math.sin(.35))
    handy=y+.98*(.089*math.sin(.35)+.414*math.cos(.35))
    childx=handx-.67*(.18*math.cos(.88)+.39*math.sin(.88))
    childy=handy-.67*(.18*math.sin(.88)-.39*math.cos(.88))
    place(family,person(2,'hold',child=True,cap=True),childx,childy,.88,.67)
    back_x,back_y=x+1.31,y-.74
    place(family,person(1,'stroller',bag=True),back_x,back_y,1.45,1.01)
    place(family,stroller(),back_x+.885*math.cos(1.45),back_y+.885*math.sin(1.45),1.45)
    family.finish('Ferry / waiting household and a folded sun hood',root,datum,mats)
    # A separate group uses the waterside edge well beyond the near landing.
    rail=Mesh();x=61.;y=shore(x)-3.11
    place(rail,person(3,'ferry',bag=True),x,y,1.12,.98)
    place(rail,person(4,'still'),x-.87,y-.16,.99,1.025)
    place(rail,person(0,'hold',child=True),x+.47,y+.32,1.30,.65)
    rail.finish('Ferry / family watching the boat from the quay',root,datum,mats)
    # A small electric delivery cart stands on the tea counter's access apron.
    # Its hood faces the counter; it stays off the carriage-free through route.
    service=Mesh()
    place(service,cart(),50.95,-51.33,-1.08)
    place(service,person(2,'crates',cap=True),51.21,-49.72,-1.71,1.04)
    case=Mesh();case.box(.32,0,1.005,.46,.445,.27,11)
    case.box(.32,-.227,1.014,.40,.014,.067,13)
    place(service,case,51.21,-49.72,-1.71,1.04)
    service.finish('Tea counter / stationary utility cart and provision delivery',root,datum,mats)
    counter=Mesh()
    place(counter,person(3,bag=True),58.01,-55.62,-1.49,.99)
    place(counter,person(1,cap=True),58.36,-59.01,1.39,1.02)
    counter.finish('Tea counter / neighbour and stall keeper',root,datum,mats)
    repair_bike(root,datum,mats,surface)
    open_threshold(root,datum,mats,surface)
    root['Surface supports sampled']=len(surface.hits)
    root['Lamps and benches, transformed vertices']=(moved_lamps,moved_benches)
    root['Sun clearance']='Lamp 30: compacted mast, garden edge; other near lights share the same alignment.'
    print('PROMENADE:',patches,'granites;',moved_lamps,'lamp vertices;',moved_benches,'bench vertices;',len(surface.hits),'surface contacts.',flush=True)
    return root
