"""Street-level electric saloons and estate, fitted to the district road surfaces."""
import math

import bpy
from mathutils import Euler, Matrix, Vector

from market_quarter import crossing_street
from market_quarter.common import Batch, collection, frame, material


AXLE = 1.32
TRACK = .798
RADIUS = .315


def materials():
    p = {}
    for name,color,rough,metal in (
        ('rubber',(.024,.028,.027),.75,.0), ('tread',(.037,.043,.042),.68,.02),
        ('seal',(.023,.032,.033),.45,.13), ('alloy',(.46,.49,.48),.26,.79),
        ('satin',(.20,.244,.24),.36,.63), ('brake',(.108,.126,.124),.53,.55),
        ('seat',(.082,.117,.113),.77,.01), ('dash',(.044,.061,.063),.70,.03),
        ('amber',(.52,.221,.051),.34,.16)):
        p[name]=material('motor / '+name,color,rough,metal)
    paints=('ivory','pale silver','blue grey','warm ochre','leaf','oxide red')
    p['paints']=[bpy.data.materials['Streets / Vehicle enamel '+n] for n in paints]
    p['panel']=p['paints'][0]
    p['head']=bpy.data.materials['Streets / Road headlamp']
    p['tail']=bpy.data.materials['Streets / Rear lens']
    glass=material('motor / solar control glazing',(.10,.18,.193),.093,.39)
    nt=glass.node_tree
    if not nt.nodes.get('Laminated automotive sheet'):
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        trans=nt.nodes.new('ShaderNodeBsdfTransparent')
        trans.inputs['Color'].default_value=(.75,.84,.83,1)
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.name='Laminated automotive sheet'
        mix.inputs[0].default_value=.54
        nt.links.new(bs.outputs[0],mix.inputs[1])
        nt.links.new(trans.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])
    p['glass']=glass
    return p


def sample(points,x):
    for (a,lo),(b,hi) in zip(points,points[1:]):
        if x<=b:
            t=max(0,min(1,(x-a)/(b-a)))
            return lo+(hi-lo)*t
    return points[-1][1]


def strip_mesh(batch,rings,materials,smooth,ends=None,reverse=False):
    """Indexed rings retain continuous vertex normals across curved panels."""
    width=len(rings[0])
    start=len(batch.vertices)
    batch.vertices.extend(point for ring in rings for point in ring)
    for j in range(len(rings)-1):
        for k in range(width):
            n=(k+1)%width
            tag=materials(j,k)
            idx=batch.slots.setdefault(tag,len(batch.slots))
            smooth.append(len(batch.faces))
            face=tuple(start+v for v in (j*width+k,j*width+n,(j+1)*width+n,(j+1)*width+k))
            batch.faces.append(face[::-1] if reverse else face)
            batch.indices.append(idx)
    if ends:
        for j,indices in ((0,reversed(range(width))),(len(rings)-1,range(width))):
            face=tuple(start+j*width+k for k in indices)
            batch.faces.append(face[::-1] if reverse else face)
            batch.indices.append(batch.slots.setdefault(ends,len(batch.slots)))


def ellipsoid(b,center,radii,mat,smooth):
    cx,cy,cz=center
    rx,ry,rz=radii
    rings=[]
    for j in range(9):
        lat=-math.pi/2+.003+j*(math.pi-.006)/8
        rings.append([(cx+rx*math.cos(lat)*math.cos(k*math.tau/20),
                       cy+ry*math.cos(lat)*math.sin(k*math.tau/20),cz+rz*math.sin(lat))
                      for k in range(20)])
    strip_mesh(b,rings,lambda j,k:mat,smooth,mat)


def outline(b,pts,r,mat):
    for a,end in zip(pts,pts[1:]):
        b.beam(a,end,r,mat,8)


def wheel(p):
    b=Batch()
    smooth=[]
    # Radial carcass, sidewall bead and inboard/outboard shoulders. Local +Y
    # is the outward face, mirrored by a half-turn for the other side.
    rings=[]
    for y,r in ((-.102,.202),(-.105,.25),(-.102,.283),(-.083,.307),
                (-.060,RADIUS),(.049,RADIUS),(.078,.308),(.099,.286),
                (.109,.264),(.103,.222),(.094,.194)):
        rings.append([(r*math.sin(k*math.tau/48),y,r*math.cos(k*math.tau/48)) for k in range(48)])
    strip_mesh(b,rings,lambda j,k:p['tread'] if j in (3,4,5) else p['rubber'],smooth)
    for radius,depth,mat in ((.201,.089,'alloy'),(.174,.092,'brake')):
        b.beam((0,depth-.022,0),(0,depth,0),radius,p[mat],48)
    # Machined outer lip, five swept spokes, exposed lug nuts and centre cap.
    for k in range(48):
        a,bb=math.tau*k/48,math.tau*(k+1)/48
        b.face([(r*math.sin(t),.112,r*math.cos(t)) for r,t in
                ((.176,a),(.198,a),(.198,bb),(.176,bb))],p['alloy'])
    for k in range(5):
        a=k*math.tau/5
        profile=[(.046,a-.28),(.180,a-.05),(.187,a+.11),(.166,a+.16),(.050,a+.22)]
        b.solid([(r*math.sin(t),y,r*math.cos(t)) for y in (.104,.122) for r,t in profile],
                ((0,1,2,3,4),(5,6,7,8,9),(0,1,6,5),(1,2,7,6),
                 (2,3,8,7),(3,4,9,8),(4,0,5,9)),p['alloy'])
        px,pz=.044*math.sin(a),.044*math.cos(a)
        b.beam((px,.121,pz),(px,.131,pz),.009,p['satin'],6)
    b.beam((0,.115,0),(0,.132,0),.030,p['alloy'],24)
    return mesh_data(b,'Market wheel / 630 mm and five-spoke rim',smooth)


def mesh_data(b,name,smooth):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(b.vertices,[],b.faces)
    for m in b.slots:
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',b.indices)
    for i in smooth:
        mesh.polygons[i].use_smooth=True
    mesh.update()
    return mesh


def car(kind,p):
    estate=kind=='estate'
    half=2.34 if estate else 2.20
    b=Batch();smooth=[]
    def width(x):
        return sample(((-1,.635),(-.96,.743),(-.82,.854),(-.62,.883),
                       (0,.881),(.60,.884),(.82,.838),(.97,.732),(1,.645)),x/half)
    def belt(x):
        return sample(((-1,.747),(-.9,.832),(-.73,.918),(0,.938),
                       (.55,.915),(.85,.842),(.966,.754),(1,.709)),x/half)
    xvals=[half*(-1+2*i/28) for i in range(29)]
    for axle in (-AXLE,AXLE):
        xvals.extend(axle+.365*math.cos(j*math.pi/16) for j in range(17))
    rings=[]
    for x in sorted(set(round(x,6) for x in xvals)):
        d=min(abs(x-AXLE),abs(x+AXLE))
        low=.316+math.sqrt(max(0,.365**2-d*d)) if d<.365 else .316
        w,h=width(x),belt(x)
        # The sheet metal terminates above the wheel. There is a physical
        # wheel opening with a returned lip, not a wheel painted on a closed box.
        side=[(w*.73,low-.036),(w*.934,low-.021),(w*.980,low+.006),
              (w,low+.054),(w,(low+h)*.51+.023),(w-.011,h-.079),
              (w-.044,h-.026),(w-.10,h+.014),(w*.52,h+.052)]
        outline_pts=[(-y,z) for y,z in reversed(side)]+side
        rings.append([(x,y,z) for y,z in outline_pts])
    strip_mesh(b,rings,lambda j,k:p['panel'],smooth,p['panel'])
    b.box((0,0,.297),(half*1.70,1.17,.105),p['seal'])
    for sign in (-1,1):
        for axle in (-AXLE,AXLE):
            pts=[]
            for i in range(29):
                a=i*math.pi/28
                x=axle+.366*math.cos(a); z=.314+.366*math.sin(a)
                pts.append((x,sign*(width(x)*.977+.004),z+.011))
            outline(b,pts,.016,p['seal'])
    # The estate has an extended roof and a steep tailgate. The saloon has a
    # longer rear deck and a sloping backlight. Both seat four occupants.
    body=((-1.96,.955,.784),(-1.79,1.16,.760),(-1.58,1.405,.708),(-1.38,1.463,.682),
          (-.78,1.486,.681),(-.06,1.491,.678),(.40,1.466,.679),(.56,1.427,.68),
          (.81,1.314,.710),(1.08,1.146,.747),(1.39,.974,.782)) if estate else (
          (-1.62,.959,.771),(-1.39,1.080,.761),(-1.10,1.280,.724),(-.85,1.393,.685),
          (-.59,1.432,.671),(-.04,1.451,.668),(.37,1.432,.672),(.53,1.396,.683),
          (.79,1.292,.710),(1.05,1.139,.752),(1.37,.973,.783))
    top=[(x,z) for x,z,_ in body]; roofw=[(x,w) for x,_,w in body]
    def sidepoint(x,t,sign):
        h=belt(x)+.014
        z=sample(top,x)
        w=sample(roofw,x); lower=min(width(x)-.041,.831)
        return Vector((x,sign*(lower*(1-t)+w*t),h*(1-t)+(z-.023)*t))
    canopy=[]
    for x,z,w in body:
        base=sidepoint(x,0,1)
        canopy.append([(x,-base.y,base.z),(x,-w,z-.023),(x,-w+.052,z+.005),
                       (x,-w*.62,z+.037),(x,0,z+.050),(x,w*.62,z+.037),
                       (x,w-.052,z+.005),(x,w,z-.023),(x,base.y,base.z)])
    def glazing(j,k):
        if k in (0,7,8):
            return p['glass'] if k!=8 else p['dash']
        return p['glass'] if j in (0,1,7,8,9) else p['panel']
    strip_mesh(b,canopy,glazing,smooth,p['glass'],reverse=True)
    for sign in (-1,1):
        outline(b,[sidepoint(x,0,sign) for x,_,_ in body],.019,p['alloy'])
        outline(b,[sidepoint(x,1,sign) for x,_,_ in body],.022,p['seal'])
        for lower,upper,thickness,tag in (
                (-1.49,-1.24,.041,'panel'),(-.49,-.55,.047,'seal'),
                (.19,.105,.043,'seal'),(1.25,.515,.054,'panel')):
            for j in range(8):
                t,t1=j/8,(j+1)/8
                a=lower+(upper-lower)*t; c=lower+(upper-lower)*t1
                panel=[sidepoint(s,f,sign) for s,f in
                       ((a-thickness,t),(a+thickness,t),(c+thickness,t1),(c-thickness,t1))]
                b.face([tuple(v+Vector((0,.010*sign,0))) for v in panel],p[tag])
        for x0 in (-1.05,.18,.96):
            bottom=.369 if abs(x0)<.8 else .48
            ztop=belt(x0)-.012
            pts=[(x0-.07,sign*(width(x0-.07)-.007),bottom),
                 (x0-.03,sign*(width(x0-.03)+.005),.59),
                 (x0,sign*(width(x0)+.004),ztop-.075),
                 (x0,sign*(width(x0)-.023),ztop)]
            outline(b,pts,.006,p['seal'])
        for x in (-.92,.28):
            ellipsoid(b,(x,sign*(width(x)+.006),.833),(.095,.017,.020),p['satin'],smooth)
        b.beam((.83,sign*.805,.984),(.83,sign*.934,1.048),.029,p['seal'],10)
        ellipsoid(b,(.82,sign*.966,1.058),(.116,.090,.070),p['panel'],smooth)
        ellipsoid(b,(.743,sign*.968,1.061),(.028,.076,.048),p['satin'],smooth)
        if estate:
            outline(b,[(-1.52,sign*.592,1.472),(-1.37,sign*.592,1.547),
                       (.30,sign*.592,1.547),(.45,sign*.592,1.472)],.023,p['alloy'])
    # Visible through actual smoked glass: headrests, seat cushions, dashboard.
    for x in (-.85,.24):
        for sign in (-1,1):
            ellipsoid(b,(x,sign*.36,.93),(.28,.239,.09),p['seat'],smooth)
            ellipsoid(b,(x-.17,sign*.36,1.063),(.099,.235,.193),p['seat'],smooth)
            ellipsoid(b,(x-.19,sign*.36,1.274),(.062,.13,.070),p['seat'],smooth)
    ellipsoid(b,(.91,0,1.009),(.31,.697,.095),p['dash'],smooth)
    for sign in (-1,1):
        # Sealed optical units wrap around each shoulder. Embedded signal bars
        # stay separate from the white forward lenses and stop lamps.
        for end,tag in ((1,'head'),(-1,'tail')):
            pts=[(end*(half+.009),sign*.40,.672),(end*(half+.012),sign*.58,.669),
                 (end*(half-.012),sign*.667,.672),(end*(half-.090),sign*.742,.703),
                 (end*(half-.215),sign*.802,.733)]
            outline(b,pts,.047,p['seal'])
            outline(b,[(xx+end*.019,yy+sign*.015,zz+.007) for xx,yy,zz in pts],
                    .025,p[tag])
            outline(b,[(xx+end*.019,yy+sign*.019,zz-.025) for xx,yy,zz in pts[-2:]],
                    .013,p['amber'])
    for end in (-1,1):
        b.box((end*(half+.003),0,.473),(.045,.92,.185),p['seal'])
        b.box((end*(half+.039),0,.484),(.028,.418,.097),p['satin'])
        for sign in (-1,1):
            for j in range(3):
                b.box((end*(half+.030),sign*.329,.415+.041*j),(.019,.16,.009),p['brake'])
    return mesh_data(b,'Market coachwork / '+kind,smooth)


def grounded(matrix,surfaces):
    """Seat four tyres on the actual carriageway, retaining the surveyed yaw."""
    up=matrix.to_quaternion() @ Vector((0,0,1))
    feet=[]
    for x in (-AXLE,AXLE):
        for y in (-TRACK,TRACK):
            base=matrix @ Vector((x,y,0))
            start=base+up*.001
            hits=[]
            for ob in surfaces:
                inv=ob.matrix_world.inverted()
                dr=inv.to_3x3() @ -up
                ok,co,_,_=ob.ray_cast(inv@start,dr.normalized(),distance=.0045*dr.length)
                if ok:
                    hits.append(ob.matrix_world@co)
            if not hits:
                raise ValueError('Missing carriageway below surveyed wheel')
            feet.append(max(hits,key=lambda pt:pt.dot(up)))
    origin=sum(feet,Vector())/4
    fwd=((feet[2]+feet[3])-(feet[0]+feet[1])).normalized()
    across=((feet[1]+feet[3])-(feet[0]+feet[2])).normalized()
    normal=fwd.cross(across).normalized()
    left=normal.cross(fwd).normalized()
    scale=matrix.to_scale().x
    pose=Matrix([v*scale for v in (fwd,left,normal)]).transposed().to_4x4()
    pose.translation=origin
    if max(abs((pt-origin).dot(normal))*1000 for pt in feet)>.021:
        raise ValueError('Car would straddle a curb or broken road surface')
    return pose


def build():
    p=materials()
    models={kind:car(kind,p) for kind in ('saloon','estate')}
    wheel_mesh=wheel(p)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    surfaces=[o for o in scene.objects if o.type=='MESH' and
              o.name.startswith(('Road and walking network  /  06','Road and walking network  /  03',
                                 'Streets / curb lines','Crossing 11 / crowned basalt roadway'))]
    def park(kind,paint,pose,title):
        pose=grounded(pose,surfaces)
        obj=bpy.data.objects.new('Traffic / '+title,models[kind])
        collection().objects.link(obj)
        obj.matrix_world=pose
        slot=obj.material_slots[models[kind].materials.find(p['panel'].name)]
        slot.link='OBJECT';slot.material=p['paints'][paint]
        for x in (-AXLE,AXLE):
            for side in (-1,1):
                w=bpy.data.objects.new('Traffic / '+title+' / wheel',wheel_mesh)
                collection().objects.link(w)
                w.parent=obj
                w.location=(x,side*TRACK,RADIUS)
                if side==-1:
                    w.rotation_euler.z=math.pi
        return obj
    # Four cars in the original traffic streams within 38 m of camera 07.
    for kind,paint,index in (('estate',0,1246),('saloon',4,1471),
                             ('saloon',3,1507),('saloon',3,1508)):
        emitter=bpy.data.objects[f'Street placements / {kind} {paint}']
        attrs=emitter.data.attributes
        point=emitter.data.vertices[index].co
        if (point-frame(8.0674,1.041,.0019).translation).length>.040:
            raise ValueError('Market traffic survey changed')
        scale=attrs['street scale'].data[index]
        rotation=Euler(attrs['street orientation'].data[index].vector).to_matrix()
        pose=(rotation@Matrix.Scale(.001*scale.value,3)).to_4x4()
        pose.translation=point
        park(kind,paint,pose,f'{kind} {paint} / {index}')
        scale.value=0
        emitter.data.update()
    # New car at the western approach, facing east with the traffic. Its nose
    # stays behind the restored stop line, leaving the full zebra crossing free.
    crossing=crossing_street
    x,y=crossing.xy(-19.6,-5.4)
    heading=math.atan2(crossing.EAST[1],crossing.EAST[0])
    park('saloon',2,crossing.local(x,y,crossing.road_z(x,y),heading),
         'blue-grey saloon waiting at eastbound signal')
