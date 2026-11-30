"""Metre-scale modelling tools for the market district inside the cylinder."""
from math import cos, sin, tau

import bpy
from mathutils import Matrix, Vector


NAME = 'City districts / street and rooftop studies'


def collection():
    coll = bpy.data.collections.get(NAME)
    if coll is None:
        coll = bpy.data.collections.new(NAME)
        bpy.context.scene.collection.children.link(coll)
    return coll


def frame(x, s, h=0, angle=0):
    """Affine tangent frame. The rotary surface coordinates are in kilometres."""
    a = s / 4
    along = Vector((1, 0, 0))
    across = Vector((0, -sin(a), cos(a)))
    up = Vector((0, -cos(a), -sin(a)))
    axes = (along*cos(angle) + across*sin(angle), across*cos(angle) - along*sin(angle), up)
    result = Matrix([v*.001 for v in axes]).transposed().to_4x4()
    result.translation = Vector((x, (4-h)*cos(a), (4-h)*sin(a)))
    return result


def material(name, rgb, rough=.6, metal=0, grain=0):
    name = 'Market quarter / ' + name
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = rough
    if grain > 0:
        coord = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1 / grain
        noise.inputs['Detail'].default_value = 2.2
        tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
        color = tree.nodes.new('ShaderNodeValToRGB')
        for end, factor in zip(color.color_ramp.elements, (.78, 1.15)):
            end.color = (*[min(1, c*factor) for c in rgb], 1)
        tree.links.new(noise.outputs['Fac'], color.inputs[0])
        tree.links.new(color.outputs[0], shader.inputs['Base Color'])
        relief = tree.nodes.new('ShaderNodeBump')
        relief.inputs['Strength'].default_value = .18
        relief.inputs['Distance'].default_value = min(.000008, grain*.00004)
        tree.links.new(noise.outputs['Fac'], relief.inputs['Height'])
        tree.links.new(relief.outputs['Normal'], shader.inputs['Normal'])
    return mat


class Batch:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.indices = []
        self.slots = {}

    def solid(self, points, loops, mat):
        start = len(self.vertices)
        self.vertices.extend(tuple(p) for p in points)
        index = self.slots.setdefault(mat, len(self.slots))
        for loop in loops:
            self.faces.append(tuple(start+i for i in loop))
            self.indices.append(index)

    def face(self, points, mat):
        points = tuple(points)
        self.solid(points, [range(len(points))], mat)

    def box(self, center, size, mat):
        x, y, z = center
        w, d, h = [v*.5 for v in size]
        points = [(x+i*w, y+j*d, z+k*h) for k in (-1, 1)
                  for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
        loops = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
        self.solid(points, loops, mat)

    def beam(self, start, end, radius, mat, sides=8):
        a, b = Vector(start), Vector(end)
        direction = (b-a).normalized()
        u = direction.orthogonal().normalized()*radius
        v = direction.cross(u)
        ring = [u*cos(tau*j/sides) + v*sin(tau*j/sides) for j in range(sides)]
        loops = [tuple(reversed(range(sides))), tuple(range(sides, 2*sides))]
        loops.extend((j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides))
        self.solid([p+offset for p in (a,b) for offset in ring], loops, mat)

    def finish(self, name, matrix):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for mat in self.slots:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection().objects.link(obj)
        obj.matrix_world = matrix
        return obj
