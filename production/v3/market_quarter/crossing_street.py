"""Junction at the original Quest 11 viewpoint, surveyed against all four arms."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from market_quarter.common import Batch, collection, frame, material
from market_quarter.stalls import inscription, resident


DATUM=frame(6.2400,6.9590,.00190)
# Main-road and side-street chainages in metres, measured from their intersection.
EAST=(.9954,.0954)
NORTH=(.2135,.977)
CENTER=(7.04,16.13)
LEFT,RIGHT=-3.22,4.68
SOUTH,NORTH_EDGE=-12.55,12.35


def xy(a,b):
    return (CENTER[0]+EAST[0]*a+NORTH[0]*b,CENTER[1]+EAST[1]*a+NORTH[1]*b)


def ab(x,y):
    x,y=x-CENTER[0],y-CENTER[1]
    det=EAST[0]*NORTH[1]-EAST[1]*NORTH[0]
    return ((x*NORTH[1]-y*NORTH[0])/det,(EAST[0]*y-EAST[1]*x)/det)


def road_z(x,y):
    # The original side street consists of two pitched facets meeting underneath
    # the boulevard. Retain that rise as the new approaches meet the old ones.
    return max(.038+y*y/8000, -.138-.0173*y+.0021*x, -.665+.0208*y-.0004*x)


def local(x,y,z,heading=0):
    return DATUM @ Matrix.Translation((x,y,z)) @ Matrix.Rotation(heading,4,'Z')


def shade(name,rgb,rough,metal=0,grain=0):
    return material('crossing / '+name,rgb,rough,metal,grain)


def lamp_colour(name,rgb,amount):
    mat=shade(name,rgb,.38,.06)
    bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Emission Color'].default_value=(*rgb,1)
    bs.inputs['Emission Strength'].default_value=amount
    if hasattr(mat,'cycles'):
        mat.cycles.emission_sampling='NONE'
    return mat


def finishes():
    return dict(
        road=shade('compacted basalt aggregate',(.077,.087,.089),.79,.035,.018),
        joint=shade('stone joint bedding',(.150,.148,.134),.92,grain=.019),
        basalt=shade('kerb and edging',(.225,.239,.223),.72,.05,.026),
        concrete=shade('grey footing',(.284,.279,.250),.85,grain=.040),
        iron=shade('iron castings',(.089,.104,.108),.47,.56,.04),
        back=shade('green grey equipment lacquer',(.121,.186,.173),.46,.38,.08),
        silver=shade('galvanised fittings',(.49,.51,.476),.37,.70,.07),
        white=shade('ground glass road markings',(.48,.50,.449),.76,.02,.023),
        amber=shade('ochre ceramic paving',(.554,.379,.170),.77,.04,.027),
        gold=shade('worn yellow lane paint',(.45,.326,.124),.79,.02,.019),
        black=shade('hood lining and rubber gasket',(.026,.037,.040),.57,.14),
        green=lamp_colour('green traffic diodes',(.064,.67,.297),3.15),
        red=lamp_colour('red traffic diodes',(.76,.060,.033),2.65),
        amber_lens=shade('dormant amber lens',(.129,.079,.025),.34,.13),
        green_lens=shade('dormant green lens',(.033,.098,.063),.33,.14),
        red_lens=shade('dormant red lens',(.144,.041,.028),.33,.14),
        lamp=lamp_colour('cutoff opal',(.98,.86,.655),1.65),
        sign=shade('porcelain route green',(.069,.205,.165),.47,.28),
        cream=shade('porcelain legend',(.829,.806,.688),.51,.05),
    )


def road_surface(m):
    b=Batch()
    # Oversail the local V1 polygon joins inside the intersection. Outgoing
    # pavements and kerbs hide the shoulder, only the carriageway stays exposed.
    for a in range(-57,57,2):
        for n in range(-43,43,2):
            corners=[xy(a+i,n+j) for i,j in ((0,0),(2,0),(2,2),(0,2))]
            points=[]
            for x,y in corners:
                aa,bb=ab(x,y)
                h=road_z(x,y)
                # At the two ends of the boulevard the replacement feathers
                # onto the old central asphalt plate over 12 m.
                f=max(0,min(1,(abs(aa)-45)/12)) if SOUTH<bb<NORTH_EDGE else 0
                h+=(max(-.31+.0043*y-.00033*x,-.4)-h+.002)*f
                points.append((x,y,h))
            b.face(points,m['road'])
    # Centre lines terminate before the stop lines, leaving the junction box free.
    def paint(a0,b0,a1,b1,mat):
        verts=[xy(i,j) for i,j in ((a0,b0),(a1,b0),(a1,b1),(a0,b1))]
        b.face([(x,y,road_z(x,y)+.008) for x,y in verts],mat)
    for sign in (-1,1):
        for a in range(20,43):
            aa=sign*a
            for n in (-.14,.14):
                paint(aa,n-.048,aa+1,n+.048,m['gold'])
            if a%8<3:
                for n in (-6.0,6.0):
                    paint(aa,n-.058,aa+1,n+.058,m['white'])
        for n in range(22,40):
            if n%7<3:
                paint(.67,sign*n,.78,sign*n+1,m['white'])
    b.finish('Crossing 11 / crowned basalt roadway and lane markings',DATUM)
    # Source crossing paint is separate geometry. Put each selected vertex on
    # the new road's skin, preserving the surveyed zebra footprints and stops.
    old=bpy.data.objects['Streets / crossing and parking paint']
    me=old.data
    to_local=DATUM.inverted()@old.matrix_world
    to_mesh=to_local.inverted()
    me.materials.append(m['white'])
    slot=len(me.materials)-1
    access=set()
    count=0
    for poly in me.polygons:
        if len(poly.vertices)!=4:
            continue
        p=to_local@poly.center
        if abs(p.x-CENTER[0])>20 or abs(p.y-CENTER[1])>20:
            continue
        if 'Worn white pavement paint' not in me.materials[poly.material_index].name:
            continue
        poly.material_index=slot
        access.update(poly.vertices)
        count+=1
    if count<60:
        raise ValueError('Crosswalk survey failed: '+str(count))
    for i in access:
        vert=me.vertices[i]
        p=to_local@vert.co
        p.z=road_z(p.x,p.y)+.007
        vert.co=to_mesh@p
    me.update()
    collection()['11 / grounded paint polygons']=count


def corner_point(side_a,side_b,u,v):
    # Round the curb return and fan its joint courses around the corner.
    bow=.78*max(0,1-u/3.12)**2*max(0,1-v/3.12)**2
    a=(LEFT if side_a<0 else RIGHT)+side_a*(u+bow)
    n=(SOUTH if side_b<0 else NORTH_EDGE)+side_b*(v+bow)
    x,y=xy(a,n)
    # Paired dropped kerbs connect the ends of the two zebra crossings.
    major=max(0,1-max(abs(u-9)-1.5,0)/1.75)*max(0,1-v/2.3)
    minor=max(0,1-max(abs(v-2.2)-1.38,0)/1.65)*max(0,1-u/2.3)
    top=road_z(x,y)+.144-.126*max(major,minor)
    return (x,y,top)


def draw_walks(m):
    b=Batch()
    rng=random.Random(3914)
    slabs=[shade('sawn grey granite '+str(i),(.32*k,.324*k,.291*k),.80,.025,.024)
           for i,k in enumerate((.86,.96,1.00,1.075,1.12))]
    def grid(extent,spacing):
        axis={0,extent,.190,.196}
        index=1
        while index*spacing<extent-.004:
            station=index*spacing
            axis.update((station-.003,station+.003))
            index+=1
        # Additional samples hold the round corner and the return of the ramps.
        for k in range(1,34):
            axis.add(k*.125)
        return sorted(axis)
    us,vs=grid(50,.55),grid(26.88,.64)
    vertices,faces,indices=[],[],[]
    mats=slabs+[m['joint'],m['basalt']]
    joint,trim=len(slabs),len(slabs)+1
    def polygon(corners,index):
        faces.append(corners)
        indices.append(index)
    def panel(sa,sb,u0,v0,u1,v1,mat,dz=0):
        vertices=[corner_point(sa,sb,u,v) for u,v in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
        if sa!=sb:
            vertices.reverse()
        b.face([(x,y,z+dz) for x,y,z in vertices],mat)
    for sa in (-1,1):
        for sb in (-1,1):
            # The kerb top, narrow joints and stone faces share vertices on one
            # continuous skin. In particular, no coarse plane runs underneath a
            # finer grid through the convex and concave changes of slope.
            start=len(vertices)
            ncols=len(us)
            vertices.extend(corner_point(sa,sb,u,v) for v in vs for u in us)
            colours={}
            for j,(v0,v1) in enumerate(zip(vs,vs[1:])):
                v=(v0+v1)*.5
                row=int(v/.64)
                across_joint=abs(v/.64-round(v/.64)) < .0028/.64
                for i,(u0,u1) in enumerate(zip(us,us[1:])):
                    u=(u0+u1)*.5
                    shift=.55*(row%2)
                    along_joint=abs((u+shift)/1.10-round((u+shift)/1.10)) < .0028/1.10
                    cap=u<.19 or v<.19
                    if across_joint or along_joint or .190<u<.196 or .190<v<.196:
                        idx=joint
                    elif cap or row==9:
                        idx=trim
                    else:
                        stone=(row,int((u+shift)/1.10))
                        if stone not in colours:
                            colours[stone]=rng.choices(range(5),(2,5,7,3,1))[0]
                        idx=colours[stone]
                    k=start+j*ncols+i
                    ring=(k,k+1,k+1+ncols,k+ncols)
                    polygon(ring if sa==sb else ring[::-1],idx)
            for sequence in ([start+i for i in range(ncols)],
                             [start+j*ncols for j in range(len(vs))]):
                lower=[]
                for k in sequence:
                    x,y,z=vertices[k]
                    lower.append(len(vertices))
                    vertices.append((x,y,road_z(x,y)-.035))
                for a,c,d,e in zip(sequence,sequence[1:],lower[1:],lower):
                    polygon((a,c,d,e),trim)
            # Tactile alert tiles with actual truncated studs at the two drops.
            for at_u,at_v,parallel in ((9.0,.71,True),(.77,2.42,False)):
                for tile in range(5):
                    u0=at_u+(tile-2)*.335 if parallel else at_u
                    v0=at_v if parallel else at_v+(tile-2)*.335
                    panel(sa,sb,u0-.161,v0-.161,u0+.161,v0+.161,m['amber'],.008)
                    for i in range(4):
                        for j in range(4):
                            x,y,z=corner_point(sa,sb,u0-.111+i*.074,v0-.111+j*.074)
                            b.beam((x,y,z+.007),(x,y,z+.014),.016,m['amber'],9)
            # Each corner has a drain immediately down-grade from the waiting bay.
            for u,v in ((5,-.19),(17,-.19),(-.17,7.0)):
                x,y,_=corner_point(sa,sb,u,v)
                a=math.atan2(EAST[1],EAST[0]) if u>0 else math.atan2(NORTH[1],NORTH[0])
                grate=Batch()
                grate.box((0,0,.007),(.88,.25,.014),m['iron'])
                for i in range(15):
                    grate.box((-.37+i*.052,0,.015),(.016,.191,.003),m['black'])
                grate.finish('Crossing 11 / storm grate',local(x,y,road_z(x,y)+.004,a))
    mesh=bpy.data.meshes.new('Crossing 11 / continuous granite skin')
    mesh.from_pydata(vertices,[],faces)
    for mat in mats:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',indices)
    mesh.update()
    obj=bpy.data.objects.new('Crossing 11 / return kerbs and dropped ramps',mesh)
    collection().objects.link(obj)
    obj.matrix_world=DATUM
    return b.finish('Crossing 11 / tactile alert tiles and studs',DATUM)


def shell(b,x0,x1,cy,cz,w,h,r,mat):
    # Radiused signal housings, cast seams and silicone seals.
    profile=[]
    for sy,sz,degrees in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(6):
            a=math.radians(degrees+18*i)
            profile.append((cy+sy*(w*.5-r)+r*math.cos(a),cz+sz*(h*.5-r)+r*math.sin(a)))
    count=len(profile)
    verts=[(xx,y,z) for xx in (x0,x1) for y,z in profile]
    faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]
    faces.extend((k,(k+1)%count,(k+1)%count+count,k+count) for k in range(count))
    b.solid(verts,faces,mat)


def hood(b,z,m):
    # Open lower half of the visor keeps the three aspects readable from below.
    for i in range(24):
        p=(i-2)*math.pi/20
        q=(i-1)*math.pi/20
        def ring(a,x,r):
            return (x,.114+r*math.cos(a),z+r*math.sin(a))
        b.face([ring(p,.366,.122),ring(q,.366,.122),ring(q,.529,.134),ring(p,.529,.134)],m['iron'])
        b.face([ring(p,.529,.134),ring(q,.529,.134),ring(q,.529,.125),ring(p,.529,.125)],m['iron'])
        b.face([ring(p,.529,.125),ring(q,.529,.125),ring(q,.366,.114),ring(p,.366,.114)],m['black'])


def traffic_unit(b,m,go):
    for z in (2.844,3.72):
        b.beam((.014,0,z),(.244,.110,z),.025,m['iron'],12)
    shell(b,.19,.32,.114,3.276,.396,1.064,.043,m['back'])
    shell(b,.316,.345,.114,3.276,.398,1.057,.044,m['black'])
    shell(b,.344,.366,.114,3.276,.383,1.043,.039,m['iron'])
    for i,(z,active,hue) in enumerate(((2.973,go,'green'),(3.273,False,'amber'),(3.573,not go,'red'))):
        b.beam((.352,.114,z),(.369,.114,z),.118,m['black'],28)
        b.beam((.368,.114,z),(.374,.114,z),.097,m[hue+'_lens'],32)
        if active:
            # Evenly-spaced diode apertures surrounded by the coloured optical glass.
            for row in range(-4,5):
                for col in range(-4,5):
                    yy,zz=.0183*col,.0183*row
                    if yy*yy+zz*zz<.079**2:
                        b.beam((.374,.114+yy,z+zz),(.378,.114+yy,z+zz),.0071,m[hue],9)
        hood(b,z,m)
    for i in range(11):
        b.box((.187,.114,2.99+i*.056),(.018,.255,.014),m['iron'])
    for z in (2.87,3.66):
        b.box((.183,.113,z),(.027,.187,.08),m['back'])
        b.beam((.166,.073,z),(.179,.073,z),.009,m['silver'],9)


def walker_head(matrix,m,walk):
    b=Batch()
    b.beam((0,0,2.38),(.218,0,2.38),.028,m['iron'],12)
    shell(b,.17,.314,0,2.43,.293,.372,.033,m['black'])
    shell(b,.308,.326,0,2.43,.261,.335,.026,m['iron'])
    shell(b,.326,.332,0,2.43,.22,.284,.021,m['black'])
    fore=.337
    lamp=m['green'] if walk else m['red']
    b.beam((fore,0,2.514),(fore+.003,0,2.514),.023,lamp,16)
    motion=((-.055,-.015),(-.017,.022),(.016,.045),(.041,.020),(.069,.020)) if walk else ((-.045,-.023),(-.03,.040),(0,.044),(.03,.04),(.045,-.023))
    for (y,z),(v,w) in zip(motion,motion[1:]):
        b.beam((fore,y,2.43+z),(fore,v,2.43+w),.009,lamp,8)
    b.beam((fore,.004,2.475),(fore,-.006,2.404),.015,lamp,10)
    for y,k,z in ((-.060,-.026,2.370),(.054,.029,2.375)) if walk else ((-.019,-.016,2.365),(.022,.021,2.365)):
        b.beam((fore,-.006,2.407),(fore,k,z),.011,lamp)
        b.beam((fore,k,z),(fore,y,2.336),.011,lamp)
    b.finish('Crossing 11 / pedestrian aspect',matrix)


def signal(x,y,heading,go,side,m,existing_index=None):
    z=road_z(x,y)+.14
    matrix=local(x,y,z,heading)
    if existing_index is not None:
        sites=bpy.data.objects['Street placements / three aspect signal']
        p=DATUM.inverted()@sites.data.vertices[existing_index].co
        if math.hypot(p.x-x,p.y-y)>.035:
            raise ValueError('Signal survey no longer matches the original point')
        sites.data.attributes['street scale'].data[existing_index].value=0
        sites.data.update()
    b=Batch()
    b.box((0,0,.039),(.39,.36,.079),m['concrete'])
    b.box((0,0,.096),(.27,.25,.036),m['back'])
    for xx in (-.101,.101):
        for yy in (-.087,.087):
            b.beam((xx,yy,.107),(xx,yy,.132),.016,m['silver'],6)
    b.beam((0,0,.118),(0,0,3.878),.065,m['silver'],20)
    b.beam((0,0,.12),(0,0,.46),.077,m['back'],18)
    b.beam((0,0,3.86),(0,0,3.89),.068,m['iron'],16)
    shell(b,-.094,-.065,0,.367,.111,.235,.026,m['back'])
    traffic_unit(b,m,go)
    # Near-side request plate and tactile push button on the back of the mast.
    shell(b,-.131,-.057,0,1.045,.132,.229,.024,m['amber'])
    shell(b,-.139,-.13,0,1.042,.106,.186,.019,m['black'])
    b.beam((-.148,0,1.021),(-.135,0,1.021),.036,m['silver'],24)
    for i in range(4):
        b.box((-.141,-.026+i*.016,1.116),(.005,.005,.016),m['cream'])
    b.finish('Crossing 11 / signal '+side,matrix)
    # Far-side pedestrian units look back to their opposite landing. Two heads
    # per corner serve perpendicular crossings; only the crossing over the
    # stopped main-road stream admits pedestrians on this exposure.
    upstreet=math.atan2(NORTH[1],NORTH[0])+(math.pi if side.startswith('N') else 0)
    across=math.atan2(EAST[1],EAST[0])+(math.pi if side.endswith('E') else 0)
    walker_head(local(x,y,z,upstreet),m,True)
    walker_head(local(x,y,z,across),m,False)


def blade(matrix,body,sub,m):
    b=Batch()
    b.box((0,.59,3.85),(.046,1.16,.267),m['silver'])
    b.box((.027,.59,3.85),(.01,1.121,.231),m['sign'])
    b.box((-.027,.59,3.85),(.01,1.121,.231),m['sign'])
    for hand in (-1,1):
        direction=(0,hand,0)
        inscription(matrix,'road '+body,body,(.035*hand,.59,3.896),direction,.361,m['cream'],True)
        inscription(matrix,'road legend '+sub,sub,(.035*hand,.59,3.795),direction,.131,m['cream'])
    b.finish('Crossing 11 / double-faced porcelain street blade',matrix)


def street_lamp(x,y,aim,m):
    z=road_z(x,y)+.14
    matrix=local(x,y,z,aim)
    b=Batch()
    b.box((0,0,.035),(.42,.42,.07),m['concrete'])
    b.beam((0,0,.07),(0,0,.52),.117,m['back'],16)
    b.beam((0,0,.50),(0,0,4.91),.074,m['silver'],16)
    b.beam((0,0,4.87),(.39,0,5.22),.057,m['silver'],14)
    b.beam((.39,0,5.22),(1.51,0,5.34),.047,m['back'],14)
    b.box((1.612,0,5.325),(.65,.287,.107),m['back'])
    b.box((1.612,0,5.261),(.51,.206,.032),m['lamp'])
    b.finish('Crossing 11 / shielded street luminaire',matrix)
    data=bpy.data.lights.new('Crossing 11 / pedestrian pool','AREA')
    data.energy=.00024
    data.size=.0013
    data.color=(1,.843,.636)
    ob=bpy.data.objects.new(data.name,data)
    collection().objects.link(ob)
    ob.location=matrix@Vector((1.63,0,5.24))
    ob.rotation_euler=(matrix@Vector((2.45,0,0))-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.visible_volume_scatter=False


def cabinet(m):
    x,y=xy(-14.1,-15.9)
    matrix=local(x,y,road_z(x,y)+.143,math.atan2(EAST[1],EAST[0]))
    b=Batch()
    b.box((0,0,.071),(1.08,.548,.143),m['concrete'])
    b.box((0,0,.789),(.996,.47,1.313),m['back'])
    b.box((0,0,1.474),(1.064,.509,.071),m['silver'])
    for col in (-1,1):
        xx=col*.237
        b.box((xx,.241,.787),(.455,.019,1.195),m['iron'])
        b.box((xx,.255,.787),(.436,.017,1.169),m['back'])
        for i in range(8):
            b.box((xx,.273,.379+i*.040),(.286,.018,.015),m['iron'])
        b.beam((xx+.14,.271,.875),(xx+.14,.271,.985),.008,m['silver'],9)
    b.box((.239,.268,1.166),(.242,.010,.125),m['amber'])
    b.finish('Crossing 11 / traffic controller and ventilation louvres',matrix)
    inscription(matrix,'signal cabinet','信控  03',(.239,.276,1.166),(-1,0,0),.130,m['black'])


def build():
    if bpy.data.objects.get('Crossing 11 / crowned basalt roadway and lane markings'):
        return
    m=finishes()
    road_surface(m)
    draw_walks(m)
    # Three surveyed signal bases and the missing fourth on the northeast corner.
    for x,y,angle,go,corner,idx in ((-3.158,-.139,-3.04594,False,'SW',191),
                                    (11.202,3.279,-1.7703,True,'SE',192),
                                    (3.808,29.264,1.32645,True,'NW',193)):
        signal(x,y,angle,go,corner,m,idx)
    x,y=xy(8,14.8)
    signal(x,y,.092,False,'NE',m)
    for x,y,angle,body,sub in ((-3.158,-.139,.096,'环向大道','RING AVE'),
                               (11.202,3.279,1.37,'经纬街','JINGWEI ST')):
        blade(local(x,y,road_z(x,y)+.14,angle),body,sub,m)
    for a,n,angle in ((-20,-15,1.67),(26,15,-1.48),(8,-24,3.02),(-9,20,-.13)):
        street_lamp(*xy(a,n),angle,m)
    cabinet(m)
    for a,n,angle,role,coat,scale,handbag in (
            (-12.7,-15.1,1.57,'passenger waiting at the tactile edge',4,.983,False),
            (10.2,15.7,-1.31,'pedestrian at the far kerb',3,1.02,True)):
        x,y=xy(a,n)
        o=resident(local(x,y,road_z(x,y)+.137,angle),role,coat,scale,shopper=handbag)
        o.name=o.data.name='Crossing 11 / '+role
