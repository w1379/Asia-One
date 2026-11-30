"""Luyin's sheltered freshwater surface and the submerged sediment return.

The reservoir is an open, curved sheet in a kilometre-scale scene. Use its
surveyed shoreline for the bottom and for the sheltering of the wind waves.
"""
import math

import bmesh
import bpy

from river_ward.common import S0, X0, section


RESERVOIR = 'Luyin / contoured reservoir, quay and promenade'
ORIGINAL = 'LUYIN 02 / jade water, crossed wind ripples'
SURFACE = 'South Bank / Luyin water, light wind over open reach'
BED = 'South Bank / Luyin submerged silt and shore gravel'
BED_OBJECT = 'Luyin / submerged shore shelves and silt bed'
WATER_OBJECT = 'Luyin / continuous water datum'
METRES = 'luyin_surface_metres'
FETCH = 'luyin_shore_distance_m'
DEPTH = 'luyin_water_depth_m'


class Nodes:
    """A small node editor with an explicit layout in columns/rows."""
    def __init__(self, material):
        material.use_nodes = True
        self.tree = material.node_tree
        self.tree.nodes.clear()

    def node(self, kind, label, x, y):
        n = self.tree.nodes.new(kind)
        n.label = label
        n.location = (x * 235, y * 200)
        return n

    def input(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, operation, label, x, y, *values):
        n = self.node('ShaderNodeMath', label, x, y)
        n.operation = operation
        for i, val in enumerate(values):
            self.input(n.inputs[i], val)
        return n.outputs[0]

    def vector(self, operation, label, x, y, left, right=None):
        n = self.node('ShaderNodeVectorMath', label, x, y)
        n.operation = operation
        self.input(n.inputs[0], left)
        if right is not None:
            self.input(n.inputs[1], right)
        return n.outputs['Value' if operation == 'DOT_PRODUCT' else 'Vector']

    def bounds(self, label, x, y, val, low, high, left, right):
        n = self.node('ShaderNodeMapRange', label, x, y)
        n.interpolation_type = 'SMOOTHERSTEP'
        for name, value in zip(('Value','From Min','From Max','To Min','To Max'),
                               (val, low, high, left, right)):
            self.input(n.inputs[name], value)
        return n.outputs['Result']

    def attr(self, name, output, x, y):
        n = self.node('ShaderNodeAttribute', name, x, y)
        n.attribute_name = name
        return n.outputs[output]

    def noise(self, label, x, y, coord, scale, detail):
        n = self.node('ShaderNodeTexNoise', label, x, y)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        self.input(n.inputs['Vector'], coord)
        return n.outputs['Fac']


def _water_shader(material):
    graph = Nodes(material)
    pos = graph.attr(METRES, 'Vector', 0, 3)
    shore = graph.attr(FETCH, 'Fac', 0, -2)
    swell = graph.noise('Moving bands of smooth and wind-brushed water', 1, -1, pos, .051, 2.1)
    wind = graph.bounds('Ripple field, 12–32 m patches', 2, -1, swell, .24, .76, .35, 1.15)
    lee = graph.bounds('Quiet water near the banks', 2, -3, shore, .5, 28, .28, 1.0)
    amplitude = graph.math('MULTIPLY', 'Local wind and shore shelter', 3, -1, wind, lee)
    rough = graph.math('MULTIPLY_ADD', 'Unresolved fine capillary slopes', 4, -2, amplitude, .068, .031)
    time = graph.node('ShaderNodeValue', 'Seconds from the start of the 60 Hz take', 0, 5)
    time.outputs[0].driver_add('default_value').driver.expression = '(frame - 1) / 60.0'

    # Advect aperiodic, elongated wave packets at independent speeds. A single
    # repeating phase becomes horizontal bars when the viewer grazes the water.
    heights = []
    for i, (along, across, orientation, speed, relief) in enumerate((
            (.63, .21, .72, .81, .089),       # several-metre wind ridges
            (1.53, .64, -.18, .48, .018),     # shorter crossing waves
            (4.4, 1.75, 1.17, .23, .0043))):  # irregular short chop
        row = 11 - i * 4
        rotated = graph.node('ShaderNodeVectorRotate', 'Wave travel bearing', 1, row)
        rotated.rotation_type = 'Z_AXIS'
        rotated.inputs['Angle'].default_value = orientation
        graph.input(rotated.inputs['Vector'], pos)
        advection = graph.math('MULTIPLY', 'Wind-driven travel in metres', 1, row-1,
                               time.outputs[0], -speed)
        offset = graph.node('ShaderNodeCombineXYZ', 'Drift along local fetch', 2, row-1)
        graph.input(offset.inputs['X'], advection)
        offset = graph.vector('ADD', 'Travelling wave coordinates', 3, row,
                              rotated.outputs[0], offset.outputs[0])
        coords = graph.vector('MULTIPLY', 'Crest length and spacing', 4, row, offset, (along,across,0))
        pattern = graph.noise('Irregular short-crested waves', 5, row, coords, 1, 1.15)
        pattern.node.inputs['Distortion'].default_value = .44
        heights.append(graph.math('MULTIPLY', 'Height range in metres', 6, row, pattern, relief))
    height = graph.math('ADD', 'Short waves on the wind fetch', 7, 8, heights[0], heights[1])
    height = graph.math('ADD', 'Fine cross chop', 8, 7, height, heights[2])
    height = graph.math('MULTIPLY', 'Surface relief in metres', 9, 6, height, amplitude)

    geo = graph.node('ShaderNodeNewGeometry', 'Analytic cylinder radius', 6, 1)
    inward = graph.vector('MULTIPLY', 'Up from the rotating reservoir', 7, 1,
                          geo.outputs['Position'], (0,-1,-1))
    normal = graph.vector('NORMALIZE', 'Smooth water datum', 8, 1, inward)
    bump = graph.node('ShaderNodeBump', 'Metre heights to kilometre world', 9, 5)
    graph.input(bump.inputs['Normal'], normal)
    graph.input(bump.inputs['Height'], height)
    bump.inputs['Strength'].default_value = 1
    bump.inputs['Distance'].default_value = .001

    glass = graph.node('ShaderNodeBsdfGlass', 'Fresh water surface', 10, 5)
    glass.inputs['IOR'].default_value = 1.333
    glass.inputs['Color'].default_value = (.995,.998,1,1)
    graph.input(glass.inputs['Roughness'], rough)
    graph.input(glass.inputs['Normal'], bump.outputs['Normal'])
    out = graph.node('ShaderNodeOutputMaterial', 'Reflected shore and refracted lake bed', 11, 5)
    graph.input(out.inputs['Surface'], glass.outputs[0])
    material.diffuse_color = (.024,.052,.054,1)


def _sediment_shader(material):
    graph = Nodes(material)
    depth = graph.attr(DEPTH, 'Fac', 0, 2)
    metres = graph.attr(METRES, 'Vector', 0, -1)
    # A baked-in optical-depth approximation for the suspended silt and bottom
    # return. It avoids a second, coincident volume boundary on this open mesh.
    depth = graph.bounds('Optical path through the water column', 1, 2, depth, .15, 3.25, 0, 1)
    ramp = graph.node('ShaderNodeValToRGB', 'Warm gravel to deep blue-green suspended silt', 2, 2)
    left,right = ramp.color_ramp.elements
    left.color = (.090,.086,.056,1)
    right.color = (.009,.026,.029,1)
    ramp.color_ramp.elements.new(.42).color = (.028,.046,.037,1)
    graph.input(ramp.inputs[0], depth)
    grain = graph.noise('Small soft patches of silt and gravel', 1, -1, metres, .46, 3.0)
    grain = graph.math('MULTIPLY_ADD', 'Sediment variation', 2, -1, grain, .44, .78)
    tint = graph.vector('MULTIPLY', 'Submerged mineral return', 3, 2, ramp.outputs[0], grain)
    floor = graph.node('ShaderNodeBsdfDiffuse', 'Diffuse lake bed', 4, 2)
    graph.input(floor.inputs['Color'], tint)
    floor.inputs['Roughness'].default_value = .65
    out = graph.node('ShaderNodeOutputMaterial', 'Lake bed under the surface', 5, 2)
    graph.input(out.inputs['Surface'], floor.outputs[0])
    material.diffuse_color = (.025,.045,.038,1)


def _attribute(mesh, name, kind):
    return mesh.attributes.get(name) or mesh.attributes.new(name, kind, 'POINT')


def _continuous_water():
    existing = bpy.data.objects.get(WATER_OBJECT)
    if existing:
        return existing

    # Adjacent strips in the old mesh use different subdivision counts. On a
    # curved drum the unmatched chords produce real slits at grazing angles.
    # Reuse the surveyed edges at all 79 stations and weld the water between them.
    reservoir = bpy.data.objects[RESERVOIR]
    source = reservoir.data
    slot = source.materials.find(ORIGINAL)
    faces = [p for p in source.polygons if p.material_index == slot]
    if not faces:
        raise ValueError('Surveyed Luyin water faces are missing')
    stations = {}
    radii = []
    for p in faces:
        for i in p.vertices:
            c = source.vertices[i].co
            y = 4000 * ((math.atan2(c.z,c.y) - S0/4 + math.pi) % math.tau - math.pi)
            low,high = stations.get(c.x,(y,y))
            stations[c.x] = min(low,y),max(high,y)
            radii.append(math.hypot(c.y,c.z))
    radius = sum(radii)/len(radii)
    positions = []
    src = sorted(stations.items())
    for (x0,(l0,r0)),(x1,(l1,r1)) in zip(src,src[1:]):
        for j in range(4):
            t = j/4
            positions.append((x0+t*(x1-x0), l0+t*(l1-l0), r0+t*(r1-r0)))
    x,(lo,hi) = src[-1]
    positions.append((x,lo,hi))
    transverse = 80
    step = transverse+1
    vertices,polygons,uvs,fetches = [],[],[],[]
    for row,(x,low,high) in enumerate(positions):
        for col in range(step):
            y = low+(high-low)*col/transverse
            angle = (S0+y/1000)/4
            vertices.append((x,radius*math.cos(angle),radius*math.sin(angle)))
            uvs.append(((x-X0)*1000, y, 0))
            fetches.append(min(y-low, high-y))
            if row and col:
                end = row*step+col
                polygons.append((end-step-1,end-1,end,end-step))
    water = bpy.data.meshes.new(WATER_OBJECT)
    water.from_pydata(vertices, [], polygons)
    water.update()
    obj = bpy.data.objects.new(WATER_OBJECT,water)
    section('两岸与桥梁 / Reservoir and bridge').objects.link(obj)
    obj.matrix_world = reservoir.matrix_world.copy()
    _attribute(water, METRES, 'FLOAT_VECTOR')
    _attribute(water, FETCH, 'FLOAT')
    water.attributes[METRES].data.foreach_set('vector', [v for uv in uvs for v in uv])
    water.attributes[FETCH].data.foreach_set('value',fetches)

    bm = bmesh.new()
    bm.from_mesh(source)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == slot], context='FACES')
    bm.to_mesh(source)
    bm.free()
    source.update()
    return obj


def _lakebed(surface):
    """Place sediment below the surface, above the pressure hull and its hardware."""
    mesh = surface.data
    survey = mesh.attributes[METRES]
    shore = mesh.attributes[FETCH]
    bed_coords, uvs, depths = [],[],[]
    for v in mesh.vertices:
        c = v.co
        uv = tuple(survey.data[v.index].vector)
        distance = shore.data[v.index].value
        radius = math.hypot(c.y, c.z)
        depth = .48 + (2.62 + .28*math.sin(.026*uv[0]+.65)) * (1-math.exp(-distance/13.0))
        factor = 1 + depth/(1000*radius)
        bed_coords.append((c.x,c.y*factor,c.z*factor))
        uvs.append(uv)
        depths.append(depth)
    obj = bpy.data.objects.get(BED_OBJECT)
    if obj is None:
        bottom = bpy.data.meshes.new(BED_OBJECT)
        obj = bpy.data.objects.new(BED_OBJECT,bottom)
        section('两岸与桥梁 / Reservoir and bridge').objects.link(obj)
    else:
        bottom = obj.data
        bottom.clear_geometry()
    bottom.from_pydata(bed_coords, [], [tuple(p.vertices) for p in mesh.polygons])
    bottom.update()
    obj.matrix_world = surface.matrix_world.copy()
    _attribute(bottom, DEPTH, 'FLOAT')
    _attribute(bottom, METRES, 'FLOAT_VECTOR')
    bottom.attributes[DEPTH].data.foreach_set('value', depths)
    bottom.attributes[METRES].data.foreach_set('vector', [v for uv in uvs for v in uv])
    sediment = bpy.data.materials.get(BED) or bpy.data.materials.new(BED)
    bottom.materials.clear()
    bottom.materials.append(sediment)
    _sediment_shader(sediment)
    return obj


def apply_water_surface():
    surface = _continuous_water()
    material = bpy.data.materials.get(SURFACE) or bpy.data.materials.new(SURFACE)
    _water_shader(material)
    surface.data.materials.clear()
    surface.data.materials.append(material)
    _lakebed(surface)
    bpy.context.view_layer.update()
    return material
