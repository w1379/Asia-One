"""Buildings and pedestrian lanes behind the retained north-bank levee.

Plots, footings, rooms and roof carpentry are surveyed in metres. The old
library and bridge road retain their original footprints and running surfaces.
"""
from dataclasses import dataclass
import math
from random import Random

import bpy
from mathutils import Vector

from river_ward import approach
from river_ward.common import Batch, far, label, mat, point, section


FLOOR = -3.06


@dataclass(frozen=True)
class Plot:
    name: str
    x: float
    offset: float
    width: float
    depth: float
    use: str

    @property
    def y(self):
        return far(self.x) + self.offset

    @property
    def bearing(self):
        return math.atan((far(self.x+4) - far(self.x-4))/8)

    def xy(self, u, v):
        c, s = math.cos(self.bearing), math.sin(self.bearing)
        return self.x + u*c - v*s, self.y + u*s + v*c

    def local(self, x, y):
        c, s = math.cos(self.bearing), math.sin(self.bearing)
        a, b = x-self.x, y-self.y
        return a*c + b*s, b*c - a*s


PLOTS = (
    Plot('图档库 / Canal archives', -212,78,47,20,'archives'),
    Plot('航工会馆 / Surveyors guild', -32,72,42,20,'guild'),
    Plot('旧净水厂 / Hydraulic gallery', 105,71,46,22,'works'),
    Plot('河岸书舍 / Reading terraces', 168,83,32,18,'reading'),
    Plot('修造场 / Pattern workshops', 228,91,45,22,'workshops'),
    Plot('水务设计所 / Basin design offices', -5,141,34,23,'institute'),
    Plot('测绘事务所 / Soundings bureau', 116,143,36,22,'bureau'),
)


def lane_y(x):
    # The original library projects further towards the levee at its west tip.
    # Bow the lane round its already existing 97 m wide overhanging eave.
    cap = 356.5 + max(-158-x, 0)*.72 + max(x+62, 0)*.72
    return min(far(x)+49, cap)


def occupies_ground(x, y, padding=0):
    """Reserve buildings, entrance aprons, paths and the retained library."""
    for plot in PLOTS:
        u, v = plot.local(x, y)
        if abs(u) < plot.width/2+2+padding and -plot.depth/2-5.7-padding < v < plot.depth/2+2+padding:
            return True
        if abs(x - plot.xy(0,-plot.depth/2)[0]) < 2.6+padding and lane_y(x) < y < plot.y-3:
            # The two rear buildings connect laterally to the bridge road.
            if plot.use not in ('bureau','institute'):
                return True
    if -160-padding<x<-60+padding and 362-padding<y<424+padding:
        return True
    if -237-padding<x<251+padding and abs(y-lane_y(x))<2.2+padding:
        return True
    for plot in PLOTS[-2:]:
        x0, y0 = plot.xy(0,-plot.depth/2-4.5)
        if min(x0,45)-padding<=x<=max(x0,45)+padding and abs(y-y0)<2.3+padding:
            return True
    return False


def brick_material():
    wall = mat('North quay / fired face brick',(.34,.128,.062),.84)
    nt = wall.node_tree
    if not nt.nodes.get('Flemish bond'):
        uv = nt.nodes.new('ShaderNodeTexCoord')
        bricks = nt.nodes.new('ShaderNodeTexBrick')
        bricks.name = 'Flemish bond'
        for name, value in [('Color1',(.32,.128,.068,1)),('Color2',(.176,.069,.045,1)),
                            ('Mortar',(.264,.223,.165,1)),('Scale',1.),('Mortar Size',.005),
                            ('Mortar Smooth',.8),('Brick Width',.316),('Row Height',.093)]:
            bricks.inputs[name].default_value = value
        nt.links.new(uv.outputs['UV'],bricks.inputs['Vector'])
        shader = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        nt.links.new(bricks.outputs['Color'], shader.inputs['Base Color'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.invert = True
        bump.inputs['Strength'].default_value = .28
        bump.inputs['Distance'].default_value = .000003
        nt.links.new(bricks.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],shader.inputs['Normal'])
    return wall


def palette():
    colors = {
        'limestone':((.51,.455,.345),.74,.01), 'sand':((.365,.323,.253),.81,.02),
        'granite':((.226,.244,.229),.81,.02), 'soffit':((.45,.40,.315),.87,0),
        'concrete':((.32,.356,.330),.80,.01), 'copper':((.105,.197,.161),.43,.55),
        'metal':((.066,.091,.091),.43,.62),'zinc':((.15,.185,.18),.53,.64),
        'timber':((.315,.189,.093),.60,.01),'slate':((.077,.103,.113),.66,.18),
        'linen':((.49,.398,.285),.83,.01), 'paper':((.57,.513,.398),.77,.01),
        'blue':((.082,.177,.191),.66,.05),'plum':((.270,.121,.078),.75,.02),
    }
    p = {k:mat('North quay / '+k,c,r,m,grain=.052 if k in ('limestone','sand','concrete') else 0)
         for k,(c,r,m) in colors.items()}
    p['brick'] = brick_material()
    p['glass'] = next(m for m in bpy.data.materials if 'Evening / insulated glass' in m.name)
    p['lamp'] = mat('North quay / lit opal', (1,.74,.415),.46,emission=2.9)
    p['cool_lamp'] = mat('North quay / lit milk glass', (.955,.90,.79),.46,emission=2.65)
    p['black'] = mat('North quay / desk equipment',(.034,.041,.042),.51)
    return p


class Building:
    """Keep facade geometry in building axes until the drum projection."""
    def __init__(self,plot,p):
        self.plot, self.p = plot, p
        self.batch = Batch()
        self.rooms = self.lit = 0

    def box(self,u,v,z,w,d,h,material):
        self.batch.box((u,v,z),(w,d,h),self.p[material])

    def face(self,points,material):
        self.batch.face(points,self.p[material])

    def beam(self,a,b,r,material,sides=6):
        self.batch.beam(a,b,r,self.p[material],sides)

    def world(self,u,v,z):
        return (*self.plot.xy(u,v),FLOOR+z)

    def lamp(self,tag,origin,target,power,size,warm=True):
        name = 'North quay / '+self.plot.name.split(' / ')[1]+' / '+tag
        data = bpy.data.lights.new(name,'AREA')
        data.color = (1,.735,.475) if warm else (.93,.90,.80)
        data.energy = power
        data.shape = 'DISK'
        data.size = size*.001
        o = bpy.data.objects.new(name,data)
        section().objects.link(o)
        o.location = point(*self.world(*origin))
        o.rotation_euler = (point(*self.world(*target))-o.location).to_track_quat('-Z','Y').to_euler()
        o.visible_volume_scatter = False

    def nameplate(self,text,english,v,z,size):
        at = self.world(0,v,z)
        bearing = self.plot.bearing
        normal = (math.sin(bearing),-math.cos(bearing),0)
        label(self.plot.name+' / inscription',text,at,size,normal,self.p['limestone'])
        label(self.plot.name+' / English',english,self.world(0,v,z-size*.78),size*.33,normal,self.p['sand'])

    def finish(self):
        local = self.batch.vertices
        self.batch.vertices = [self.world(*q) for q in local]
        obj = self.batch.finish(self.plot.name)
        # Real-scale face brick should run along the facade whichever way this
        # block meets the street. UV coordinates also keep its bed joints level.
        if self.p['brick'] in self.batch.slots:
            mesh = obj.data
            uv = mesh.uv_layers.new(name='Bond in metres')
            arr = [(0.,0.)]*len(mesh.loops)
            idx = self.batch.slots[self.p['brick']]
            for poly in mesh.polygons:
                if poly.material_index!=idx: continue
                i,j,k = tuple(poly.vertices)[:3]
                normal = (Vector(local[j])-Vector(local[i])).cross(Vector(local[k])-Vector(local[i]))
                axis = 0 if abs(normal.y)>abs(normal.x) else 1
                for loop in poly.loop_indices:
                    q = local[mesh.loops[loop].vertex_index]
                    arr[loop] = (q[axis],q[2])
            uv.uv.foreach_set('vector',[v for xy in arr for v in xy])
        obj['North quay uses'] = self.plot.use
        obj['Facade rooms'],obj['Operating rooms'] = self.rooms,self.lit
        return obj


class Wall:
    """Coordinates along a facade, positive outwards."""
    def __init__(self,b,side,w,d):
        self.b,self.side = b,side
        self.span = w if side%2==0 else d
        self.end = (d if side%2==0 else w)/2

    def pt(self,t,v,z):
        v += self.end
        return ((t,-v,z),(v,t,z),(-t,v,z),(-v,-t,z))[self.side]

    def box(self,t,v,z,w,d,h,key):
        if self.side%2: w,d = d,w
        self.b.box(*self.pt(t,v,z),w,d,h,key)

    def face(self,t0,t1,v,lo,hi,key):
        self.b.face([self.pt(t,v,z) for t,z in ((t0,lo),(t1,lo),(t1,hi),(t0,hi))],key)


def workspace(w,t,width,z,h,lit,seed,office=False):
    """Light falls on the rear wall, tables and shades, behind sheet glass."""
    b = w.b
    rng = Random(seed)
    depth = 2.55
    b.rooms += 1
    wall_color = rng.choice(('linen','sand','soffit','blue'))
    w.box(t,-depth,z+h*.46,width,.16,h*.91,wall_color)
    w.box(t+width*.48,-depth/2,z+h*.47,.13,depth,h*.91,'soffit')
    w.box(t,-1.25,z+.78,min(2.12,width*.7),.74,.085,'timber')
    for leg in (-.65,.65):
        w.box(t+leg,-1.25,z+.37,.09,.51,.72,'metal')
    if office:
        w.box(t,-1.39,z+1.04,.62,.09,.41,'black')
        w.box(t+.46,-1.87,z+.70,.47,.08,.43,'blue')
    else:
        w.box(t,-depth+.25,z+1.57,width*.77,.39,.085,'timber')
        for k in range(6):
            w.box(t-width*.31+.37*k,-depth+.24,z+1.81,.27,.26,.40,rng.choice(('linen','plum','blue','paper')))
    if lit:
        b.lit += 1
        w.box(t,-1.04,z+h-.34,min(1.5,width*.60),.26,.072,'lamp')
        b.lamp(f'room {b.rooms}',w.pt(t,-1.24,z+h-.43),w.pt(t,-depth,z+1.05),
               .000074 if office else .000094,1.15,warm=(seed%5!=2))
    if seed%5==1:
        w.box(t,-.21,z+h-.47,width-.22,.044,.51,'linen')
    w.face(t-width/2,t+width/2,.012,z+.08,z+h-.06,'glass')
    w.box(t,0,z+h*.52,.061,.115,h-.07,'metal')
    w.box(t,0,z+h*.69,width,.115,.07,'metal')


def entry(w,t,width,z,h):
    # Side lights and a pair of pivot leaves open to an actual clear vestibule.
    clear = min(2.62,width-.46)
    top = min(2.72,h-.35)
    w.box(t,-2.88,z+h*.50,width,.16,h,'blue')
    w.box(t-width*.36,-2.65,z+1.51,.81,.075,.69,'paper')
    w.box(t,-1.35,z+.012,width,3.32,.065,'granite')
    for side in (-1,1):
        w.box(t+side*width*.50,-1.29,z+h*.50,.15,2.68,h,'limestone')
        w.box(t+side*.50*clear,-.33,z+top*.50,.094,.13,top,'metal')
        w.box(t+side*.31,-.21,z+1.15,.05,.085,.52,'copper')
        w.box(t+side*clear*.25,-.34,z+.23,clear*.50-.07,.073,.31,'zinc')
    w.face(t-width/2,t+width/2,-.35,z+.07,z+h-.015,'glass')
    w.box(t,-.29,z+top*.5,.065,.12,top,'metal')
    w.box(t,-.30,z+top,width,.16,.11,'metal')


def storey(b,w,d,z,h,bays,key,seed,ground=False,office=False):
    for side in range(4):
        wall = Wall(b,side,w,d)
        n = bays if side%2==0 else max(3,round(bays*d/w))
        pitch = wall.span/n
        for i in range(n):
            t = -wall.span/2+(i+.5)*pitch
            pier = (.66 if key=='brick' else .48) if not ground else .50
            # Continuous deep reveals and actual wall below each window.
            wall.box(t-pitch/2+.5*pier,-.08,z+h*.5,pier,.53,h,key)
            portal = ground and side==0 and i in ({n//2} if n%2 else {n//2-1,n//2})
            sill = .055 if portal else (.13 if ground else .78)
            head = .62 if key=='brick' else .39
            wall.box(t+pier*.5,-.12,z+sill*.5,pitch-pier,.44,sill,key)
            wall.box(t+pier*.5,-.13,z+h-head*.5,pitch-pier,.48,head,key)
            opening = pitch-pier
            wall.box(t+pier*.5,.088,z+sill,opening+.17,.47,.13,'sand' if key=='brick' else 'zinc')
            wall.box(t+pier*.5,-.03,z+h-head,opening,.23,.11,'metal')
            bayseed = seed+100*side+i
            lit = (bayseed%9 in (0,3,4) if side==0 else bayseed%13 in (0,2))
            if portal:
                entry(wall,t+pier*.5,opening,z+sill,h-head-sill)
            else:
                workspace(wall,t+pier*.5,opening,z+sill,h-head-sill,lit,bayseed,office)
            if office and side in (0,1) and not ground:
                wall.box(t-pitch/2+.52*pier,.42,z+h*.50,.16,1.04,h-.22,'copper')
    b.box(0,0,z+h-.08,w+.34,d+.34,.22,'limestone' if key=='brick' else 'concrete')


def roof_edge(b,w,d,z,key):
    for side in range(4):
        wall = Wall(b,side,w,d)
        wall.box(0,-.09,z+.30,wall.span,.23,.60,key)
        wall.box(0,-.09,z+.63,wall.span+.14,.35,.09,'zinc')


def lantern(b,u,v,w,d,z,rise):
    """A long monitor with visible clerestories, timber ties and folded roof."""
    for side in (-1,1):
        y = v+side*d*.34
        b.face([(u-w/2,y,z),(u+w/2,y,z),(u+w/2,y,z+rise*.53),(u-w/2,y,z+rise*.53)],'glass')
        for k in range(max(3,round(w/1.65))+1):
            n=max(3,round(w/1.65))
            b.box(u-w/2+w*k/n,y,z+rise*.27,.095,.15,rise*.54,'metal')
        b.face([(u-w*.51,v+side*d*.51,z+rise*.50),(u+w*.51,v+side*d*.51,z+rise*.50),
                (u+w*.51,v,z+rise),(u-w*.51,v,z+rise)],'copper')
        b.box(u,y,z+.04,w,.17,.17,'timber')
    for end in (-1,1):
        x = u+end*w/2
        b.face([(x,v-d*.34,z),(x,v+d*.34,z),(x,v+d*.34,z+rise*.55),
                (x,v,z+rise),(x,v-d*.34,z+rise*.55)],'zinc')
    b.box(u,v,z+rise,w*1.02,.21,.12,'zinc')


def tiled_ground(b):
    w,d = b.plot.width,b.plot.depth
    b.box(0,-1.8,-.37,w+3.6,d+7.4,.70,'granite')
    # Wide stone thresholds and a band marking the change to the old lawn.
    for i in range(math.ceil(w/2.8)):
        pitch = w/math.ceil(w/2.8)
        for j in range(3):
            b.box(-w/2+(i+.5)*pitch,-d/2-.8-j*1.53,-.015,
                  pitch-.025,1.50,.055,'sand' if (i+j)%7 else 'granite')
    b.box(0,0,.05,w+.36,d+.36,.17,'granite')


def gallery(b):
    """A pump house with a nave, glazed iron windows and two end gables."""
    w,d = b.plot.width,b.plot.depth
    tiled_ground(b)
    tall=10.6
    for side in range(4):
        wall = Wall(b,side,w,d)
        n = 7 if side%2==0 else 3
        pitch=wall.span/n
        spring=5.01
        r=(pitch-1.27)/2
        for i in range(n):
            t=-wall.span/2+(i+.5)*pitch
            door = side==0 and i==n//2
            sill=.10 if door else 1.13
            wall.box(t-pitch/2+.31,-.15,tall/2,.62,.74,tall,'brick')
            wall.box(t+pitch/2-.31,-.15,tall/2,.62,.74,tall,'brick')
            wall.box(t,0,sill/2,2*r,.43,sill,'brick')
            wall.box(t,.14,sill,2*r+.23,.72,.16,'limestone')
            pts=[wall.pt(t-r,-.17,sill),wall.pt(t+r,-.17,sill)]
            for j in range(17):
                a=math.pi*j/16
                pts.append(wall.pt(t+r*math.cos(a),-.17,spring+r*math.sin(a)))
            b.face(pts,'glass')
            for j in range(16):
                a=math.pi*j/16
                a1=math.pi*(j+1)/16
                def arc(theta,rad,v):
                    return wall.pt(t+rad*math.cos(theta),v,spring+rad*math.sin(theta))
                # Masonry above each separate radial stone avoids a solid wall behind glass.
                b.face([arc(a,r+.29,-.03),arc(a1,r+.29,-.03),
                        wall.pt(t+(r+.29)*math.cos(a1),-.03,tall),wall.pt(t+(r+.29)*math.cos(a),-.03,tall)],'brick')
                b.face([arc(a+.002,r,.14),arc(a1-.002,r,.14),
                        arc(a1-.002,r+.30,.14),arc(a+.002,r+.30,.14)],'limestone')
                b.face([arc(a,r,.14),arc(a1,r,.14),arc(a1,r,-.19),arc(a,r,-.19)],'sand')
            for j in (-2,-1,0,1,2):
                dx=j*r/3
                ht=spring+math.sqrt(r*r-dx*dx)-sill
                wall.box(t+dx,-.105,sill+ht/2,.067,.102,ht,'metal')
            for height in ([2.4,4.47] if door else [2.89,4.51]):
                wall.box(t,-.115,height,r*2,.11,.073,'metal')
            if door:
                for sign in (-1,1):
                    wall.box(t+sign*.29,.01,1.13,.047,.075,.55,'copper')
                    wall.box(t+sign*.78,-.11,.29,1.43,.07,.30,'zinc')
            for theta in (math.pi/4,math.pi/2,math.pi*3/4):
                b.beam(wall.pt(t,-.109,spring),wall.pt(t+r*math.cos(theta),-.109,spring+r*math.sin(theta)),.049,'metal')
            wall.box(t,-.125,spring,2*r,.112,.084,'metal')
            if side==0:
                wall.box(t,-6.9,3.25,pitch-.51,.25,6.1,'soffit' if i%3 else 'blue')
                if not door:
                    wall.box(t,-4.0,.59,2.52,1.23,1.18,'slate')
                    x0=wall.pt(t,-4.0,1.65); x1=wall.pt(t,-4.0,2.47)
                    b.beam(x0,x1,.65,'copper',18)
                    b.beam(wall.pt(t-.89,-4.0,1.78),wall.pt(t+.89,-4.0,1.78),.19,'metal',12)
                wall.box(t,-3.35,7.44,.65,.65,.18,'lamp')
                b.lamp('display '+str(i),wall.pt(t,-3.4,7.32),wall.pt(t,-5.6,1.40),.00048,1.18)
                b.lit += 1
                b.rooms += 1
        wall.box(0,.05,8.65,wall.span+.10,.75,.23,'limestone')
        wall.box(0,0,tall-.12,wall.span+.30,.86,.26,'copper')
    wall=Wall(b,0,w,d)
    # Dark stone name band behind restrained porcelain letters over the entrance.
    wall.box(0,.27,8.27,5.8,.38,1.09,'slate')
    b.nameplate('北 岸 水 工 馆','HYDRAULIC GALLERY',-d/2-.48,8.40,.53)
    for sign in (-1,1):
        b.face([(-w*.51,sign*d*.53,tall),(w*.51,sign*d*.53,tall),
                (w*.51,0,tall+2.45),(-w*.51,0,tall+2.45)],'zinc')
        x=sign*w/2
        b.face([(x,-d*.5,tall),(x,d*.5,tall),(x,0,tall+2.45)],'brick')
    lantern(b,-2,0,w*.71,5.8,tall+2.05,1.83)
    for u in (-w*.41,-w*.21,0,w*.21,w*.41):
        b.beam((u,-d*.48,9.52),(u,d*.48,9.52),.115,'timber')
        for sign in (-1,1):
            b.beam((u,sign*d*.48,9.52),(u,0,12.16),.12,'timber')
    # A retained flue and its corbelled cap mark the old plant from the water.
    u,v = w*.35,d*.37
    b.box(u,v,tall+2.6,1.70,1.83,8.0,'brick')
    b.box(u,v,tall+6.48,1.98,2.08,.42,'limestone')
    b.box(u,v,tall+6.79,1.59,1.72,.28,'slate')


def public_block(b,seq):
    plot=b.plot
    w,d=plot.width,plot.depth
    tiled_ground(b)
    is_office=plot.use in ('bureau','institute')
    layouts={
        'archives':(3,'brick',8), 'guild':(3,'limestone',7),
        'reading':(2,'timber',6), 'workshops':(2,'brick',7),
        'bureau':(7,'concrete',7),'institute':(8,'sand',6)}
    floors,key,bays=layouts[plot.use]
    z=0
    for floor in range(floors):
        ht=4.35 if floor==0 else (3.65 if is_office else 3.84)
        # Offices rise from a three-storey street wing and step back again
        # at the executive floor. The reading room has a deep open terrace.
        if floor in (3,6) and is_office:
            roof_edge(b,w,d,z,'concrete')
            w,d=w*(.78 if floor==3 else .84),d*(.87 if floor==3 else .85)
            bays=max(4,bays-1)
        if floor==1 and plot.use=='reading':
            roof_edge(b,w,d,z,'timber')
            w,d=w*.81,d*.68
        b.box(0,0,z+.025,w,d,.18,'concrete')
        storey(b,w,d,z,ht,bays,key,40*seq+13*floor,ground=floor==0,office=is_office)
        z+=ht
    roof_edge(b,w,d,z,'brick' if key=='brick' else 'concrete')
    if plot.use in ('archives','workshops'):
        n=2 if plot.use=='archives' else 3
        for j in range(n):
            lantern(b,0,(j-(n-1)*.5)*d/n,w*.84,d/n*.88,z+.49,2.35 if n==2 else 1.76)
    elif plot.use=='reading':
        lantern(b,-1,0,w*1.10,d*1.10,z+.45,2.43)
    elif plot.use=='guild':
        # The granite stair lantern crowns the river-facing council chamber.
        b.box(-w*.32,0,z+1.60,7.7,8.4,3.20,'sand')
        for j in range(9):
            b.box(-w*.32-3.41+j*.85,-4.25,z+1.78,.65,.15,2.25,'metal')
        lantern(b,-w*.32,0,8.50,8.9,z+3.21,2.28)
    else:
        b.box(w*.07,d*.05,z+1.22,w*.64,d*.52,2.45,'metal')
        for j in range(11):
            b.box(w*.07,d*.05-d*.265,z+.24+j*.195,w*.65,.37,.083,'zinc')
        b.box(w*.07,d*.05,z+2.50,w*.72,d*.57,.22,'copper')
    # Sheltered entries have pavement to both sides and a clear path through the centre.
    full_w,full_d=plot.width,plot.depth
    canopy = full_w*.83 if plot.use=='reading' else min(12.3,full_w*.50)
    b.box(0,-full_d/2-1.47,3.36,canopy,3.51,.24,'copper' if key!='brick' else 'metal')
    for side in (-1,1):
        b.box(side*(canopy/2-.32),-full_d/2-2.76,1.62,.23,.24,3.24,'metal')
    b.lamp('entry', (0,-full_d/2-1.75,3.21),(0,-full_d/2-3.0,.12),.00025,1.14)


def library(p):
    # This retained 90 m library has a blind plank front just above the original
    # meadow. Its loggia occupies the space between the old fins and a new low eave.
    x,y = -110,395.07
    b=Batch()
    front=y-29.3
    b.box((x,front-.6,-3.18),(95.2,6.4,.37),p['granite'])
    b.box((x,front-.4,1.31),(95.5,6.0,.35),p['timber'])
    b.box((x,front-.4,1.56),(96.1,6.32,.16),p['copper'])
    for i in range(17):
        u=x-46.1+i*5.76
        b.box((u,front-2.72,-.95),(.29,.32,4.21),p['metal'])
        if i%3==0 and i!=0:
            b.box((u-1.7,front-.42,-2.59),(2.8,.68,.11),p['timber'])
            for dx in (-1,1):
                b.box((u-1.7+dx,front-.42,-2.79),(.22,.55,.38),p['granite'])
    for j in range(4):
        u=x-33+j*21.8
        for sign in (-1,1):
            b.face([(u-7,y+sign*4.6,9.90),(u+7,y+sign*4.6,9.90),
                    (u+7,y,12.30),(u-7,y,12.30)],p['copper'])
            b.box((u,y+sign*3.90,9.57),(13.9,.15,.70),p['metal'])
            for sl in range(10):
                b.box((u-6.40+sl*1.43,y+sign*4.0,9.64),(1.29,.085,.44),p['blue'])
            b.face([(u+sign*7,y-4.5,9.90),(u+sign*7,y+4.5,9.90),
                    (u+sign*7,y,12.30)],p['zinc'])
    return b.finish('旧滨水图书馆 / public reading loggia and roof lights')


def path(b,points,width,p):
    # Short tessellated chords conform to the curved drum at walking grade.
    pts=[]
    for a,c in zip(points,points[1:]):
        n=max(1,math.ceil(math.dist(a,c)/3))
        pts.extend(tuple(t+(v-t)*i/n for t,v in zip(a,c)) for i in range(n))
    pts.append(points[-1])
    previous=None
    for idx,(x,y,z) in enumerate(pts):
        a,c=pts[max(0,idx-1)],pts[min(len(pts)-1,idx+1)]
        dx,dy=c[0]-a[0],c[1]-a[1]
        L=math.hypot(dx,dy)
        ring=[(x-dy/L*o,y+dx/L*o,z) for o in (-width/2,-width/2+.20,width/2-.20,width/2)]
        if previous is not None:
            for k in range(3):
                b.face((previous[k],ring[k],ring[k+1],previous[k+1]),p['sand' if k==1 else 'granite'])
            for k in (0,3):
                a0,c0=previous[k],ring[k]
                b.face((a0,c0,(*c0[:2],-3.75),(*a0[:2],-3.75)),p['granite'])
        previous=ring


def circulation(p):
    b=Batch()
    z=FLOOR-.025
    # Walk only to the edge of the existing bridge road on each side. Its
    # actual as-built shoulder and variable grade determine each endpoint.
    for sign,limit in ((-1,-237),(1,251)):
        def edge(yy):
            r,w=approach.widths(yy)
            return approach.axis(yy)+sign*(r+w)
        x=40+sign*10
        for _ in range(5):
            x=edge(lane_y(x))
        endz=approach.grade(lane_y(x))+approach.lift(lane_y(x))+.012
        span=abs(x-limit)
        n=math.ceil(span/3)
        pts=[]
        for j in range(n+1):
            u=limit+(x-limit)*j/n
            q=max(0.,1-abs(u-x)/40)
            pts.append((u,lane_y(u),z+(endz-z)*q*q*(3-2*q)))
        path(b,pts,3.5,p)
    for plot in PLOTS:
        x,y=plot.xy(0,-plot.depth/2-4.9)
        if plot.use in ('bureau','institute'):
            yy=y
            r,w=approach.widths(yy)
            xx=approach.axis(yy)+(1 if x>45 else -1)*(r+w)
            path(b,[(x,y,z+.01),(xx,yy,approach.grade(yy)+approach.lift(yy)+.012)],3.20,p)
        else:
            path(b,[(x,lane_y(x),z+.014),(x,y,z+.014)],3.32,p)
    path(b,[(-112,lane_y(-112),z+.016),(-112,363.3,z+.016)],3.82,p)
    return b.finish('北岸滨河里 / archive lane and shared entrance courts')


def apply_north_bank_buildings():
    if bpy.data.objects.get(PLOTS[0].name):
        raise ValueError('Build the north-bank quarter once on the unmodified twilight survey.')
    section('北岸滨河里 / North Bank')
    p=palette()
    for i,plot in enumerate(PLOTS):
        b=Building(plot,p)
        if plot.use=='works':
            gallery(b)
        else:
            public_block(b,i)
        b.finish()
    library(p)
    circulation(p)
    print('NORTH BANK BUILDINGS',len(PLOTS),'new civic buildings and the retained library',flush=True)
