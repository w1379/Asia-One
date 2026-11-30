"""Carry the launch's measured encounter waves through the actual reservoir surface."""
from math import atan2, pi, tau

import bmesh
import bpy
import numpy as np

from river_ward.common import S0, X0
from river_ward.water_surface import METRES, SURFACE, WATER_OBJECT
from cinematography import route
from seakeeping import WAVE_TRAINS, WIND_RIPPLES


def refine_channel(obj):
    # The inherited lake is kilometres long. Add resolution only along the
    # photographed reach. Blender stitches the transition to the retained quads.
    mesh = obj.data
    survey = mesh.attributes[METRES].data
    in_reach = {v.index for v in mesh.vertices if -235 < survey[v.index].vector.x < 330}
    model = bmesh.new()
    model.from_mesh(mesh)
    model.verts.index_update()
    edges = [e for e in model.edges if all(v.index in in_reach for v in e.verts)]
    bmesh.ops.subdivide_edges(model, edges=edges, cuts=5, use_grid_fill=True)
    model.to_mesh(mesh)
    model.free()
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.update()
    if not mesh.attributes.get(METRES):
        raise RuntimeError('Reservoir survey coordinates lost during refinement')
    # Find the closest point on the actual curved course. Each patch of lake
    # keeps its own passage time as the propulsive wave spreads astern.
    uv = np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.attributes[METRES].data.foreach_get('vector',uv)
    x,y,_ = uv.reshape((-1,3)).T
    t = (206-x)/10.5
    for _ in range(2):
        rx,ry = x-(206-10.5*t),y-(128+.78*t+2.2*np.sin(.2*t))
        vy = .78+.44*np.cos(.2*t)
        t += (-10.5*rx+vy*ry)/(10.5**2+vy**2+.088*ry*np.sin(.2*t))
    rx,ry = x-(206-10.5*t),y-(128+.78*t+2.2*np.sin(.2*t))
    vy = .78+.44*np.cos(.2*t)
    cross = (-vy*rx-10.5*ry)/np.hypot(10.5,vy)
    for name,values in [('Time of closest passage',t),('Distance to track',cross)]:
        mesh.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',values)


def apply(scene):
    obj = scene.objects[WATER_OBJECT]
    refine_channel(obj)
    group = bpy.data.node_groups.new('River Run / propagating crossing wakes', 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    scale = group.interface.new_socket(name='Local units per metre', in_out='INPUT', socket_type='NodeSocketFloat')
    scale.default_value = .001

    def node(kind, label, x, y):
        n = group.nodes.new(kind)
        n.label, n.location = label, (x * 208, y * 175)
        return n

    def connect(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            group.links.new(value, socket)
        else:
            socket.default_value = value

    def op(action, label, a, b, x, y):
        n = node('ShaderNodeMath', label, x, y)
        n.operation = action
        connect(a, n.inputs[0])
        if b is not None:
            connect(b, n.inputs[1])
        return n.outputs[0]

    def vector(action, label, a, b, x, y):
        n = node('ShaderNodeVectorMath', label, x, y)
        n.operation = action
        connect(a, n.inputs[0])
        if b is not None:
            connect(b, n.inputs['Scale'] if action == 'SCALE' else n.inputs[1])
        return n.outputs['Value' if action == 'DOT_PRODUCT' else 'Vector']

    inp = node('NodeGroupInput','Surveyed lake sheet',12,3)
    uv = node('GeometryNodeInputNamedAttribute','Local survey, metres',0,2)
    uv.data_type = 'FLOAT_VECTOR'
    uv.inputs['Name'].default_value = METRES
    time = node('GeometryNodeInputSceneTime','Timeline',0,0)
    seconds = op('MULTIPLY','Seconds at shutter time',
                 op('SUBTRACT','Zero-based frame',time.outputs['Frame'],1,1,0),1/30,2,0)
    total = None
    for i, w in enumerate(WAVE_TRAINS):
        y = -6*i
        cx, cy = route(w.t)
        local = vector('SUBTRACT','Metres from encounter centre',uv.outputs['Attribute'],(cx,cy,0),2,y+3)
        bearing = vector('DOT_PRODUCT','Along propagation',local,(w.nx,w.ny,0),3,y+3)
        side = vector('DOT_PRODUCT','Across propagation',local,(-w.ny,w.nx,0),3,y+2)
        travel = op('MULTIPLY','Travel since encounter',op('SUBTRACT','Time from encounter',seconds,w.t,2,y-1),
                    w.speed,3,y-1)
        along = op('SUBTRACT','Crest coordinate in metres',bearing,travel,4,y+3)
        phase = op('ADD','Phase offset',op('MULTIPLY','Wavenumber',along,tau/w.wavelength,5,y+3),w.phase,6,y+3)
        crest = op('COSINE','Crest and trough',phase,None,7,y+3)
        u = op('DIVIDE','Longitudinal envelope',along,w.length,5,y+1)
        v = op('DIVIDE','Lateral envelope',side,w.width,5,y)
        radius = op('ADD','Elliptical envelope',op('MULTIPLY','u²',u,u,6,y+1),op('MULTIPLY','v²',v,v,6,y),7,y+1)
        envelope = op('EXPONENT','Wave packet',op('MULTIPLY','Gaussian falloff',radius,-.5,8,y+1),None,9,y+1)
        amplitude = op('MULTIPLY','Wave height, metres',envelope,w.amplitude,10,y+1)
        height = op('MULTIPLY','Local surface elevation',amplitude,crest,11,y+2)
        total = height if total is None else op('ADD','Superposed wakes',total,height,12,y+2)

    for i, (nx,ny,speed,wavelength,amp,phase) in enumerate(WIND_RIPPLES):
        y = -17-4*i
        along = vector('DOT_PRODUCT','Background wind bearing',uv.outputs['Attribute'],(nx,ny,0),3,y)
        travelling = op('SUBTRACT','Travelling wind crest',along,op('MULTIPLY','Wind travel',seconds,speed,3,y-1),4,y)
        angle = op('ADD','Wind phase',op('MULTIPLY','Wind wavenumber',travelling,tau/wavelength,5,y),phase,6,y)
        wind = op('MULTIPLY','Wind elevation',op('COSINE','Wind crest',angle,None,7,y),amp,8,y)
        total = op('ADD','Wind on passing wake',total,wind,12,y)

    def scalar_attribute(name, row):
        attr = node('GeometryNodeInputNamedAttribute',name,0,row)
        attr.data_type = 'FLOAT'
        attr.inputs['Name'].default_value = name
        return attr.outputs['Attribute']

    passage = scalar_attribute('Time of closest passage',-32)
    side = op('ABSOLUTE','Distance outboard',scalar_attribute('Distance to track',-33),None,1,-33)
    age = op('SUBTRACT','Seconds since the bow passed',seconds,passage,1,-31)
    dt = op('ADD','Bow shoulder leads midships',age,.44,2,-31)
    behind = op('MAXIMUM','Travel astern',dt,0,3,-31)
    width = op('ADD','Spreading crest breadth',.62,op('MULTIPLY','Spreading wave',behind,.36,4,-32),5,-32)
    centre = op('ADD','Diverging shoulder',1.42,op('MULTIPLY','Lateral propagation',behind,1.88,4,-30),5,-30)
    signed = op('DIVIDE','Relative crest coordinate',op('SUBTRACT','Distance from crest',side,centre,6,-31),width,7,-31)
    square = op('MULTIPLY','Transverse profile',signed,signed,8,-31)
    peak = op('EXPONENT','Rounded crest',op('MULTIPLY','Crest falloff',square,-1.6,9,-30),None,10,-30)
    trough = op('SUBTRACT','Flanking troughs',1,op('MULTIPLY','Trough profile',square,2.5,9,-32),10,-32)
    profile = op('MULTIPLY','Pressure wave section',peak,trough,11,-31)
    rise = op('MINIMUM','Shoulder entry',1,op('MULTIPLY','Bow flare',behind,4,5,-34),6,-34)
    fade = op('EXPONENT','Dissipation astern',op('MULTIPLY','Trailing decay',behind,-.48,6,-35),None,7,-35)
    strength = op('MULTIPLY','Height at hard chine',.156,op('MULTIPLY','Hull passage envelope',rise,fade,8,-34),9,-34)
    total = op('ADD','Wind, crossing wakes and launch wake',total,
               op('MULTIPLY','Displaced water at the chine',profile,strength,12,-32),13,-22)

    components = node('ShaderNodeSeparateXYZ','Local survey axes',9,-26)
    connect(uv.outputs['Attribute'],components.inputs[0])
    angle = op('ADD','Position around the cylinder',
               op('MULTIPLY','Metres to radians',components.outputs['Y'],1/4000,10,-26),S0/4,11,-26)
    normal = node('ShaderNodeCombineXYZ','Radial inward unit vector',14,-26)
    for coord, function, row in [('Y','COSINE',-25),('Z','SINE',-27)]:
        inward = op('MULTIPLY','Inward component',op(function,'Radial component',angle,None,12,row),-1,13,row)
        connect(inward,normal.inputs[coord])
    up = normal.outputs[0]
    offset = vector('SCALE','Waterline displacement in local units',up,
                    op('MULTIPLY','Metres to local units',total,inp.outputs[scale.name],13,-12),14,-12)
    deform = node('GeometryNodeSetPosition','Displace the free surface',15,3)
    connect(inp.outputs['Geometry'],deform.inputs['Geometry'])
    connect(offset,deform.inputs['Offset'])
    out = node('NodeGroupOutput','Photographed water surface',16,3)
    connect(deform.outputs['Geometry'],out.inputs['Geometry'])
    obj.modifiers.new('River traffic / crossing waves', 'NODES').node_group = group

    # World-fixed entrained air rises and falls with the same surface after
    # the craft has gone by. The trail was authored in local metres.
    trail = scene.objects['Tern / 05 / passage history in lake coordinates']
    bpy.context.view_layer.update()
    coords = []
    for v in trail.data.vertices:
        p = trail.matrix_world @ v.co
        arc = (atan2(p.z,p.y) - S0/4 + pi) % tau - pi
        coords.extend(((p.x-X0)*1000,4000*arc,0))
    attr = trail.data.attributes.new(METRES,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',coords)
    mod = trail.modifiers.new('Rise with passing waves', 'NODES')
    mod.node_group = group
    getattr(mod.properties.inputs, scale.identifier).value = 1.

    # Let the existing advected capillary bump ride on top of the geometry's
    # smooth normal. This avoids both double-counting and flattening the swell.
    water = bpy.data.materials[SURFACE].node_tree
    bump = next(n for n in water.nodes if n.type == 'BUMP')
    geo = next(n for n in water.nodes if n.type == 'NEW_GEOMETRY')
    water.links.new(geo.outputs['Normal'], bump.inputs['Normal'])

