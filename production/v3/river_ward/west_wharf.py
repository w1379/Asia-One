"""A letterpress works, chart warehouse and public passage on the west approach."""
from math import ceil, cos, hypot, pi, sin, tau
from random import Random

import bpy

from river_ward.architecture import interior_bay, palette, rectangle, ring
from river_ward.common import Batch, HEIGHT, label, mat, near, point, section


OFFICE = (-226, -9, 34, 17)
PRESS = (-289, -19, 46, 20)
FLOOR = -2.98
# The long approach climbs the existing embankment diagonally. The south spur
# meets the inherited public street. The west spur terminates at the press doors.
PATHS = (
    ((-211, 1.5), (-200, 6), (-189, 12), (-182, 18), (-178.6, 24), (-177.5, 32.1)),
    ((-243, 1.5), (-251, 0), (-259, -5), (-265, -8), (-272, -8)),
    ((-251, 0), (-252, -12), (-252, -31), (-249, -43), (-246, -53.8)),
)


def distance_to_segment(x, y, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return hypot(x-a[0]-t*dx, y-a[1]-t*dy)


def quay_edge(x):
    t=min(1,abs(x+158)/36)
    return near(x)-16-7.92*t*t*(3-2*t)


def occupies_ground(x, y, padding=0):
    for cx,cy,w,d in (OFFICE, PRESS):
        if abs(x-cx) < w/2+padding+1.4 and cy-d/2-padding-1 < y < cy+d/2+padding+3.6:
            return True
    return any(distance_to_segment(x,y,a,b) < padding+1.65
               for path in PATHS for a,b in zip(path,path[1:]))


def ground_reader():
    # Sample only fixed ground so foliage, furniture and new floors have no
    # influence on either the gradient or the root positions of the meadow.
    surfaces = [o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(
        ('Luyin / contoured reservoir', 'Street works / connected street bed', '南埠滨水大街 / flagstone'))]
    lookups = [(o,o.matrix_world.inverted()) for o in surfaces]
    def grade(x,y,grass_only=False):
        top, bottom = point(x,y,.8), point(x,y,-7)
        values = []
        for obj, inv in lookups:
            start = inv@top
            ray = inv@bottom - start
            hit, pos, _, idx = obj.ray_cast(start, ray.normalized(), distance=ray.length)
            if hit:
                p = obj.matrix_world@pos
                surface=obj.data.materials[obj.data.polygons[idx].material_index].name.lower()
                values.append((4000-HEIGHT-1000*hypot(p.y,p.z),surface))
        if not values:
            raise ValueError(f'Unsurveyed west bank at {(x,y)}')
        h,surface=max(values)
        if grass_only and not any(k in surface for k in ('meadow','grass','loam','mineral soil')):
            return None
        return h
    return grade


def area(name, source, target, width, height, power, color):
    lamp = bpy.data.lights.new('West wharf / '+name, 'AREA')
    lamp.shape, lamp.size, lamp.size_y = 'RECTANGLE', width*.001, height*.001
    lamp.energy, lamp.color = power*.000001, color
    obj=bpy.data.objects.new(lamp.name,lamp)
    section().objects.link(obj)
    obj.location=point(*source)
    obj.rotation_euler=(point(*target)-obj.location).to_track_quat('-Z','Y').to_euler()
    obj.visible_volume_scatter=False
    return obj


def warehouse(p):
    cx,cy,w,d = OFFICE
    b=Batch()
    rows=ring(b,rectangle(cx,cy,w,d))
    rng=Random(28941)
    storey=3.72
    for f in range(4):
        b.box((cx,cy,FLOOR+f*storey-.12),(w+.36,d+.36,.24),p['sill'])
    for side,wall in enumerate(rows):
        bays=7 if side%2==0 else 3
        bw=wall.span/bays
        for floor in range(3):
            z=FLOOR+floor*storey
            for j in range(bays):
                u=-wall.span/2+bw*(j+.5)
                door = floor==0 and side==2 and j==0
                opening=bw*(.69 if floor==0 else .62)
                sill=.035 if door else .76
                spring=2.54 if floor!=1 else 2.70
                wall.box(u-bw/2+(bw-opening)/4,0,z+storey/2,(bw-opening)/2,.46,storey,p['brickwork'])
                wall.box(u+bw/2-(bw-opening)/4,0,z+storey/2,(bw-opening)/2,.46,storey,p['brickwork'])
                wall.box(u,0,z+sill/2,opening,.46,sill,p['brickwork'])
                # Arched opening remains transparent all the way into the room.
                # Stone wedges, vertical reveals and the arch soffit have depth.
                rise=.48 if floor==2 else .26
                for k in range(10):
                    def arch_end(i):
                        a=pi*i/10
                        return u-opening*.5*cos(a),z+spring+rise*sin(a)
                    a,h=arch_end(k)
                    c,H=arch_end(k+1)
                    wall.b.face((wall.at(a,.23,h+.18),wall.at(c,.23,H+.18),
                                 wall.at(c,.23,z+storey),wall.at(a,.23,z+storey)),p['brickwork'])
                    wall.b.face((wall.at(a,.26,h),wall.at(c,.26,H),
                                 wall.at(c,.26,H+.18),wall.at(a,.26,h+.18)),p['sand'])
                    wall.b.face((wall.at(a,-.18,h),wall.at(c,-.18,H),
                                 wall.at(c,.26,H),wall.at(a,.26,h)),p['ashlar'])
                    wall.b.face((wall.at(a,-.15,z+spring),wall.at(c,-.15,z+spring),
                                 wall.at(c,-.15,H),wall.at(a,-.15,h)),p['clear'])
                h=spring-sill
                wall.panel(u,-.15,z+sill+h*.5,opening,h,p['clear'])
                wall.box(u,.03,z+spring,opening,.12,.075,p['green'])
                for du in (-.48,0,.48):
                    wall.box(u+du*opening,.007,z+sill+h/2,.063,.13,h,p['green'])
                wall.box(u,.015,z+sill+h*.73,opening,.13,.057,p['green'])
                if not door:
                    wall.box(u,.23,z+sill-.04,opening+.25,.51,.13,p['ashlar'])
                if not door and j%3==1:
                    wall.panel(u,-.30,z+spring-.24,opening,.48,p['shade'])
                if door:
                    wall.box(u,.07,z+1.03,.54,.08,.045,p['brass'])
                else:
                    interior_bay(wall,u,z,storey,opening,'civic',p,rng)
                if j%2==0 and not door:
                    wall.box(u-bw*.48,-1.65,z+storey*.5,.115,3.1,storey,p['bone'])
                if (side==2 and (floor,j) in ((0,0),(0,1),(1,2),(1,5),(2,4))) or (side==1 and j==1):
                    wall.box(u,-3.32,z+storey/2,bw,.17,storey,p['paper'])
                    # Framed chart sheets hung behind the lit work tables.
                    wall.box(u+.15,-3.20,z+1.77,1.51,.077,1.13,p['wood'])
                    wall.box(u+.15,-3.15,z+1.77,1.37,.03,.99,p['chalk'])
                    for k in range(4):
                        wall.box(u-.28+k*.26,-3.125,z+1.72+.09*(k%2),.22,.02,.035,p['brass'])
                    wall.box(u,-1.86,z+storey-.22,1.28,.24,.055,p['warm'])
                    area(f'chart room {side}-{floor}-{j}',wall.at(u,-1.86,z+storey-.26),
                         wall.at(u,-2.62,z+1),1.28,.27,165,(1,.82,.61))
        wall.box(0,.24,FLOOR+storey*3+.27,wall.span+.36,.53,.65,p['brickwork'])
        wall.box(0,.27,FLOOR+storey*3+.61,wall.span+.50,.66,.12,p['ashlar'])
    # A narrower set-back roof lantern identifies the drawing office on the quay.
    roof=FLOOR+storey*3
    b.box((cx+2,cy,roof+.99),(13.7,5.4,1.99),p['green'])
    for j in range(9):
        b.box((cx-3.9+j*1.47,cy+2.71,roof+1.12),(1.24,.12,1.22),p['pane2'])
    b.box((cx+2,cy,roof+2.06),(14.36,5.9,.18),p['brass'])
    doorwall=rows[2]
    doorwall.box(0,.75,FLOOR+3.61,29.8,1.86,.13,p['green'])
    for j in range(7):
        u=(j-3)*4.63
        doorwall.rod((u,.23,FLOOR+4.10),(u,1.54,FLOOR+3.69),.032,p['steel'])
        if j%2==0:
            doorwall.box(u,.87,FLOOR+3.52,.54,.18,.055,p['warm'])
            area(f'chart arcade {j}',doorwall.at(u,.87,FLOOR+3.48),
                 doorwall.at(u,.34,FLOOR+.64),.54,.18,104,(1,.73,.48))
    label('西栈 / chart warehouse','南 埠 海 图 栈',(cx,cy+d/2+.32,roof-.10),.73,(0,1,0),p['letter'])
    b.finish('West wharf / chart warehouse, arched reveals and occupied drawing rooms')


def pressworks(p):
    cx,cy,w,d=PRESS
    b=Batch()
    base=FLOOR
    eave=base+6.8
    b.box((cx,cy,base-.15),(w+.3,d+.3,.30),p['sill'])
    for side,wall in enumerate(ring(b,rectangle(cx,cy,w,d))):
        bays=8 if side%2==0 else 4
        bw=wall.span/bays
        wall.box(0,.03,eave-.49,wall.span,.46,.98,p['brickwork'])
        for j in range(bays):
            u=-wall.span*.5+(j+.5)*bw
            opening=bw-.92
            wall.box(u-bw*.5+.23,0,base+3.4,.46,.55,6.8,p['brickwork'])
            wall.box(u+bw*.5-.23,0,base+3.4,.46,.55,6.8,p['brickwork'])
            if side==2 and j==1:
                # The two folded timber doors clear the loading opening.
                for sign in (-1,1):
                    wall.box(u+sign*(opening/2-.21),-.27,base+2.27,.42,.61,4.54,p['green'])
                wall.panel(u,-.14,base+5.17,opening,1.35,p['clear'])
                wall.box(u,0,base+4.5,opening,.19,.12,p['steel'])
                wall.box(u,.49,base+4.75,opening+.66,1.44,.18,p['roof'])
                continue
            wall.box(u,0,base+.61,opening,.42,1.22,p['brickwork'])
            wall.panel(u,-.14,base+3.51,opening,4.59,p['clear'])
            for k in range(1,5):
                wall.box(u+opening*(k/5-.5),0,base+3.51,.06,.12,4.59,p['ink'])
            for z in (2.64,4.22):
                wall.box(u,0,base+z,opening,.12,.069,p['ink'])
            wall.box(u,.14,base+1.22,opening+.25,.57,.12,p['ashlar'])
    # Four northlights share a ridge line with their own glazing bars and
    # weathered standing seams. The sawtooth silhouette reads across the lawn.
    for i in range(4):
        x=cx-w/2+i*w/4
        crest=x+w/4-2.1
        end=x+w/4
        front,back=cy-d/2-.38,cy+d/2+.38
        for u,v,s,t,m in ((x,crest,eave,eave+2.8,p['roof']),
                            (crest,end,eave+2.8,eave,p['clear'])):
            b.face(((u,front,s),(v,front,t),(v,back,t),(u,back,s)),m)
            for q in range(12):
                y=front+(back-front)*q/11
                b.beam((u,y,s+.035),(v,y,t+.035),.047,p['green'],6)
        for y in (cy-d/2,cy+d/2):
            b.face(((x,y,eave),(end,y,eave),(crest,y,eave+2.8)),p['brickwork'])
        b.beam((crest,front,eave+2.80),(crest,back,eave+2.80),.12,p['green'])
        for y in (cy-4.2,cy+4.2):
            # Raised feedboards, paired ink rollers and printed stock in each press bay.
            b.box((x+4.5,y,base+.66),(3.40,1.34,1.32),p['green'])
            for dx in (-.73,.46):
                b.beam((x+4.5+dx,y-.61,base+1.47),(x+4.5+dx,y+.61,base+1.47),.36,p['ink'],16)
            b.box((x+6.31,y,base+1.14),(1.0,1.15,.23),p['paper'])
        b.box((crest,cy,eave-.26),(.29,3,.095),p['milk'])
        area(f'press roof {i+1}',(crest,cy,eave-.32),(x+4.5,cy+2,base+1),2.8,.52,320,(1,.89,.67))
    for size,z,ht in ((2.20,0,3.4),(1.69,3.4,4.8),(1.27,8.2,6.9)):
        b.box((cx-19,cy-7,base+z+ht/2),(size,size,ht),p['brickwork'])
    b.box((cx-19,cy-7,base+15.2),(1.72,1.72,.28),p['ashlar'])
    b.finish('West wharf / four northlights, letterpress floor and exhaust stack')


def garden_walks(p,grade):
    from river_ward.planting import groundcover, sedge, shrub
    from river_ward.waterfront import palette as park_palette

    park=park_palette()
    b=Batch()
    rng=Random(6703)
    # Squared-off granite aprons meet the two thresholds at the same level,
    # with a slight transverse fall at the gravel on the outer edge.
    for cx,cy,w,d in (PRESS,OFFICE):
        edge=cy+d/2
        for j in range(3):
            y=edge+j*1.08
            for i in range(ceil(w/1.5)):
                x=cx-w/2+i*1.5
                end=min(cx+w/2,x+1.493)
                b.box(((x+end)/2,y+.533,FLOOR-.12-j*.024),(end-x,1.065,.24),rng.choice(park['pavers']))
        b.box((cx,cy,FLOOR-.37),(w+.36,d+.33,.65),p['ashlar'])

    def walk_level(x,y):
        h=grade(x,y)
        # Taper short earth shoulders into hard entrance landings.
        for cx,cy,w,d in (OFFICE,PRESS):
            run=hypot(max(0,abs(x-cx)-w/2),y-(cy+d/2+2.9))
            t=max(0,1-run/4)
            h=max(h,h*(1-t)+(FLOOR-.05)*t)
        return h+.020

    for path in PATHS:
        # Use bisected normals at the surveyed bends, sharing the inner and
        # outer corners between successive pieces of paving.
        centres=[]
        for j,(a,c) in enumerate(zip(path,path[1:])):
            steps=ceil(hypot(c[0]-a[0],c[1]-a[1])/.85)
            prev,nxt=path[max(0,j-1)],path[min(len(path)-1,j+2)]
            for i in range(steps):
                t=i/steps
                # Catmull-Rom centre line passes through the foot survey points.
                centres.append(tuple(.5*((2*a[k])+(-prev[k]+c[k])*t+
                    (2*prev[k]-5*a[k]+4*c[k]-nxt[k])*t*t+
                    (-prev[k]+3*a[k]-3*c[k]+nxt[k])*t**3) for k in (0,1)))
        centres.append(path[-1])
        old=None
        for i,(x,y) in enumerate(centres):
            a,c=centres[max(0,i-1)],centres[min(len(centres)-1,i+1)]
            dx,dy=c[0]-a[0],c[1]-a[1]
            length=hypot(dx,dy)
            strip=[]
            for offset in (-1.58,-1.44,0,1.44,1.58):
                xx,yy=x-dy/length*offset,y+dx/length*offset
                if path is PATHS[0] and i==len(centres)-1:
                    yy=quay_edge(xx)+.035
                strip.append((xx,yy,walk_level(xx,yy)+(.012 if abs(offset)>1.5 else 0)))
            if old:
                for j in range(4):
                    m=p['sill'] if j in (0,3) else p['gravel']
                    b.face((old[j],strip[j],strip[j+1],old[j+1]),m)
            old=strip
    b.finish('West wharf / graded garden passages between the quay, press and public street')

    # Spring flowering and grass drifts grow in ribbons along the passage,
    # leaving open grass between the plants and a clear sightline out to water.
    plants=Batch()
    for i,(cx,cy,rx,ry) in enumerate(((-168.7,21.7,4.4,1.4),(-176,32,5.6,1.4),
            (-185,21.5,7.2,2.4),(-187,11.2,4.2,2.1),(-201,10.5,7.1,2.3),
            (-207,5.7,3.8,2.3),(-222,5.7,10.1,1.7),(-241,5.6,5.2,2),
            (-258,1.5,4.5,3.1),(-276,-3.4,7.1,1.8))):
        for j in range(round(rx*ry*6.8)):
            a=rng.uniform(0,2*pi)
            r=rng.random()**.60
            x=cx+r*rx*cos(a)
            y=cy+r*ry*sin(a)+.12*(x-cx)
            if occupies_ground(x,y,.35):
                continue
            z=grade(x,y)-.014
            if j%17==0:
                shrub(plants,rng,x,y,z,rng.uniform(.49,.75),rng.uniform(.38,.73),
                      park['underleaf'],park['blossom'] if i%3==0 else [])
            elif j%3==0:
                groundcover(plants,rng,x,y,z,rng.uniform(.25,.51),.16,park['underleaf'])
            else:
                sedge(plants,rng,x,y,z,rng.uniform(.25,.61),park['grass'],park['seed'],j%5==0)
    plants.finish('West wharf / spiraea, wild ginger and flowering drifts on the park slope')

    grass=Batch()
    foliage=[mat('West wharf / cut turf '+str(i),rgb,.88) for i,rgb in enumerate(
        ((.119,.169,.073),(.144,.190,.091),(.178,.215,.105),(.214,.221,.129),(.249,.235,.150)))]
    for material in foliage:
        nt=material.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        through=nt.nodes.new('ShaderNodeBsdfTranslucent')
        through.inputs['Color'].default_value=material.diffuse_color
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=.36
        nt.links.new(bs.outputs[0],mix.inputs[1])
        nt.links.new(through.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],out.inputs['Surface'])
    # Recently mown grass frays around the edge of the park path. A shallow
    # local mesh gives the foreground real parallax when viewed at shoe level.
    for _ in range(40500):
        x,y=rng.uniform(-198,-131),rng.uniform(11.,43.)
        if occupies_ground(x,y,.065):
            continue
        fade=max(0,min(1,(x+198)/10,(-131-x)/17,(y-11)/7))
        if rng.random() > fade*(.73+.15*sin(x*.92+y*.54)+.09*sin(x*.31-y*1.82)):
            continue
        h=grade(x,y,grass_only=True)
        if h is None:
            continue
        z=h-.006
        for k in range(rng.randrange(4,8)):
            angle=rng.uniform(0,tau)
            ox,oy=rng.uniform(-.074,.074),rng.uniform(-.074,.074)
            width=rng.uniform(.005,.011)
            length=rng.uniform(.029,.090)
            bx,by=x+ox,y+oy
            vx,vy=.64*length*cos(angle),.64*length*sin(angle)
            px,py=width*sin(angle),-width*cos(angle)
            grass.face(((bx-px,by-py,z),(bx+px,by+py,z),
                        (bx+vx+.3*px,by+vy+.3*py,z+.78*length),(bx+vx*1.7,by+vy*1.7,z+length)),
                       rng.choices(foliage,(3,6,5,2,1))[0])
    grass.finish('West wharf / cut turf and bent grass tips at the park entrance')


def edit_park_verge():
    import bmesh
    from math import atan2
    from river_ward.common import S0, X0
    # Turf in the old grade was shaded as a uniform transition material.
    # Its noise follows physical world distances through the curved survey.
    lawn=bpy.data.materials['South Bank / old meadow graded into west park']
    tree=lawn.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    socket=bs.inputs['Base Color']
    previous=socket.links[0].from_socket
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=1460
    noise.inputs['Detail'].default_value=3.2
    tree.links.new(tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'],noise.inputs[0])
    ramp=tree.nodes.new('ShaderNodeValToRGB')
    for stop,t,col in zip(ramp.color_ramp.elements,(.22,.77),((.49,.50,.38,1),(1.23,1.12,.93,1))):
        stop.position,stop.color=t,col
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.82
    tree.links.new(noise.outputs['Fac'],ramp.inputs[0])
    tree.links.new(previous,mix.inputs[1])
    tree.links.new(ramp.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],socket)

    # The earlier park extends into the new passage. Remove the old stems
    # inside the gravel footprint, keeping their separate root clumps elsewhere.
    ob=bpy.data.objects['滨水花境 / mixed sedges and flower spikes']
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    selected=set()
    for vert in bm.verts:
        pos=ob.matrix_world@vert.co
        x=(pos.x-X0)*1000
        if -205<x<-159:
            y=4000*((atan2(pos.z,pos.y)-S0/4+pi)%(2*pi)-pi)
            if any(distance_to_segment(x,y,a,b)<1.78 for a,b in zip(PATHS[0],PATHS[0][1:])):
                selected.add(vert)
    queue=list(selected)
    while queue:
        v=queue.pop()
        for edge in v.link_edges:
            neighbor=edge.other_vert(v)
            if neighbor not in selected:
                selected.add(neighbor)
                queue.append(neighbor)
    bmesh.ops.delete(bm,geom=list(selected),context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()


def apply_west_wharf():
    section('西栈印务与海图栈 / Western wharf')
    p=palette()
    p['gravel']=mat('West wharf / rolled ochre granite fines',(.276,.222,.159),.89,grain=.034)
    p['roof']=mat('West wharf / weathered zinc northlights',(.142,.172,.159),.5,.49,grain=.12)
    from river_ward.surfaces import finish
    finish(p['gravel'],'concrete_floor_02',1.95,.68,(.65,.92),.72)
    edit_park_verge()
    warehouse(p)
    pressworks(p)
    garden_walks(p,ground_reader())
