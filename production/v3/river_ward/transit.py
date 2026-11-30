"""A central-district bus stop, a low-floor circulator and measured traffic."""
import math

import bpy
from mathutils import Matrix

from river_ward.common import Batch, label, mat, section, survey_matrix
from market_quarter import traffic


def glass_material():
    glass=mat('Shelter / clear heat-strengthened panes',(.133,.275,.26),.17,.2)
    nt=glass.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    mix=nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=.82
    tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs[0].default_value=(.91,.98,.97,1)
    nt.links.new(bs.outputs[0],mix.inputs[1])
    nt.links.new(tr.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs[0])
    return glass


def stop(p):
    b=Batch()
    x,y=-25,-41.5
    # Two cantilevers, folded rain channel to the rear, cable conduit down each post.
    for dx in (-3.9,3.9):
        b.box((x+dx,y+.31,.10),(.31,.38,.20),p['stone'])
        b.box((x+dx,y+.31,1.66),(.105,.17,3.18),p['steel'])
        b.beam((x+dx,y+.31,2.47),(x+dx,y-1.48,3.05),.070,p['bronze'])
    for side in (-1,1):
        b.box((x,y-0.69+side*1.22,3.10),(10.38,.102,.22),p['steel'])
    for j in range(20):
        b.box((x-5.01+j*.528,y-.68,3.15),(.074,2.4,.105),p['bronze'])
    b.box((x,y-.66,3.20),(10.38,2.53,.073),p['ivory'])
    b.box((x,y-.70,3.029),(9.99,.090,.047),p['light'])
    for dx in (-2.67,-.01,2.66):
        b.box((x+dx,y+.34,1.57),(2.55,.022,2.52),p['glass'])
        for side in (-1,1):
            b.box((x+dx+side*1.26,y+.32,1.54),(.045,.07,2.54),p['steel'])
        for j in range(7):
            b.box((x+dx-1.03+j*.34,y+.30,1.45),(.13,.018,.028),p['ivory'])
    for dx in (-2.64,1.09):
        for off in (-1.04,1.04):
            b.box((x+dx+off,y-.09,.241),(.075,.42,.46),p['steel'])
        for j in range(5):
            b.box((x+dx,y-.30+j*.106,.48),(2.72,.085,.072),p['wood'])
    # Street-number lamp and service diagram face the pedestrian approach.
    xx=x-5.34
    b.box((xx,y+.16,.10),(.58,.49,.20),p['stone'])
    b.box((xx,y+.16,1.48),(.50,.29,2.80),p['green'])
    b.box((xx,y+.16,2.98),(.62,.37,.36),p['light'])
    b.box((xx,y-.002,1.69),(.412,.035,.98),p['ivory'])
    for j in range(6):
        b.box((xx-.083,y-.029,1.42+j*.104),(.025,.009,.092),p['teal'])
        b.beam((xx-.083,y-.045,1.42+j*.104),(xx-.083,y-.038,1.42+j*.104),.025,p['green'],12)
        b.box((xx+.071,y-.04,1.42+j*.104),(.151,.008,.012),p['steel'])
    b.finish('Transit / bronze cantilever, waiting seats and stop timetable')
    for s in (-1,1):
        label('Civic bus / route','06',(xx,y+.16+s*.19,2.986),.73,(0,s,0),p['green'])
    label('Civic bus / destination','航运公所   ·   南埠桥',(x,y-1.965,3.10),.49,(0,-1,0),p['light'])
    label('Civic bus / passenger side','汇业大道    HUIYE AVENUE',(x,y+.59,3.11),.46,(0,1,0),p['green'])


def bus(p):
    b=Batch()
    length,width=10.8,2.46
    x0,y0=-23.2,-46.14
    # Model in vehicle metres, +x to the driver's front, right doors at -y.
    def slice(z,w,nose,tail):
        corners=((-tail+.25,-w), (nose-.45,-w), (nose-.13,-w+.14),(nose,-w+.39),
                 (nose,w-.39),(nose-.13,w-.14),(nose-.45,w),(-tail+.25,w),
                 (-tail,w-.21),(-tail,-w+.21))
        return [(x,y,z) for x,y in corners]
    def shell(rows,materials):
        rings=[slice(*r) for r in rows]
        for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
            for k,a in enumerate(lo):
                i=(k+1)%len(lo)
                b.face((a,lo[i],hi[i],hi[k]),materials[j])
        b.face(rings[0][::-1],materials[0])
        b.face(rings[-1],materials[-1])
    shell([(.44,1.12,5.18,5.24),(.59,1.23,5.37,5.4),(.76,1.235,5.40,5.40),
           (.99,1.23,5.38,5.40),(1.12,1.23,5.34,5.39)],
          [p['steel'],p['teal'],p['green'],p['ivory']])
    # Solid seats on the raised rear bogie, lower accessible aisle between the doors.
    for side in (-1,1):
        for seat_x in (-4.2,-3.35,-2.5,-1.66,.26,1.14,2.02):
            if side==-1 and -.80<seat_x<.8: continue
            for y in (side*.42,side*.87):
                b.box((seat_x,y,1.13),(.419,.371,.11),p['teal'])
                b.box((seat_x-.18,y,1.40),(.080,.366,.51),p['teal'])
    for xx in (-3.64,-2.09,-.79,.83,2.18,3.45):
        b.beam((xx,-.54,1.11),(xx,-.54,2.65),.024,p['bronze'],10)
    b.beam((-4.62,-.54,2.49),(3.74,-.54,2.49),.028,p['bronze'])
    for yy in (-1,1):
        side=yy*1.225
        b.box((-.16,side,1.18),(9.62,.065,.14),p['steel'])
        for j in range(8):
            xx=-4.91+j*1.19
            b.box((xx+.58,side,1.92),(1.103,.018,1.29),p['glass'])
            b.box((xx,side,1.94),(.075,.064,1.44),p['steel'])
            b.box((xx+.59,side,2.45),(1.11,.053,.034),p['steel'])
        b.box((-.13,side,2.66),(9.71,.09,.19),p['steel'])
        # Door leaves continue below the glazing belt and carry a safety stripe.
        if yy<0:
            for xx in (-.13,3.55):
                for dx in (-.29,.29):
                    b.box((xx+dx,side-.021,1.34),(.557,.033,1.79),p['steel'])
                    b.box((xx+dx,side-.046,1.55),(.445,.021,1.33),p['glass'])
                    b.box((xx+dx,side-.052,.88),(.45,.018,.028),p['bronze'])
    lo,hi=slice(1.12,1.225,5.34,5.39),slice(2.64,1.19,5.03,5.27)
    for k in (1,2,3,4,5,7,8,9):
        i=(k+1)%len(lo)
        b.face((lo[k],lo[i],hi[i],hi[k]),p['glass'])
        b.beam(lo[k],hi[k],.039,p['steel'])
    shell([(2.65,1.205,5.05,5.28),(2.83,1.205,5.03,5.24),(2.98,1.09,4.92,5.15)],
          [p['green'],p['ivory']])
    for x in (-2.87,2.61):
        for s in (-1,1):
            b.beam((x,s*1.017,.447),(x,s*1.246,.447),.447,p['tyre'],36)
            b.beam((x,s*1.242,.447),(x,s*1.266,.447),.272,p['steel'],32)
            b.beam((x,s*1.261,.447),(x,s*1.277,.447),.190,p['bronze'],28)
            for j in range(8):
                a=j*math.tau/8
                bx=x+math.cos(a)*.132
                bz=.447+math.sin(a)*.132
                b.beam((bx,s*1.277,bz),(bx,s*1.291,bz),.021,p['steel'],6)
    for y in (-.86,.86):
        b.box((5.284,y,.886),(.121,.42,.105),p['light'])
    b.box((-.38,0,3.09),(4.1,1.73,.265),p['steel'])
    for j in range(22):
        b.box((-2.3+j*.18,0,3.233),(.069,1.61,.033),p['ivory'])
    b.box((5.07,0,2.53),(.082,1.71,.33),p['steel'])
    b.vertices=[(x0-x,y0-y,z-.14) for x,y,z in b.vertices]
    b.finish('Transit / low-floor South Bank circular at its berth')
    label('Circulator / LED destination','06   南埠桥',(x0-5.12,y0,2.40),.55,(-1,0,0),p['light'])
    label('Circulator / sill','南埠交通    SOUTH BANK TRANSIT',(x0+2.50,y0+1.245,.775),.31,(0,1,0),p['ivory'])


def cars():
    from river_ward.waterfront import bridge_z
    p=traffic.materials()
    models={kind:bpy.data.meshes['Market coachwork / '+kind] for kind in ('saloon','estate')}
    wheel=bpy.data.meshes['Market wheel / 630 mm and five-spoke rim']
    fleet=[(-135,-57.1,0,0),(-98,-53.95,0,3),(-52,-57.48,0,2),(-8,-53.9,0,1),
           (9,-57.34,0,5),(76,-54.16,0,0),(114,-57.5,0,4),(-115,-47.1,180,1),
           (-67,-49.97,180,4),(4,-46.92,180,0),(70,-48.48,180,3),(125,-46.8,180,1),
           (42.46,-79,90,2),(43.36,-91,90,1),(37.1,-19,-90,5),
           (-73.53,-76,-90,0),(95,-191.53,0,2),(110,3.36,0,1),
           (42.2,73,90,0),(37.9,152,-90,2),(42.2,212,90,5)]
    for i,(x,y,rot,paint) in enumerate(fleet):
        mesh=models['estate' if i%3==0 else 'saloon']
        obj=bpy.data.objects.new('Traffic / '+str(i+1),mesh)
        section().objects.link(obj)
        z=bridge_z(y) if y>12 else -.14
        slope=(bridge_z(y+.5)-bridge_z(y-.5)) * (1 if rot==90 else -1) if y>12 else 0
        obj.matrix_world=survey_matrix(x,y,z,math.radians(rot))@Matrix.Rotation(-math.atan(slope),4,'Y')
        slot=obj.material_slots[mesh.materials.find(p['panel'].name)]
        slot.link='OBJECT'
        slot.material=p['paints'][paint]
        for dx in (-traffic.AXLE,traffic.AXLE):
            for s in (-1,1):
                w=bpy.data.objects.new('Traffic / road wheel',wheel)
                section().objects.link(w)
                w.parent=obj
                w.location=(dx,s*traffic.TRACK,traffic.RADIUS)
                if s==-1:
                    w.rotation_euler.z=math.pi


def last_mile(p):
    from market_quarter.crossing_fronts import bicycle, palette, rim
    frame=palette()
    b=Batch()
    for cx,cy in ((-39.3,-41.2),(8.8,-121.94),(91,9.4)):
        for j in range(4):
            x=cx+j*1.18
            for a in (-1,1):
                b.beam((x,cy+a*.44,-.016),(x,cy+a*.44,.61),.031,p['steel'],12)
            b.beam((x,cy-.44,.61),(x,cy+.44,.61),.031,p['steel'],12)
            if j==1 and cx<0:
                continue
            # Angle the wheel towards the stand, leaving the through-walk behind.
            cycle=Batch()
            bicycle(cycle,0,0,.006,frame,frame[('clay','blue','ochre','green')[j]])
            direction=math.radians(70+j*7)
            local=cycle.vertices
            cycle.vertices=[(x+.20+u*math.cos(direction)-v*math.sin(direction),
                             cy+u*math.sin(direction)+v*math.cos(direction),z) for u,v,z in local]
            cycle.finish('Mobility / parked commuter bicycle')
    b.finish('Mobility / inverted-U frames outside shops, bus stop and park')
    # A short wheelbase delivery trike occupies the marked goods bay, with
    # rear crate access facing the lowered kerb and the hall's actual receiving room.
    b=Batch()
    x,y,z=-51.0,-60.29,-.14
    for xx,yy in ((x+.95,y),(x-.77,y-.48),(x-.77,y+.48)):
        rim(b,xx,yy,z+.315,.293,.024,p['tyre'],32)
        rim(b,xx,yy,z+.315,.265,.013,p['bronze'],32)
        for j in range(16):
            a=math.tau*j/16
            b.beam((xx,yy,z+.315),(xx+.262*math.cos(a),yy,z+.315+.262*math.sin(a)),.004,p['steel'],6)
    for q in (-1,1):
        b.beam((x+.95,y+q*.038,z+.315),(x+.63,y+q*.032,z+.97),.029,p['green'])
        b.beam((x-.77,y+q*.48,z+.315),(x+.26,y,z+.36),.041,p['green'])
    b.beam((x+.28,y,z+.34),(x+.64,y,z+.91),.042,p['green'])
    b.beam((x+.26,y,z+.36),(x+.05,y,z+.83),.032,p['steel'])
    b.box((x+.04,y,z+.851),(.27,.199,.077),p['tyre'])
    b.beam((x+.63,y,z+.97),(x+.56,y,z+1.12),.019,p['bronze'])
    b.beam((x+.56,y-.28,z+1.12),(x+.56,y+.28,z+1.12),.019,p['steel'])
    b.box((x-.71,y,z+.442),(1.29,.88,.082),p['steel'])
    for cx in (x-.99,x-.42):
        for h in (z+.57,z+.71,z+.85):
            for s in (-1,1):
                b.box((cx,y+s*.371,h),(.55,.025,.107),p['wood'])
                b.box((cx+s*.266,y,h),(.025,.75,.107),p['wood'])
        for a in (-1,1):
            for c in (-1,1):
                b.box((cx+a*.249,y+c*.344,z+.69),(.034,.038,.406),p['wood'])
    b.finish('Market / electric freight tricycle and returnable crates')
    label('Market receiving / delivery bay','收 货',(x-.68,y-.392,z+.714),.23,(0,-1,0),p['ivory'])


def build():
    p={}
    for k,c,r,m in [('steel',(.061,.084,.083),.35,.64),('teal',(.073,.297,.257),.41,.29),
        ('green',(.027,.117,.105),.34,.51),('bronze',(.45,.282,.12),.36,.66),
        ('ivory',(.71,.712,.59),.43,.34),('tyre',(.028,.032,.032),.77,.01),
        ('wood',(.31,.195,.116),.58,.02),('stone',(.31,.311,.289),.70,.03)]:
        p[k]=mat('Municipal transport / '+k,c,r,m)
    p['light']=mat('Public transport / opal lens',(.94,.796,.49),.28,.15,emission=1.6)
    p['glass']=glass_material()
    stop(p)
    bus(p)
    cars()
    last_mile(p)
