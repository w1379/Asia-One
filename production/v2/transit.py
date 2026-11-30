"""Express passenger railway. build() dresses and animates the V1 alignments.

The surveyed deck is 14 m wide, 20 m above the local cylinder surface. All
design dimensions within this module are metres. A single final conversion
puts them into the kilometre coordinates used by the habitat project.
"""
import bisect
import math
import random


def build():
    import bpy
    import bmesh
    import numpy as np
    from mathutils import Vector,Matrix
    sc=bpy.context.scene
    root=bpy.data.collections.get('ASIA ONE  /  CIVIL HABITAT')
    if not root:raise RuntimeError('The express railway requires the V1 city.')
    if bpy.data.collections.get('V2 / Express passenger railway'):return
    tau=math.tau;rand=random.Random(8046)
    def coll(name,parent):
        c=bpy.data.collections.new(name);parent.children.link(c);return c
    network=coll('V2 / Express passenger railway',root)
    tracks=coll('01 / Permanent way and civil engineering',network)
    stations=coll('02 / Liangtan and Eastbank stations',network)
    fleet=coll('03 / Passenger rolling stock',network)
    colors=[]
    def material(name,c,metal,rough,light=0):
        m=bpy.data.materials.new('Express / '+name);m.diffuse_color=(*c,1);m.use_nodes=True
        nt=m.node_tree;nt.nodes.clear()
        bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.inputs['Base Color'].default_value=(*c,1)
        bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
        bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=light
        out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(bs.outputs[0],out.inputs[0])
        if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
        colors.append(m);return len(colors)-1
    silver=material('Brushed stainless steel',(.44,.48,.48),.67,.35,.023)
    pearl=material('Carbody pale aluminium',(.53,.55,.515),.56,.34,.028)
    dark=material('Graphite gaskets and shadow gaps',(.035,.048,.051),.34,.46,.022)
    rubber=material('Rubber and articulated bellows',(.032,.033,.030),.08,.69,.018)
    steel=material('Bridge silver weathering steel',(.325,.356,.342),.60,.49,.028)
    teal=material('Transit enamel / deep petroleum',(.061,.184,.187),.46,.35,.04)
    brass=material('Bronze door edges and warm railings',(.408,.276,.145),.53,.40,.035)
    rail=material('Burnished running faces',(.435,.462,.469),.78,.26,.018)
    cement=material('Precast mineral concrete',(.286,.30,.285),.06,.81,.045)
    pave=material('Platform slate',(.246,.264,.256),.07,.72,.045)
    yellow=material('Ceramic tactile paving',(.72,.49,.145),.1,.66,.095)
    glass=material('Windshield / polarising blue grey',(.047,.107,.124),.47,.18,.115)
    cabin=[material('Occupied glazing '+str(i+1),c,.22,.31,e) for i,(c,e) in enumerate([
        ((.64,.454,.235),.97),((.50,.528,.431),.78),((.32,.413,.416),.62),
        ((.30,.263,.182),.63),((.69,.565,.347),.85),((.144,.208,.221),.35)])]
    ivory=material('Passenger information / ivory',(.93,.78,.49),.04,.34,2.3)
    cool=material('Canopy opal panels',(.49,.66,.68),.11,.36,.73)
    warning=material('Red tail lamps',(.92,.043,.012),.06,.28,3.3)
    head=material('Headlamp optics',(.86,.91,.85),.06,.25,5.2)
    timber=material('Oiled beech seating',(.315,.177,.079),.10,.58,.046)
    class Batch:
        def __init__(self):
            self.v=[];self.faces=[];self.mi=[]
        def vertices(self,points):
            k=len(self.v);self.v.extend(tuple(p) for p in points);return k
        def face(self,ids,m):
            self.faces.append(tuple(ids));self.mi.append(m)
        def poly(self,pts,m):
            k=self.vertices(pts);self.face(tuple(k+i for i in range(len(pts))),m)
        def data(self,name):
            me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.faces,shade_flat=True)
            for m in colors:me.materials.append(m)
            me.polygons.foreach_set('material_index',self.mi);me.update();return me
        def object(self,name,c):
            ob=bpy.data.objects.new(name,self.data(name));c.objects.link(ob);return ob
    def rod(batch,P,Q,r,m,n=7):
        P,Q=Vector(P),Vector(Q);D=(Q-P).normalized()
        ref=Vector((0,1,0)) if abs(D.y)<.87 else Vector((0,0,1))
        a=D.cross(ref).normalized();b=D.cross(a).normalized()
        ring=[(math.cos(tau*j/n)*a+math.sin(tau*j/n)*b)*r for j in range(n)]
        k=batch.vertices([P+v for v in ring]+[Q+v for v in ring])
        for j in range(n):
            jj=(j+1)%n;batch.face((k+j,k+jj,k+n+jj,k+n+j),m)
        batch.face(tuple(k+n+j for j in range(n)),m)
    def box(batch,p,x,y,z,L,W,H,m):
        coords=[p(x+dx*L/2,y+dy*W/2,z+dz*H/2) for dz in (-1,1) for dx,dy in
                ((-1,-1),(1,-1),(1,1),(-1,1))]
        q=batch.vertices(coords)
        for face in ((0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)):
            batch.face(tuple(q+j for j in face),m)
    # Exactly the same piecewise-linear centrelines and subdivision endpoints
    # as the V1 express deck. Sampling the original chords avoids even small
    # clearances caused by substituting a different, smoother spline.
    survey=[(.2,16.8,2.25,.32,.7),(.0,20.7,15.6,-.24,1.9),
            (2.1,17.2,20.2,.20,3.1),(13.5,32.1,5.3,.29,2.4),
            (23.5,44.7,19.2,-.32,.7),(29.6,44.9,1.5,.39,3.7)]
    class Guide:
        def __init__(self,spec):
            self.a,self.b,base,slope,phase=spec
            n=math.ceil((self.b-self.a)/.047)
            self.x=[];self.s=[];self.distance=[0.]
            for j in range(n+1):
                x=self.a+(self.b-self.a)*j/n;t=x-self.a
                s=base+slope*t+.43*math.sin(t*.63+phase)+.17*math.sin(t*1.15-phase)
                self.x.append(x);self.s.append(s)
                if j:self.distance.append(self.distance[-1]+1000*math.hypot(x-self.x[-2],.995*(s-self.s[-2])))
        def at_x(self,x):
            j=max(0,min(len(self.x)-2,bisect.bisect_right(self.x,x)-1))
            return self.distance[j]+(self.distance[j+1]-self.distance[j])*(x-self.x[j])/(self.x[j+1]-self.x[j])
        def q(self,d):
            j=max(0,min(len(self.x)-2,bisect.bisect_right(self.distance,d)-1))
            l=self.distance[j+1]-self.distance[j];f=(d-self.distance[j])/l
            dx=self.x[j+1]-self.x[j];ss=self.s[j+1]-self.s[j]
            return self.x[j]+dx*f,self.s[j]+ss*f,1000*dx/l,995*ss/l
        def p(self,d,y,z):
            x,s,tx,ty=self.q(d);x-=ty*y*.001;s+=tx*y*.001/.995
            angle=s*.25;r=4-(20+z)*.001
            return (x,r*math.cos(angle),r*math.sin(angle))
        def basis(self,d,y,z,travel=1):
            # Use the wheelbase chord as the body's physical longitudinal axis.
            forward=(Vector(self.p(d+travel*6.75,y,z))-Vector(self.p(d-travel*6.75,y,z))).normalized()
            p=Vector(self.p(d,y,z));up=Vector((0,-p.y,-p.z)).normalized()
            right=up.cross(forward).normalized();up=forward.cross(right).normalized()
            return Matrix((forward,right,up)).transposed().to_quaternion()
    g=[Guide(v) for v in survey]
    head_height=.34;gauge=1.435;track_offset=2.22
    # Retire the original simple block platform at the two actual upgraded
    # station centres and the concrete piers inside the new clear bridge span.
    old=bpy.data.objects.get('Express tramways / crossing viaducts, station islands and bridges')
    if old:
        me=old.data;v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
        idx=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',idx)
        of=np.empty(len(idx),'i');me.polygons.foreach_get('loop_start',of)
        sz=np.diff(np.append(of,len(me.loops)));vi=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',vi)
        hh=4-np.linalg.norm(v[:,1:],axis=1);delete=np.zeros(len(v),bool)
        for k in np.flatnonzero(sz==4):
            vs=vi[of[k]:of[k]+4];t=int(vs[0])
            if t<4 or list(vs)!=list(range(t,t+4)) or np.ptp(hh[vs])>.000016:continue
            if np.max(abs(v[t-4:t,0]-v[vs,0]))>.00004:continue
            center=v[vs].mean(axis=0);x=center[0]
            s=math.atan2(center[2],center[1])%tau*4
            h0=float(hh[t-4]);h1=float(hh[t])
            if (abs(x-7.839)<.041 and abs(s-14.071)<.028) or (abs(x-6.367)<.041 and abs(s-21.015)<.028):
                if h0>.016 and h1<.025:delete[t-4:t+4]=True
            if 7.572<x<7.792 and abs(s-g[1].q(g[1].at_x(x))[1])<.012 and h0<.002 and .019<h1<.021:
                delete[t-4:t+4]=True
        if np.any(delete):
            bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[bm.verts[int(i)] for i in np.flatnonzero(delete)],context='VERTS')
            bm.to_mesh(me);bm.free();me.update()
    for i,guide in enumerate(g):
        batch=Batch()
        # Railhead surfaces sit within the original 14 m structural deck.
        # Two tracks each retain a real 1,435 mm inner gauge.
        for side in (-1,1):
            for wheel_side in (-1,1):
                yc=side*track_offset+wheel_side*(gauge/2+.034)
                for a,b in zip(guide.distance,guide.distance[1:]):
                    for w,z,mi in ((.132,.105,dark),(.068,head_height,rail)):
                        batch.poly([guide.p(a,yc-w/2,z),guide.p(b,yc-w/2,z),
                                    guide.p(b,yc+w/2,z),guide.p(a,yc+w/2,z)],mi)
                    for sign in (-1,1):
                        yy=yc+sign*.031
                        batch.poly([guide.p(a,yy,.104),guide.p(b,yy,.104),
                                    guide.p(b,yy,head_height),guide.p(a,yy,head_height)],steel)
        batch.object('Express %02d / continuous standard gauge rails'%(i+1),tracks)
    def relative(guide,x):
        origin=guide.at_x(x)
        return lambda u,y,z:guide.p(origin+u,y,z)
    def line(b,p,a,c,r,mi,n=7):
        rod(b,p(*a),p(*c),r*.001,mi,n)
    # Flat-bottom sleepers, clips, rail pads and cable ducts have physical
    # relief at the close photography locations; the other approaches use slab.
    for route,x,start,end in ((1,7.751,-206,205),(2,6.367,-78,79)):
        p=relative(g[route],x);b=Batch()
        for k in range(math.floor(start/.73),math.ceil(end/.73)):
            u=k*.73
            for side in (-1,1):
                y=side*track_offset
                box(b,p,u,y,.09,.252,2.41,.15,cement)
                if k%2==0:
                    for hh in (-1,1):
                        box(b,p,u,y+hh*.75,.188,.205,.24,.045,dark)
        for side in (-1,1):
            for u in range(int(start),int(end)-3,4):
                box(b,p,u+2,side*5.45,.36,3.94,.42,.36,steel)
        b.object('Express / sleepers, pads and cable covers '+str(route),tracks)
    arch=Batch();guide=g[1]
    center=7.683;p=relative(guide,center)
    L=219.;rise=36.5
    def rib(t,side,delta=0):
        # A closed steel box rib with low inward inclination and Nielsen
        # hangers. Peak height is 36.5 m above a 219 m tied span.
        f=4*t*(1-t)
        return ((t-.5)*L,side*(8.48-2.12*f)+delta,1.10+rise*f)
    def boxed_beam(b,p,a,c,wd,depth,mi):
        A,B=Vector(p(*a)),Vector(p(*c));T=(B-A).normalized()
        rad=Vector((0,-A.y,-A.z)).normalized();S=rad.cross(T)
        if S.length<.03:S=T.cross(Vector((1,0,0)))
        S.normalize();U=T.cross(S).normalized()
        verts=[]
        for P in (A,B):
            for w,h in ((-1,-1),(1,-1),(1,1),(-1,1)):
                verts.append(P+S*(w*.0005*wd)+U*(h*.0005*depth))
        i=b.vertices(verts)
        for q in ((0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)):
            b.face(tuple(i+j for j in q),mi)
    for side in (-1,1):
        for j in range(48):
            a=j/48;c=(j+1)/48
            boxed_beam(arch,p,rib(a,side),rib(c,side),1.06,1.32,steel)
            xa=(a-.5)*L;xb=(c-.5)*L
            boxed_beam(arch,p,(xa,side*8.46,-.23),(xb,side*8.46,-.23),.71,2.55,teal)
            boxed_beam(arch,p,(xa,side*8.47,1.04),(xb,side*8.47,1.04),.96,.17,steel)
            if j%3==0:
                box(arch,p,xa,0,-.87,.47,17.12,1.1,steel)
                line(arch,p,(xa,side*8.49,1.03),(xa,side*8.49,2.07),.043,steel)
            line(arch,p,(xa,side*8.49,2.07),(xb,side*8.49,2.07),.04,steel,5)
            if j%5 in (1,2):
                line(arch,p,(xa,side*8.57,.40),(xb,side*8.57,.40),.043,ivory,5)
        for j in range(1,22):
            t=j/22;xd=(t-.5)*L
            for step in (-.043,.043):
                tu=max(.035,min(.965,t+step))
                line(arch,p,(xd,side*8.43,1.12),rib(tu,side),.072,steel,7)
            box(arch,p,xd,side*8.43,1.13,.54,.44,.51,brass)
    for j in range(6,43,4):
        a=j/48;x,y,z=rib(a,1);xx,yy,zz=rib(a,-1)
        boxed_beam(arch,p,(x,-y,z-.28),(x,y,z-.28),.43,.65,steel)
        if j<39:
            a2=(j+4)/48;x2,y2,z2=rib(a2,1)
            line(arch,p,(x,-y,z-.25),(x2,y2,z2-.25),.13,teal,6)
    for side in (-1,1):
        u=side*L*.5
        box(arch,p,u,0,-3.25,4.2,19.8,4.0,cement)
        for yy in (-6.6,6.6):
            boxed_beam(arch,p,(u,yy,-19.5),(u,yy,-4.7),3.2,3.4,cement)
            box(arch,p,u,yy,-1.36,2.1,2.4,.48,dark)
        box(arch,p,u,0,-19.24,8.7,20.5,.96,cement)
    ab=arch.object('Liangtan / Nielsen tied arch, hangers, bearings and caissons',tracks)
    ab['Clear span (m)']=219.;ab['Rise (m)']=36.5;ab['Original route']='V1 Express route 1 / surveyed third reservoir crossing'
    def station(guide,x,name,wet):
        p=relative(guide,x);b=Batch();length=125. if wet else 112.
        for side in (-1,1):
            cy=side*6.35
            for j in range(15):
                u=(j-7)*length/15
                box(b,p,u,cy,.78,length/15+.02,4.85,1.27,cement)
                box(b,p,u,cy,1.44,length/15+.02,4.85,.15,pave)
                box(b,p,u,side*4.18,1.535,length/15-.09,.37,.038,yellow)
                if j%2==1:
                    box(b,p,u,side*4.01,1.31,length/15-.32,.078,.11,ivory)
                # Continuous shallow folded roof with translucent daylight ribs.
                u1=u-length/30;u2=u+length/30
                y1=side*3.58;y2=side*6.79;y3=side*9.07
                b.poly([p(u1,y1,6.46),p(u2,y1,6.46),p(u2,y2,7.58),p(u1,y2,7.58)],pearl)
                b.poly([p(u1,y2,7.58),p(u2,y2,7.58),p(u2,y3,6.96),p(u1,y3,6.96)],glass if j%4==2 else steel)
                if j%2==0:
                    for dd in (-1,1):
                        line(b,p,(u,side*7.17,1.52),(u+dd*2.10,side*6.78,7.48),.158,teal,8)
                    boxed_beam(b,p,(u,y1,6.35),(u,y2,7.44),.205,.33,steel)
                    boxed_beam(b,p,(u,y2,7.44),(u,y3,6.83),.19,.28,steel)
                    box(b,p,u,side*6.23,1.95,2.11,.43,.14,timber)
                    for t in (-.81,.81):box(b,p,u+t,side*6.23,1.72,.070,.35,.40,dark)
                if j in (2,6,10,13):
                    box(b,p,u,side*5.32,5.86,3.84,.17,.62,teal)
                if j in (0,3,6,9,12,14):
                    box(b,p,u,0,-.45,.50,18.25,1.28,steel)
            # Protective glass and steel balustrade facing the lake.
            for j in range(29):
                u=-length*.5+(j+.5)*length/29
                box(b,p,u,side*8.79,2.11,length/29-.11,.055,1.15,glass)
                box(b,p,u+length/58,side*8.80,2.12,.065,.073,1.23,silver)
            box(b,p,0,side*8.8,2.77,length,.12,.07,silver)
        # A covered paid-area crossover is supported independently above both
        # tracks. Lifts and passenger stair flights end at real platform levels.
        u0=21.8 if wet else -18.
        box(b,p,u0,0,7.35,8.0,18.6,.77,steel)
        for xsign in (-1,1):
            ex=u0+xsign*3.87
            box(b,p,ex,0,9.02,.10,18.20,2.63,glass)
            for y in range(-8,9,2):box(b,p,ex,y,9.02,.20,.14,2.66,silver)
        box(b,p,u0,0,10.55,8.53,19.22,.38,pearl)
        for side in (-1,1):
            y=side*8.06
            box(b,p,u0+2.40,y,4.70,2.32,2.02,6.45,glass)
            for sx in (-1,1):
                for sy in (-1,1):
                    box(b,p,u0+2.40+sx*1.12,y+sy*.96,4.70,.145,.145,6.52,silver)
            for k in range(35):
                u=u0-1.16-k*.280
                z=7.72-k*.177
                box(b,p,u,y,z-.098,.31,1.53,.20,cement)
            for sy in (-.78,.78):
                line(b,p,(u0-1.19,y+sy,8.72),(u0-1.19-34*.28,y+sy,8.72-34*.177),.045,silver)
            if wet:
                for z in (-43,0,43):
                    boxed_beam(b,p,(z,y,-19.6),(z,y,-.81),1.12,1.36,cement)
                    box(b,p,z,y,-.76,2.9,2.48,.72,cement)
        return b.object(name+' / platforms, folded canopy, accessible concourse and stairs',stations)
    station(g[1],7.839,'Liangtan reservoir railway station',True)
    station(g[2],6.367,'Eastbank elevated railway station',False)
    # Mesh signs are portable even if the open-source CJK font is unavailable
    # when the completed station is opened on another computer.
    from pathlib import Path
    fontfile=Path(__file__).resolve().parents[2]/'media'/'fonts'/'NotoSansSC-VF.ttf'
    ff=bpy.data.fonts.load(str(fontfile)) if fontfile.is_file() else None
    for route,x,cn,en in ((1,7.839,'两潭站','LIANGTAN'),(2,6.367,'东岸站','EASTBANK')):
        guide=g[route];dd=guide.at_x(x);p=relative(guide,x)
        plen=125 if route==1 else 112
        for idx in (2,6,10):
            u=(idx-7)*plen/15
            for side in (-1,1):
                data=bpy.data.curves.new('Transit wayfinding','FONT')
                if ff:data.font=ff
                data.body=(cn+'  '+en) if ff else en
                data.align_x='CENTER';data.align_y='CENTER';data.size=.000412
                data.resolution_u=3;data.materials.append(colors[ivory])
                ob=bpy.data.objects.new('Transit / '+en,data);stations.objects.link(ob)
                ob.location=p(u,side*5.225,5.86)
                q=guide.basis(dd+u,0,0)
                fw=q@Vector((1,0,0));up=q@Vector((0,0,1));right=fw*side
                ob.rotation_euler=Matrix((right,up,right.cross(up))).transposed().to_quaternion().to_euler()
                out=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                ob2=bpy.data.objects.new('Wayfinding / '+en,out);stations.objects.link(ob2);ob2.matrix_world=ob.matrix_world.copy()
                bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(data)
    if ff and ff.users==0:bpy.data.fonts.remove(ff)
    # Single-link 20 m bodies. Rolling wheelsets are separate objects with
    # physical wheel radii; their rotation follows the integrated travel law.
    def local(x,y,z):return x,y,z
    def cyclinder_y(b,x,y,z,rad,wide,mi,n=18):
        coords=[(x+rad*math.cos(tau*j/n),y+side*wide*.5,z+rad*math.sin(tau*j/n))
                for side in (-1,1) for j in range(n)]
        k=b.vertices(coords)
        for j in range(n):
            jj=(j+1)%n;b.face((k+j,k+n+j,k+n+jj,k+jj),mi)
        b.face(tuple(k+j for j in range(n)),mi);b.face(tuple(k+n+j for j in range(n-1,-1,-1)),mi)
    wheelset=Batch()
    cyclinder_y(wheelset,0,0,0,.078,1.73,dark,12)
    for side in (-1,1):
        cyclinder_y(wheelset,0,side*.761,0,.366,.088,rail,26)
        cyclinder_y(wheelset,0,side*.705,0,.384,.026,dark,26)
        cyclinder_y(wheelset,0,side*.816,0,.237,.023,steel,20)
        cyclinder_y(wheelset,0,side*.836,0,.083,.032,teal,14)
    wheel_mesh=wheelset.data('Standard gauge 732 mm wheels and axle')
    car_meshes={}
    def car(role,scheme):
        key=role,scheme
        if key in car_meshes:return car_meshes[key]
        b=Batch();sign=-1 if role=='tail' else 1
        def p(x,y,z):return (sign*x,sign*y,z)
        cab=role!='middle'
        # Closed lofted body. The cab has a sloping shoulder and rounded
        # windscreens, the ends of intermediate vehicles are gangway faces.
        section=[(-1.14,.73),(-1.33,.85),(-1.405,1.18),(-1.405,2.91),(-1.345,3.30),
                 (-1.17,3.53),(-.82,3.64),(.82,3.64),(1.17,3.53),(1.345,3.30),
                 (1.405,2.91),(1.405,1.18),(1.33,.85),(1.14,.73)]
        rings=[(-9.88,.91,.98),(-9.62,1,1),(7.78,1,1)]
        rings+=([(8.56,.985,.995),(9.28,.92,.96),(9.88,.78,.89),(10.11,.63,.82)] if cab else [(9.62,1,1),(9.88,.91,.98)])
        prev=None
        for xx,scy,scz in rings:
            offset=b.vertices([p(xx,yy*scy,.73+(zz-.73)*scz) for yy,zz in section])
            if prev is None:b.face(tuple(offset+j for j in range(len(section))),dark)
            else:
                for j in range(len(section)):
                    jj=(j+1)%len(section)
                    mi=pearl if j not in (0,12,13) else dark
                    if j in (5,6,7):mi=silver
                    b.face((prev+j,prev+jj,offset+jj,offset+j),mi)
            prev=offset
        b.face(tuple(prev+j for j in range(len(section)-1,-1,-1)),pearl)
        bodycolor=teal if scheme==0 else brass
        for side in (-1,1):
            y=1.414*side
            box(b,p,-.72 if cab else 0,y,1.26,17.6 if cab else 18.8,.033,.13,bodycolor)
            box(b,p,-.72 if cab else 0,y,2.24,17.5 if cab else 18.7,.023,.93,dark)
            # Three passenger entrances, each with paired sliding leaves and
            # individual glass panes. The mullions project from the flank.
            for door in (-6.26,-.31,5.69):
                box(b,p,door,y+side*.026,1.98,1.51,.065,2.18,silver)
                box(b,p,door,y+side*.067,1.97,.037,.035,2.12,dark)
                for sg in (-1,1):
                    box(b,p,door+sg*.352,y+side*.066,2.30,.533,.023,.73,cabin[(1+scheme)%6])
                    box(b,p,door+sg*.412,y+side*.078,1.65,.22,.019,.027,brass)
            bays=(-8.36,-7.49,-4.65,-3.27,-1.94,1.18,2.58,3.93,7.12)
            if not cab:bays=bays+(8.61,)
            for j,x in enumerate(bays):
                ww=.79 if j<2 or j==8 else 1.23
                box(b,p,x,y+side*.024,2.29,ww,.032,.785,cabin[(j+scheme+(0 if role=='middle' else 2))%6])
                box(b,p,x+ww*.20,y+side*.047,2.29,.033,.018,.78,dark)
                if (j+scheme)%3==0:
                    box(b,p,x-ww*.18,y+side*.048,2.11,.17,.014,.31,glass)
                if j%4==2:
                    box(b,p,x,y+side*.050,2.60,ww,.014,.113,cabin[3])
            for j in range(9):
                box(b,p,-8.6+j*1.95,y+side*.017,.993,.84,.015,.018,silver)
            if cab:
                b.poly([p(7.90,side*1.421,2.77),p(9.29,side*1.29,2.66),
                        p(9.58,side*1.18,2.18),p(8.0,side*1.423,2.10)],glass)
                b.poly([p(9.65,side*1.02,2.02),p(10.15,side*.65,2.03),
                        p(9.79,side*.67,2.84),p(9.32,side*1.113,2.86)],glass)
                box(b,p,9.98,side*.747,1.53,.32,.269,.12,head if role=='lead' else warning)
        # Cab display panels and nose optics are geometry, not a post effect.
        if cab:
            b.poly([p(10.115,-.49,2.32),p(10.115,.49,2.32),p(9.89,.48,2.69),p(9.89,-.48,2.69)],glass)
            box(b,p,10.11,0,1.67,.09,.66,.118,dark)
        for xx in (-5.4,3.5):
            box(b,p,xx,0,3.77,2.85,1.47,.24,silver)
            for j in range(11):box(b,p,xx-1.16+j*.233,0,3.903,.100,1.19,.026,dark)
        for xx in (-6.73,6.73):
            box(b,p,xx,0,.560,2.63,1.59,.29,dark)
            for side in (-1,1):
                box(b,p,xx,side*.861,.614,2.46,.155,.19,steel)
        box(b,p,-.8,0,.57,4.02,1.54,.27,dark)
        for xx in ((-9.97,) if cab else (-9.97,9.97)):
            for j in (0,1,2):
                box(b,p,xx+j*.068*(1 if xx>0 else -1),0,2.07,.046,1.52,2.38,rubber)
            direction=1 if xx>0 else -1
            box(b,p,xx+direction*.11,0,.89,.29,.21,.15,steel)
            box(b,p,xx+direction*.21,0,.89,.105,.32,.20,dark)
        me=b.data('M21 / '+role+' / '+str(scheme));car_meshes[key]=me;return me
    # Routes share one physical speed law per consist. Car origins are sampled
    # separately on the surveyed path, so neighbouring cars and gangways turn
    # independently. The bridge-bound train brakes gently as it enters Liangtan.
    trips=[(1,7.484,1,19.3,5,0,True),(1,8.135,-1,16.1,5,1,False),
           (2,6.195,1,15.4,4,1,False),(2,7.90,-1,19.,4,0,False),
           (0,5.47,1,17.5,5,0,False),(0,10.93,-1,20.,4,1,False),
           (1,15.7,1,16.1,4,0,False),(3,20.81,-1,18.,5,1,False),
           (4,33.18,1,19.2,4,0,False),(5,37.16,-1,18.5,4,0,False)]
    fps=sc.render.fps/sc.render.fps_base
    frames=sorted(set(list(range(1,577,12))+[576]))
    wheelactions={}
    for ti,(route,x,startdir,speed,count,scheme,brake) in enumerate(trips):
        guide=g[route];station_d=guide.at_x(x)
        subgroup=coll('E%02d / service %03d'%(route+1,301+ti),fleet)
        def travel(f):
            t=(f-1)/fps
            if not brake or t<=17.6:return speed*t
            u=min(7.2,t-17.6)
            return speed*(17.6+u-u*u/14.4)
        wheelact=None
        for ci in range(count):
            role='lead' if ci==0 else ('tail' if ci==count-1 else 'middle')
            ob=bpy.data.objects.new('E%02d-%03d / %02d %s'%(route+1,301+ti,ci+1,role),car(role,scheme))
            subgroup.objects.link(ob);ob.scale=(.001,.001,.001);ob.rotation_mode='QUATERNION'
            ob['Consist pitch (m)']=20.43;ob['Wheelbase (m)']=13.50
            last=None
            for f in frames:
                d=station_d+startdir*(travel(f)-ci*20.43)
                offset=-startdir*track_offset
                ob.location=guide.p(d,offset,head_height)
                q=guide.basis(d,offset,head_height,startdir)
                if last and q.dot(last)<0:q.negate()
                ob.rotation_quaternion=q;last=q.copy()
                ob.keyframe_insert(data_path='location',frame=f,group='Surveyed running line')
                ob.keyframe_insert(data_path='rotation_quaternion',frame=f,group='Surveyed running line')
            for k,xx in enumerate((-7.76,-5.70,5.70,7.76)):
                wheel=bpy.data.objects.new(ob.name+' / axle '+str(k+1),wheel_mesh)
                subgroup.objects.link(wheel);wheel.parent=ob;wheel.location=(xx,0,.366)
                if wheelact is None:
                    for f in frames:
                        wheel.rotation_euler.y=travel(f)/.366
                        wheel.keyframe_insert(data_path='rotation_euler',index=1,frame=f,group='Rolling contact')
                    wheelact=wheel.animation_data.action
                    slot=wheel.animation_data.action_slot
                else:
                    ad=wheel.animation_data_create();ad.action=wheelact;ad.action_slot=slot
            # Parts remain editable: one topology per role/livery, independently
            # keyframed positions and a shared wheel rotation action per service.
        wheelactions[ti]=wheelact.name
    network['Gauge (mm)']=1435;network['Express routes']=6
    network['Passenger trains']=len(trips);network['Rolling carriages']=sum(t[4] for t in trips)
    network['Photography']='Liangtan at route 2 / X 7.683 km, third reservoir crossing. Train on the arch at frames 260–410.'
    sc.frame_set(sc.frame_current)
    print('TRANSIT built: 6 surveyed routes,',len(trips),'moving services,',
          sum(t[4] for t in trips),'cars, 219 m tied arch and two accessible stations.',flush=True)
