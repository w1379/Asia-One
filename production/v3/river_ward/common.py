"""Local metre survey of the south narrows of Luyin reservoir."""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from market_quarter.common import Batch as PrimitiveBatch

ROOT = Path(__file__).resolve().parents[3]
X0 = 6.170
HEIGHT = 5.30
WARD = '绿荫南埠  |  Luyin South Bank'
_section = None


def _shore(x):
    return 6 * math.pi - .035 + .012 * math.sin((x - 4.6) * 4.2)


S0 = _shore(X0) - .060


def near(x):
    return (_shore(X0 + x / 1000) - S0) * 1000


def far(x):
    km = X0 + x / 1000
    taper = min(1, max(0, (km - 3.80) / .40)) * min(1, max(0, (6.57 - km) / .58))
    return near(x) + 23 + taper * (340 + 75 * math.sin((km - 4.3) * 2.8))


def point(x, y, z):
    a = (S0 + y / 1000) / 4
    r = 4 - (HEIGHT + z) / 1000
    return Vector((X0 + x / 1000, r * math.cos(a), r * math.sin(a)))


def basis(x, y, z):
    a = (S0 + y / 1000) / 4
    c, s = math.cos(a), math.sin(a)
    m = Matrix(((1, 0, 0), (0, -s, -c), (0, c, -s))).to_4x4()
    m.translation = point(x, y, z)
    return m


def survey_matrix(x, y, z, rotation=0):
    return basis(x, y, z) @ Matrix.Rotation(rotation, 4, 'Z') @ Matrix.Scale(.001, 4)


def section(name=None):
    global _section
    if name:
        root = bpy.data.collections.get(WARD)
        if root is None:
            root = bpy.data.collections.new(WARD)
            bpy.context.scene.collection.children.link(root)
        full = '南埠 / ' + name
        _section = bpy.data.collections.get(full)
        if _section is None:
            _section = bpy.data.collections.new(full)
            root.children.link(_section)
    return _section


def mat(name, rgb, rough=.6, metal=0, grain=0, emission=0):
    name = 'South Bank / ' + name
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for key, value in [('Base Color', (*rgb, 1)), ('Roughness', rough), ('Metallic', metal),
                       ('Emission Color', (*rgb, 1)), ('Emission Strength', emission)]:
        bs.inputs[key].default_value = value
    if grain:
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = 1 / grain
        tex.inputs['Detail'].default_value = 3
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], tex.inputs[0])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        for stop, mult in zip(ramp.color_ramp.elements, (.73, 1.23)):
            stop.color = (*[min(1, v * mult) for v in rgb], 1)
        nt.links.new(tex.outputs['Fac'], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], bs.inputs['Base Color'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value = min(.0000018, grain * .000035)
        bump.inputs['Strength'].default_value = .18
        nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return m


class Batch(PrimitiveBatch):
    """Editable metre meshes with a local origin; every vertex follows the drum."""

    def finish(self, name):
        if not self.vertices:
            return None
        vertices = np.asarray(self.vertices, dtype=np.float64)
        cx, cy, cz = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
        angle = (vertices[:, 1] - cy) / 4000
        radius = 4000 - HEIGHT - vertices[:, 2]
        local = np.column_stack((vertices[:, 0] - cx, radius * np.sin(angle),
                                 4000 - HEIGHT - cz - radius * np.cos(angle)))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(local.tolist(), [], self.faces)
        for m in self.slots:
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        section().objects.link(obj)
        obj.matrix_world = survey_matrix(cx, cy, cz)
        return obj


def label(name, body, at, size, normal, material):
    data = bpy.data.curves.new(name, 'FONT')
    data.body = body
    font = 'NotoSansSC-VF.ttf' if not body.isascii() else 'NotoSansJP-Bold.ttf'
    data.font = bpy.data.fonts.load(str(ROOT / 'media/fonts' / font), check_existing=True)
    data.size = size
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.resolution_u = 4
    data.materials.append(material)
    o = bpy.data.objects.new(name, data)
    section().objects.link(o)
    front = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(front).normalized()
    orient = Matrix((right, front.cross(right), front)).transposed().to_4x4()
    o.matrix_world = survey_matrix(*at) @ orient
    return o
