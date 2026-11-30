"""Tern 07, an electric waterjet launch for the Luyin waterfront film.

build(parent) expects a waterline transform in the scene's kilometre convention.
Local +X is the bow, +Y port and +Z up. All authored station offsets are metres.
"""
from math import cos, pi, sin
import random

import bpy
from mathutils import Vector


def finish(name, colour, roughness, metal=0, emission=0):
    mat = bpy.data.materials.new('Tern / ' + name)
    mat.diffuse_color = (*colour, 1)
    mat.use_nodes = True
    bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for key, value in [('Base Color', (*colour, 1)), ('Roughness', roughness),
                       ('Metallic', metal), ('Emission Color', (*colour, 1)),
                       ('Emission Strength', emission)]:
        bs.inputs[key].default_value = value
    return mat


class Yard:
    def __init__(self, parent):
        self.collection = bpy.data.collections.new('Tern 07 | launch and wake')
        parent.users_collection[0].children.link(self.collection)
        self.root = bpy.data.objects.new('Tern / boatyard metre datum', None)
        self.collection.objects.link(self.root)
        self.root.empty_display_size = 1
        self.root.parent = parent
        self.root.scale = (.001,) * 3

    def attach(self, name, data):
        obj = bpy.data.objects.new('Tern / ' + name, data)
        self.collection.objects.link(obj)
        obj.parent = self.root
        return obj

    def mesh(self, name, verts, faces, mats, indices=None, smooth=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        for mat in mats:
            mesh.materials.append(mat)
        for i, poly in enumerate(mesh.polygons):
            poly.material_index = indices[i] if indices else 0
            poly.use_smooth = smooth
        return self.attach(name, mesh)

    def tube(self, name, points, radius, mat):
        data = bpy.data.curves.new(name, 'CURVE')
        data.dimensions = '3D'
        data.resolution_u = 1
        data.bevel_depth = radius
        data.bevel_resolution = 2
        data.use_fill_caps = True
        s = data.splines.new('POLY')
        s.points.add(len(points) - 1)
        for p, co in zip(s.points, points):
            p.co = (*co, 1)
        data.materials.append(mat)
        return self.attach(name, data)

    def box(self, name, center, size, mat, bevel=0):
        verts = [(x * size[0] / 2, y * size[1] / 2, z * size[2] / 2)
                 for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        obj = self.mesh(name, verts, [(0,2,3,1),(4,5,7,6),(0,1,5,4),
                                      (2,6,7,3),(0,4,6,2),(1,3,7,5)], [mat])
        obj.location = center
        if bevel:
            mod = obj.modifiers.new('Routed edges', 'BEVEL')
            mod.width = bevel
            mod.segments = 3
            obj.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
        return obj

    def label(self, name, body, center, size, mat, rotation=0):
        data = bpy.data.curves.new(name, 'FONT')
        data.body = body
        data.size = size
        data.space_character = 1.12
        data.align_x = 'CENTER'
        data.align_y = 'CENTER'
        data.materials.append(mat)
        obj = self.attach(name, data)
        obj.location = center
        obj.rotation_euler.z = rotation
        return obj

    def oval(self, name, centre, radii, mat):
        verts = []
        faces = []
        for row in range(13):
            a = pi * row / 12
            for j in range(18):
                b = j*2*pi/18
                verts.append((centre[0]+radii[0]*sin(a)*cos(b),
                              centre[1]+radii[1]*sin(a)*sin(b),
                              centre[2]+radii[2]*cos(a)))
                if row:
                    k=(row-1)*18
                    j2=(j+1)%18
                    faces.append((k+j,k+18+j,k+18+j2,k+j2))
        return self.mesh(name,verts,faces,[mat],smooth=True)


def fair(stations):
    """Subdivide the loft along its length while preserving each design station."""
    refined=[]
    for i in range(len(stations)-1):
        a,b,c,d=(stations[max(0,min(j,len(stations)-1))] for j in (i-1,i,i+1,i+2))
        for t in (0,.25,.5,.75):
            row=[b[0]+(c[0]-b[0])*t]
            for k in range(1,len(b)):
                m0=(c[k]-a[k])/(c[0]-a[0])*(c[0]-b[0])
                m1=(d[k]-b[k])/(d[0]-b[0])*(c[0]-b[0])
                row.append((2*t**3-3*t*t+1)*b[k]+(t**3-2*t*t+t)*m0
                           +(-2*t**3+3*t*t)*c[k]+(t**3-t*t)*m1)
            refined.append(row)
    return refined+[stations[-1]]


def loft(yard, name, rings, mats, assignment):
    n = len(rings[0])
    verts = [co for ring in rings for co in ring]
    faces, ids = [], []
    for j in range(len(rings) - 1):
        for k in range(n):
            kn = (k + 1) % n
            faces.append((j*n+k, j*n+kn, (j+1)*n+kn, (j+1)*n+k))
            ids.append(assignment[k])
    faces.extend([tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))])
    ids.extend([0, 0])
    obj=yard.mesh(name, verts, faces, mats, ids,smooth=True)
    for edge in obj.data.edges:
        i,j=edge.vertices
        if i % n==j % n or max(i,j)<n or min(i,j)>=len(verts)-n:
            edge.use_edge_sharp=True
    return obj


def build(parent):
    yard = Yard(parent)
    porcelain = finish('warm pearl marine enamel', (.77,.76,.63), .26, .30)
    enamel = finish('deep petrol enamel', (.016,.099,.105), .235, .36)
    orange = finish('vermilion rescue lacquer', (.78,.092,.023), .29, .22)
    glass = finish('smoked laminated windshield', (.024,.086,.104), .149, .41)
    gt=glass.node_tree
    coat=next(n for n in gt.nodes if n.type == 'BSDF_PRINCIPLED')
    coat.inputs['Coat Weight'].default_value=.65
    tint=gt.nodes.new('ShaderNodeBsdfTransparent')
    tint.inputs['Color'].default_value=(.62,.78,.81,1)
    tint.location=(-130,-180)
    facing=gt.nodes.new('ShaderNodeLayerWeight')
    facing.location=(-540,90)
    facing.inputs['Blend'].default_value=.40
    strength=gt.nodes.new('ShaderNodeMath')
    strength.operation='MULTIPLY_ADD'
    strength.inputs[1].default_value=.79
    strength.inputs[2].default_value=.21
    strength.location=(-300,100)
    mix=gt.nodes.new('ShaderNodeMixShader')
    mix.location=(310,50)
    gt.links.new(facing.outputs['Fresnel'],strength.inputs[0])
    gt.links.new(strength.outputs[0],mix.inputs[0])
    gt.links.new(tint.outputs[0],mix.inputs[1])
    gt.links.new(coat.outputs[0],mix.inputs[2])
    gt.links.new(mix.outputs[0],next(n for n in gt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
    graphite = finish('ribbed graphite elastomer', (.028,.037,.040), .51)
    silver = finish('satin stainless', (.56,.60,.59), .235, .78)
    wood = finish('oiled cork decking', (.32,.161,.068), .57)
    lamp = finish('warm marine running lights', (1,.73,.40), .21, .12, 2.8)
    port = finish('port red lens', (.95,.025,.016),.2,.16,3.5)
    star = finish('starboard green lens', (.015,.81,.38),.2,.16,3.5)

    # Station, sheer half-beam, bulwark height. A hard chine turns spray out
    # from the shoulders. Material boundaries follow the actual hull sections.
    stations = [(-7.15,1.71,.86),(-6.78,1.98,1.04),(-5.60,2.13,1.10),
                (-3.8,2.21,1.14),(-1.7,2.235,1.16),(.6,2.21,1.20),
                (2.3,2.11,1.25),(3.8,1.91,1.30),(5.1,1.53,1.39),
                (6.3,1.02,1.49),(7.27,.48,1.58),(7.89,.038,1.65)]
    rings = []
    stations=fair(stations)
    for x,w,h in stations:
        bow = max(0,(x-4)/3.89)
        profile = [(0,-.63+1.45*bow),(.75*w,-.30+1.46*bow),(.91*w,.05+1.31*bow),
                   (.99*w,h-.47),(.99*w,h-.35),(w,h-.23),(w,h-.17),(.992*w,h),
                   (.91*w,h+.065),(0,h+.09)]
        profile += [(-y,z) for y,z in reversed(profile[1:-1])]
        rings.append([(x,y,z) for y,z in profile])
    bands = [4,4,1,1,2,3,0,0,0]
    loft(yard,'01 / planing hull, chine and rubbing strake',rings,
         [porcelain,enamel,orange,graphite,graphite],bands+bands[::-1])
    for s in (-1,1):
        yard.tube('gunwale brightwork',[(x,s*w*.992,h+.012) for x,w,h in stations],.032,silver)

    # Panoramic cabin, raked front and a cantilevered roof with painted brow.
    # Order around each YZ cross section agrees with the port side of the hull.
    cabin = [(-4.73,1.16,1.74),(-4.24,1.55,2.28),(-3.39,1.63,2.72),
             (-2.45,1.65,2.89),(.2,1.63,2.89),(1.53,1.60,2.79),
             (2.58,1.46,2.49),(3.62,1.23,1.94),(4.17,.94,1.53)]
    def cabin_ring(x,w,h):
        base=1.24+max(0,x)*.025
        return [(x,0,base),(x,w,base),(x,1.007*w,base+.15),
                (x,.978*w,base+.24),(x,.79*w,h-.10),(x,.71*w,h),
                (x,0,h+.075),(x,-.71*w,h),(x,-.79*w,h-.10),
                (x,-.978*w,base+.24),(x,-1.007*w,base+.15),(x,-w,base)]
    cabrings = [cabin_ring(*a) for a in cabin]
    loft(yard,'02 / wraparound pilot salon',[cabin_ring(*a) for a in fair(cabin)],[enamel,orange,porcelain,glass],
         [0,0,1,3,3,3,3,3,3,1,0,0])
    # Individual structural glazing bars. Forward panes remain unbroken.
    for j in (0,2,4,5,8):
        ring=cabrings[j]
        yard.tube('glazing mullion',ring[3:10],.037 if j in (0,8) else .029,graphite)
    for s in (-1,1):
        yard.tube('polished window sill',[(x,s*w*.978,1.49+max(0,x)*.025)
                                          for x,w,h in cabin],.024,silver)
    roof = [(-3.67,.82,2.64),(-3.35,1.24,2.80),(-2.47,1.39,2.97),
            (-.1,1.38,2.98),(.73,1.29,2.94),(1.20,1.13,2.89)]
    def roof_section(x,w,z):
        return [(x,0,z-.14),(x,w,z-.09),(x,w,z),(x,.90*w,z+.055),
                (x,0,z+.095),(x,-.90*w,z+.055),(x,-w,z),(x,-w,z-.09)]
    loft(yard,'03 / sandwich roof over tinted glass', [roof_section(*r) for r in fair(roof)],
         [graphite,orange,porcelain],[0,1,2,2,2,2,1,0])
    for s in (-1,1):
        yard.tube('roofline aluminium extrusion',[(x,s*w,z+.002) for x,w,z in roof],.018,silver)
    yard.box('lid of ventilation plenum',(-2.62,0,3.034),(.86,1.22,.12),enamel,.055)
    for i in range(9):
        yard.box('plenum louvre',(-2.95+i*.078,0,3.099),(.039,1.02,.020),graphite,.008)
    yard.label('fleet number / roof','07',(-1.05,0,3.113),1.04,enamel,-pi/2)
    # Navigation desk, instrument glass and four seats can be seen through
    # the two forward windscreens. An operator under the brow establishes scale.
    textile=finish('smoke blue marine cloth',(.085,.135,.147),.73)
    skin=finish('captain',(.31,.174,.108),.57)
    yard.box('salon carpet',(-.98,0,1.34),(5.93,2.59,.14),graphite,.09)
    yard.box('navigation console',(2.57,-.35,1.69),(.58,1.81,.55),enamel,.115)
    dash=yard.box('navigation display',(2.295,-.55,1.94),(.11,.46,.16),graphite,.019)
    dash.rotation_euler.y=-.27
    yard.box('daylight display',(2.23,-.56,1.95),(.01,.37,.093),glass,.004)
    for x in (-2.8,-1.31,.20,1.56):
        for y in (-.68,.68):
            yard.box('salon seat base',(x,y,1.54),(.54,.62,.33),graphite,.07)
            yard.box('salon seat cushion',(x,y,1.74),(.56,.62,.14),textile,.06)
            back=yard.box('salon seat back',(x-.24,y,1.94),(.14,.62,.53),textile,.064)
            back.rotation_euler.y=-.11
    yard.oval('operator jacket',(1.55,-.68,2.06),(.21,.24,.31),textile)
    yard.oval('operator head',(1.61,-.68,2.41),(.126,.11,.16),skin)
    yard.oval('operator hair',(1.59,-.68,2.496),(.124,.11,.09),graphite)
    yard.tube('operator left sleeve',[(1.54,-.49,2.16),(1.70,-.45,1.96),(1.99,-.49,2.01)],.064,textile)
    yard.tube('operator right sleeve',[(1.54,-.87,2.16),(1.70,-.91,1.96),(1.99,-.86,2.01)],.064,textile)
    yard.tube('helm rim',[(2.04+.055*cos(j*pi/12),-.68+.21*sin(j*pi/12),2.02+.17*cos(j*pi/12))
                          for j in range(25)],.022,graphite)
    for x in (-2.15,.50):
        yard.box('ceiling light lens',(x,0,2.84),(.44,.10,.026),lamp,.011)
        light=bpy.data.lights.new('Tern / warm salon downlight','POINT')
        light.color=(1,.75,.48)
        light.shadow_soft_size=.00028
        light.energy=.000040
        fixture=yard.attach('salon downlight',light)
        fixture.location=(x,0,2.76)
    for s in (-1,1):
        text=yard.label('launch registry','T E R N   /   0 7',(-.58,s*2.224,1.073),.118,enamel)
        text.rotation_euler=(pi/2,0,pi if s==1 else 0)
    yard.box('low profile satellite aerial',(-3.09,0,3.086),(.34,.42,.09),porcelain,.043)

    # Moulded non-slip foredeck insets, short bowrails and countersunk fittings.
    for s in (-1,1):
        ys = [(3.76,1.33,1.383),(4.73,1.12,1.438),(5.62,.84,1.506),
              (6.24,.55,1.55),(6.65,.34,1.575)]
        yard.mesh('foredeck cork inset',[(x,s*y,z+.016) for x,y,z in ys]+
                  [(x,s*.17,z+.029) for x,y,z in reversed(ys)],
                  [tuple(range(len(ys)*2))],[wood])
        for f in (.36,.60,.81):
            yard.tube('foredeck caulk seam',[(x,s*(.17+(y-.17)*f),z+.036)
                      for x,y,z in ys],.009,graphite)
        rail = [(2.80,1.83,1.63),(3.44,1.78,1.85),(4.80,1.45,1.94),
                (5.97,.99,1.99),(6.43,.74,1.81)]
        yard.tube('foredeck guardrail',[(x,s*y,z) for x,y,z in rail],.025,silver)
        for x,y,z in rail[1:4]:
            yard.tube('rail stanchion',[(x+.09,s*y,z),(x,s*(y+.035),1.37+max(0,x-3)*.067)],.020,silver)
        for x,y,z in [(4.1,1.57,1.4),(-5.97,1.86,1.15)]:
            yard.tube('mooring cleat',[(x-.16,s*y,z+.10),(x+.16,s*y,z+.10)],.033,silver)
            yard.box('cleat foot',(x,s*y,z+.04),(.18,.09,.12),silver,.025)
        yard.tube('side marker',[(2.14,s*1.53,1.56),(2.44,s*1.49,1.56)],.045,port if s==1 else star)
        yard.tube('bow docking light',[(5.06,s*1.53,1.22),(5.62,s*1.31,1.27)],.038,lamp)

    # Aft passenger well with individual upholstered seats, rear companionway,
    # handrails and a cork-clad bathing step behind the squared-off transom.
    yard.box('cockpit non-slip sole',(-5.70,0,1.20),(2.13,3.28,.10),wood,.09)
    for i in range(-6,7):
        yard.tube('aft sole seams',[(-6.70,i*.22,1.252),(-4.73,i*.22,1.252)],.009,graphite)
    for s in (-1,1):
        yard.box('sunken settee plinth',(-5.32,s*1.13,1.34),(1.09,.64,.25),enamel,.095)
        yard.box('sewn seat pad',(-5.33,s*1.13,1.53),(1.16,.72,.20),porcelain,.095)
        yard.box('leather bolster',(-5.33,s*1.45,1.75),(1.19,.20,.41),graphite,.09)
        yard.tube('cockpit grab handle',[(-6.53,s*1.67,1.23),(-6.44,s*1.67,1.66),
                  (-5.99,s*1.67,1.68),(-5.90,s*1.67,1.26)],.036,silver)
        yard.tube('amber step light',[(-6.47,s*1.56,1.275),(-6.03,s*1.56,1.275)],.016,lamp)
    yard.box('teak swim platform',(-7.36,0,.60),(.93,3.54,.18),wood,.082)
    for i in range(6):
        yard.tube('swim platform caulk',[(-7.72+i*.138,-1.62,.697),(-7.72+i*.138,1.62,.697)],.010,graphite)
    for s in (-1,1):
        for y in (.63,1.24):
            yard.tube('transom jet nozzle',[(-7.05,s*y,.13),(-7.38,s*y,.12)],.140,graphite)
    add_wake(yard)
    return yard.root



class WaterNodes:
    """Small building blocks shared by the two editable water shader graphs."""
    def __init__(self, material):
        self.tree=material.node_tree
        self.row={}
        self.bs=next(n for n in self.tree.nodes if n.type=='BSDF_PRINCIPLED')

    def node(self, kind, label, column):
        n=self.tree.nodes.new(kind)
        n.label=label
        y=self.row.get(column,0)
        n.location=(column*205,-y)
        self.row[column]=y+210
        return n

    def wire(self,value,socket):
        if isinstance(value,bpy.types.NodeSocket):
            self.tree.links.new(value,socket)
        else:
            socket.default_value=value

    def calc(self, op, a, b=None, col=3):
        n=self.node('ShaderNodeMath',op.title(),col)
        n.operation=op
        self.wire(a,n.inputs[0])
        if b is not None:
            self.wire(b,n.inputs[1])
        return n.outputs[0]

    def ramp(self,a,low,high,col=4):
        n=self.node('ShaderNodeMapRange','Smooth response',col)
        n.interpolation_type='SMOOTHERSTEP'
        for k,v in (('Value',a),('From Min',low),('From Max',high)):
            self.wire(v,n.inputs[k])
        return n.outputs['Result']

    def attr(self,name):
        n=self.node('ShaderNodeAttribute',name,0)
        n.attribute_name=name
        return n.outputs['Fac']

    def clock(self):
        n=self.node('ShaderNodeValue','Seconds into the run',0)
        n.outputs[0].driver_add('default_value').driver.expression='(frame-1)/30.0'
        return n.outputs[0]

    def noise(self,coords,scale,seconds,rate,col):
        n=self.node('ShaderNodeTexNoise','Rolling aerated cells',col)
        n.noise_dimensions='4D'
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=2.5
        self.wire(coords,n.inputs['Vector'])
        self.wire(self.calc('MULTIPLY',seconds,rate,col-1),n.inputs['W'])
        return n.outputs['Fac']

    def vector(self,x,y,z=0,col=2):
        n=self.node('ShaderNodeCombineXYZ','Surface coordinates in metres',col)
        for v,s in zip((x,y,z),n.inputs):
            self.wire(v,s)
        return n.outputs[0]

    def multiply(self,*args,col):
        out=args[0]
        for val in args[1:]:
            out=self.calc('MULTIPLY',out,val,col)
        return out

    def finish(self,alpha,height):
        self.wire(alpha,self.bs.inputs['Alpha'])
        bump=self.node('ShaderNodeBump','Relief in the broken crests',12)
        self.wire(height,bump.inputs['Height'])
        bump.inputs['Strength'].default_value=.19
        bump.inputs['Distance'].default_value=.00009
        self.wire(bump.outputs['Normal'],self.bs.inputs['Normal'])
        self.bs.location=(2800,120)
        next(n for n in self.tree.nodes if n.type=='OUTPUT_MATERIAL').location=(3050,120)


def lake_wake_material():
    mat=finish('entrained air, shearing into the basin',(.73,.85,.80),.37,0,.18)
    g=WaterNodes(mat)
    c=g.calc
    # This clock is compared with the time the hull actually passed over this
    # particular place. There is no texture or displacement parented to the boat.
    now=g.clock()
    passage=g.attr('Time of closest passage')
    across=g.attr('Distance to track')
    side=c('ABSOLUTE',across)
    age=c('SUBTRACT',now,passage,1)
    distance=c('MULTIPLY',passage,10.5,1)
    coordinates=g.vector(distance,across)
    grain=g.noise(coordinates,3.65,now,.29,3)
    patch=g.noise(coordinates,.68,now,.16,3)
    large=g.noise(coordinates,.25,now,.13,3)
    distort=c('SUBTRACT',patch,.5)
    # A nozzle reaches the water about 0.68 s after midships has passed.
    # Its jet aerates a narrow core, spreads laterally, and the two plume
    # axes begin to mix. Opposite helices and stretched eddies break symmetry.
    jetage=c('MAXIMUM',0,c('SUBTRACT',age,.64),4)
    swirl_phase=c('ADD',c('MULTIPLY',jetage,9.8),c('MULTIPLY',distance,.72),4)
    swirl=c('SINE',c('ADD',swirl_phase,c('MULTIPLY',across,2.3)),col=5)
    centre=c('ADD',.82,c('MULTIPLY',jetage,.16),5)
    centre=c('ADD',centre,g.multiply(swirl,c('ADD',.16,c('MULTIPLY',jetage,.15)),col=5),6)
    jetdiff=c('ABSOLUTE',c('SUBTRACT',side,centre),col=7)
    jetwidth=c('ADD',.94,c('MULTIPLY',jetage,.65),6)
    jetdiff=c('DIVIDE',jetdiff,jetwidth,7)
    jetprofile=c('SUBTRACT',1,g.ramp(jetdiff,.1,1.17,7),8)
    mixing=g.ramp(c('ADD',c('MULTIPLY',patch,.70),c('MULTIPLY',grain,.55)),.45,.87,6)
    jetfade=g.multiply(g.ramp(age,.65,.74),c('SUBTRACT',1,g.ramp(age,1.40,5.2)),col=8)
    # Jet cores discharge below the bathing platform. Their expanding vortex
    # boundaries interleave within one boat length, exposing dark holes rather
    # than two permanently parallel white exhaust trails.
    eddyphase=c('ADD',c('MULTIPLY',distance,1.75),c('MULTIPLY',patch,9.1),6)
    eddyphase=c('ADD',eddyphase,c('MULTIPLY',across,2.5),7)
    eddyphase=c('SUBTRACT',eddyphase,c('MULTIPLY',jetage,1.8),7)
    filaments=g.ramp(c('COSINE',eddyphase,col=8),-.42,.77,8)
    darkholes=g.ramp(c('ADD',patch,c('MULTIPLY',grain,.45)),.68,.93,7)
    # Once out from under the transom, vortices punch through the surface.
    # Their voids are metre scale; small noise alone averages to flat grey
    # at the low, grazing camera angle.
    eddyvoid=g.ramp(c('ADD',c('COSINE',eddyphase,col=8),
                        g.multiply(c('SUBTRACT',large,.50),2.7,col=8),9),-.36,.49,9)
    clear=g.multiply(jetprofile,g.ramp(age,.87,1.20),eddyvoid,.97,col=9)
    aeration=c('SUBTRACT',c('ADD',.60,g.multiply(filaments,.30,col=8)),
                g.multiply(darkholes,.71,col=8),9)
    aeration=g.multiply(aeration,c('SUBTRACT',1,clear),col=9)
    jet=g.multiply(jetprofile,aeration,jetfade,1.17,col=9)
    # The first crest starts at the shoulder. Disturbance travels sideways
    # through water that stays in the lake's reference frame. Its front breaks
    # into separated fans, with gaps between the stronger impact packets.
    elapsed=c('MAXIMUM',0,c('ADD',age,.44),4)
    crestpos=c('ADD',1.42,c('MULTIPLY',elapsed,1.88),5)
    crestpos=c('ADD',crestpos,g.multiply(distort,c('ADD',.33,c('MULTIPLY',elapsed,.48)),col=5),6)
    crestdiff=c('SUBTRACT',side,crestpos,6)
    breadth=c('ADD',.52,c('MULTIPLY',elapsed,.33),6)
    front=c('SUBTRACT',1,g.ramp(c('DIVIDE',c('ABSOLUTE',crestdiff),breadth),.08,1.08,7),8)
    sidegate=g.ramp(across,-.25,.25)
    left,right=g.attr('Port impact'),g.attr('Starboard impact')
    impact=c('ADD',right,g.multiply(c('SUBTRACT',left,right),sidegate,col=5),6)
    envelope=g.multiply(g.ramp(age,-.49,-.24),c('SUBTRACT',1,g.ramp(age,.32,3.22)),col=7)
    crest=g.multiply(front,envelope,mixing,c('ADD',.16,c('MULTIPLY',impact,.85)),col=9)
    # Broad, less white turbulence between the jets catches a little fill
    # light while preserving the existing dark water between cells.
    wash=g.multiply(c('SUBTRACT',1,g.ramp(side,1.16,3.3)),jetfade,
                    g.ramp(large,.35,.76),.12,col=9)
    alpha=c('MINIMUM',.97,c('ADD',c('ADD',jet,crest,10),wash,10),11)
    g.finish(alpha,c('ADD',grain,c('MULTIPLY',distort,.56),11))
    return mat


def float_attribute(mesh,name,values):
    attr=mesh.attributes.new(name,'FLOAT','POINT')
    attr.data.foreach_set('value',values)


def lake_history(yard):
    from math import atan2
    from cinematography import route
    from seakeeping import wave_sample
    from river_ward.common import point
    from river_ward.panorama_quay import datum
    from river_ward.water_surface import WATER_OBJECT
    water=bpy.context.scene.objects[WATER_OBJECT]
    verts,faces=[],[]
    attrs={k:[] for k in ('Time of closest passage','Distance to track','Port impact','Starboard impact')}
    # All vertices stay in the basin. Include the pre-roll that the camera
    # already sees at frame 1, as well as the bow region beyond the final frame.
    times=[-6+i*.085 for i in range(443)]
    lateral=tuple(i*.75 for i in range(-19,20))
    origin=point(*route(0),0)
    for i,t in enumerate(times):
        x,y=route(t)
        x1,y1=route(t+.012)
        heading=atan2(y1-y,x1-x)
        left=wave_sample(t,1)[1]
        right=wave_sample(t,-1)[1]
        for j,dy in enumerate(lateral):
            xx,yy=x-sin(heading)*dy,y+cos(heading)*dy
            z=datum(water,xx,yy)+.018
            verts.append(tuple((point(xx,yy,z)-origin)*1000))
            for values,val in zip(attrs.values(),(t,dy,left,right)):
                values.append(val)
            if i and j:
                k=i*len(lateral)+j
                faces.append((k-len(lateral)-1,k-1,k,k-len(lateral)))
    obj=yard.mesh('05 / passage history in lake coordinates',verts,faces,[lake_wake_material()],smooth=True)
    obj.parent=None
    obj.location=origin
    obj.scale=(.001,)*3
    for k,values in attrs.items():
        float_attribute(obj.data,k,values)
    obj['Hydrodynamics']='Fixed surveyed wake corridor; emission time, port and starboard pressure are vertex attributes.'


def spray_shader():
    from seakeeping import wave_sample
    mat=finish('thin spray / bead and sheet breakup',(.80,.90,.85),.31,0,.20)
    g=WaterNodes(mat)
    clock=g.clock()
    uv=g.node('ShaderNodeTexCoord','Sheet cross section and age',0)
    split=g.node('ShaderNodeSeparateXYZ','Across sheet and time since departure',1)
    g.wire(uv.outputs['UV'],split.inputs[0])
    u,v=split.outputs[0],split.outputs[1]
    age=g.calc('SUBTRACT',1,g.ramp(v,.34,.99,3))
    edge=g.multiply(u,g.calc('SUBTRACT',1,u),4,col=3)
    cell=g.noise(uv.outputs['Object'],4.3,clock,.72,4)
    pockets=g.noise(uv.outputs['Object'],1.17,clock,.48,4)
    froth=g.ramp(g.calc('ADD',cell,g.calc('MULTIPLY',pockets,.72)),.48,.94,5)
    breakup=g.ramp(g.calc('ADD',pockets,g.calc('MULTIPLY',cell,.42)),.55,.79,6)
    side=g.attr('Port sheet')
    impact=[]
    for sign in (-1,1):
        val=g.node('ShaderNodeValue','Entry pressure from the '+('port' if sign==1 else 'starboard')+' chine',0)
        port=val.outputs[0]
        for frame in range(-1,904,2):
            port.default_value=wave_sample((frame-1)/30,sign)[1]
            port.keyframe_insert(data_path='default_value',frame=frame)
        impact.append(port)
    pressure=g.calc('ADD',impact[0],g.multiply(side,g.calc('SUBTRACT',impact[1],impact[0]),col=5),6)
    g.finish(g.multiply(age,edge,froth,breakup,g.calc('ADD',.66,g.calc('MULTIPLY',pressure,.48)),col=7),cell)
    return mat


def bow_sheets(yard,datum_obj):
    from seakeeping import wave_sample
    rng=random.Random(921)
    verts,faces,uvs=[],[],[]
    offsets={s:[] for s in (-1,1)}
    for s in (-1,1):
        # A narrow translucent pressure sheet and four uneven fingers break
        # from the hard chine, flare out, and fall within roughly two metres.
        for strand in range(8):
            main=strand==0
            x0=(4.82 if main else rng.uniform(3.09,4.92))
            run=(5.68 if main else rng.uniform(1.81,3.66))
            beam=(.76 if main else rng.uniform(.17,.32))
            y0=1.53 if main else rng.uniform(1.43,1.88)
            phase=rng.uniform(0,6.28)
            spread=(1.22 if main else rng.uniform(.77,1.58))
            offset=len(verts)
            for i in range(19):
                a=i/18
                arc=4*a*(1-a)
                for j in range(6):
                    u=j/5
                    x=x0-run*a+(.12 if main else .06)*sin(a*8+u*3+phase)
                    y=y0+spread*a+(u-.5)*beam*(.20+arc)+.052*sin(a*9+phase)
                    z=.068+(.34 if main else .40)*arc*(.42+.58*u)
                    verts.append((x,s*y,z))
                    offsets[s].append((len(verts)-1,(-.83*a,s*(.55+u*1.04)*arc,(.43+.51*u)*arc)))
                    uvs.append((u,a))
                    if i and j:
                        k=offset+i*6+j
                        f=(k-7,k-6,k,k-1)
                        faces.append(f if s>0 else f[::-1])
    obj=yard.mesh('04 / diverging bow wave and twin jet wash',verts,faces,[spray_shader()],smooth=True)
    obj.parent=datum_obj
    obj.scale=(.001,)*3
    obj['Effect']='Near bow spray sheets, with independently keyed port and starboard impacts'
    uv=obj.data.uv_layers.new(name='Spray sheet cross-section')
    for loop in obj.data.loops:
        uv.data[loop.index].uv=uvs[loop.vertex_index]
    obj.shape_key_add(name='Settled spray')
    float_attribute(obj.data,'Port sheet',[float(y>0) for x,y,z in verts])
    for side,label in ((1,'Port'),(-1,'Starboard')):
        key=obj.shape_key_add(name=label+' | entry pressure',from_mix=False)
        height=obj.shape_key_add(name=label+' | local water height',from_mix=False)
        height.slider_min=-.6
        for i,d in offsets[side]:
            key.data[i].co=Vector(verts[i])+Vector(d)
            height.data[i].co=Vector(verts[i])+Vector((0,0,1))
        for frame in range(-1,904,2):
            level,key.value=wave_sample((frame-1)/30,side)
            height.value=level
            key.keyframe_insert(data_path='value',frame=frame)
            height.keyframe_insert(data_path='value',frame=frame)
    return obj
def spray_beads(yard,datum_obj):
    """Ballistic clusters share water-impact timing but have individual release and fall."""
    from seakeeping import wave_sample
    rng=random.Random(4106)
    mat=finish('detached aerated spray fragments',(.76,.87,.84),.26,.03,.24)
    for side in (-1,1):
        for j in range(8):
            # Each launch contains a short torn ligament, followed by two
            # separate beads. No billboards or view-dependent alpha blending.
            vertices=[]
            faces=[]
            lean=rng.uniform(.55,.95)
            for d in range(3):
                size=rng.uniform(.025,.052)*(1-.16*d)
                x,y,z=-d*.046,side*d*.036,-d*.014
                for a,b,h in ((-2.4,0,lean),(2.4,0,-lean),(0,.8,0),(0,-.8,0),(0,0,.8),(0,0,-.8)):
                    vertices.append((x+a*size,y+(b-.4*a*side)*size,z+h*size))
                o=d*6
                faces.extend(tuple(o+i for i in indices) for indices in
                             ((0,2,4),(0,4,3),(0,3,5),(0,5,2),(1,4,2),(1,3,4),(1,5,3),(1,2,5)))
            obj=yard.mesh('06 / spray ligament '+str(j)+(' port' if side==1 else ' starboard'),
                          vertices,faces,[mat],smooth=True)
            obj.parent=datum_obj
            obj.scale=(0,0,0)
            obj.keyframe_insert(data_path='scale',frame=-12)
            t=rng.uniform(-.60,-.10)
            while t<30.15:
                level,pressure=wave_sample(t,side)
                if pressure>rng.uniform(.17,.50):
                    x0=rng.uniform(3.1,4.85)
                    y0=rng.uniform(1.73,2.07)
                    vz=(1.07+pressure*2.60)*rng.uniform(.82,1.12)
                    sideways=(1.19+pressure*3.08)*rng.uniform(.76,1.26)
                    backwards=rng.uniform(3.2,5.9)
                    lifetime=(vz+(vz*vz+19.62*.095)**.5)/9.81
                    width=rng.uniform(.81,1.36)*(.32+pressure)
                    for frac,k in ((0,0),(.12,.9),(.39,1),(.71,.82),(1,0)):
                        sec=lifetime*frac
                        obj.location=(.001*(x0-backwards*sec),
                                      .001*side*(y0+sideways*sec),
                                      .001*(level+.13+vz*sec-4.905*sec*sec))
                        obj.scale=(.001*k*width,)*3
                        obj.keyframe_insert(data_path='location',frame=1+(t+sec)*30)
                        obj.keyframe_insert(data_path='scale',frame=1+(t+sec)*30)
                    t+=lifetime
                t+=rng.uniform(.21,.55)


def pressure_shoulders(yard,datum_obj):
    """Water climbing the hull at speed. A broken foam lip caps a sloped face."""
    from seakeeping import wave_sample
    lifted=finish('dark green pressure face',(.091,.201,.17),.135,.26)
    bs=next(n for n in lifted.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Coat Weight'].default_value=.55
    bs.inputs['Alpha'].default_value=.59
    foam=finish('churning chine crest',(.80,.90,.87),.35,0,.22)
    g=WaterNodes(foam)
    uv=g.node('ShaderNodeTexCoord','Crest coordinates',0)
    sec=g.clock()
    grain=g.noise(uv.outputs['Object'],4.3,sec,.73,3)
    packet=g.noise(uv.outputs['Object'],1.6,sec,.52,3)
    aeration=g.ramp(g.calc('ADD',grain,g.calc('MULTIPLY',packet,.75)),.61,.98,5)
    split=g.ramp(packet,.35,.66,5)
    g.finish(g.multiply(aeration,split,g.attr('Air at crest'),1.25,col=7),grain)
    sections=((0,.015,0),(.12,.67,.39),(.32,1,.95),(.50,.85,.76),
              (.70,.51,.28),(.85,.19,.06),(1,.015,0))
    for s,phase in ((-1,.56),(1,2.16)):
        verts,faces,air,shape,indices=[],[],[],[],[]
        for i in range(55):
            t=i/54
            x=5.31-7.65*t
            arch=sin(pi*t)**.70
            # Real chine flare: the forward third is much narrower than midships.
            inner=min(1.99,1.24+.229*(5.31-x))
            width=.04+arch*(.95+.17*sin(t*15+phase)+.09*sin(t*32+phase))
            top=.032+arch*(.47-.16*t+.075*sin(t*24+phase))
            for j,(u,profile,weight) in enumerate(sections):
                fringe=arch*(.047*sin(t*47+phase+1.9*u)+.028*sin(t*76+u*7))
                y=inner+width*u+fringe
                z=.043+top*profile
                verts.append((x,s*y,z))
                air.append(weight*arch*(.80+.16*sin(t*39+phase)))
                shape.append((-.30*arch*u,s*.55*arch*u,arch*profile*.42))
                if i and j:
                    k=i*len(sections)+j
                    ring=(k-len(sections)-1,k-1,k,k-len(sections))
                    faces.append(ring if s<0 else ring[::-1])
                    indices.append(1 if 1<=j<=5 else 0)
        ob=yard.mesh('07 / broken pressure shoulder '+('port' if s==1 else 'starboard'),
                     verts,faces,[lifted,foam],indices,smooth=True)
        float_attribute(ob.data,'Air at crest',air)
        ob.parent=datum_obj
        ob.scale=(.001,)*3
        ob.shape_key_add(name='Running pressure')
        surge=ob.shape_key_add(name='Impact widens and lifts the shoulder',from_mix=False)
        water=ob.shape_key_add(name='Chine follows surface',from_mix=False)
        water.slider_min=-.6
        # These two orthogonal shape keys carry a ripple *along* the lip.
        # The skin does not keep a fixed scallop silhouette as the boat moves.
        ripples=[]
        for wave,trig in ((sin,'cos'),(cos,'sin')):
            key=ob.shape_key_add(name='Travelling crest / '+trig,from_mix=False)
            key.slider_min=-1
            key.driver_add('value').driver.expression=f'{trig}((frame-1)*.18+{phase})'
            ripples.append((key,wave))
        for i,co in enumerate(verts):
            surge.data[i].co=Vector(co)+Vector(shape[i])
            water.data[i].co=Vector(co)+Vector((0,0,1))
            t=(i//len(sections))/54
            u,profile,_=sections[i%len(sections)]
            for key,wave in ripples:
                amp=wave((1-t)*17)*sin(pi*t)*profile
                key.data[i].co=Vector(co)+Vector((.055*amp,s*.087*u*amp,.104*amp))
        for frame in range(-1,904,2):
            water.value,surge.value=wave_sample((frame-1)/30,s)
            for key in (surge,water):
                key.keyframe_insert(data_path='value',frame=frame)


def add_wake(yard):
    wake=bpy.data.objects.get('Launch / wake waterline')
    if wake is None:
        raise ValueError('Build the surveyed navigation and calm-water datum before dressing the boat.')
    lake_history(yard)
    bow_sheets(yard,wake)
    pressure_shoulders(yard,wake)
    spray_beads(yard,wake)


