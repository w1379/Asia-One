"""Graphite traction tiles and flush retainers for the native 4:3 still."""
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exterior import MeshBatch


def coating(original, grain, slot):
    mat = original.copy()
    mat.name = f'Gallery print / sintered graphite deck {slot}'
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in list(tree.nodes):
        if n.type not in {'BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'}:
            tree.nodes.remove(n)
    shader.inputs['Metallic'].default_value = .34
    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeVectorMath')
    mapping.operation = 'ADD'
    mapping.inputs[1].default_value = (slot*.347, slot*.231, 0)
    tree.links.new(coords.outputs['Object'], mapping.inputs[0])
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.image = grain
    tree.links.new(mapping.outputs[0], texture.inputs['Vector'])
    colour = tree.nodes.new('ShaderNodeValToRGB')
    base = .104 + .0028 * slot
    for point, pos, scale in zip(colour.color_ramp.elements, (.17, .41), (.70, 1.25)):
        point.position = pos
        point.color = (base*scale*.86, base*scale*.91, base*scale, 1)
    # The raw grain is subpixel away from the camera. The millimetre clusters
    # in the binder keep the grain visible at intermediate viewing distances.
    binder = tree.nodes.new('ShaderNodeTexNoise')
    binder.inputs['Scale'].default_value = 57
    binder.inputs['Detail'].default_value = 2.4
    tree.links.new(mapping.outputs[0], binder.inputs['Vector'])
    bias = tree.nodes.new('ShaderNodeMapRange')
    for key, value in [('From Min', .2), ('From Max', .8), ('To Min', -.075), ('To Max', .075)]:
        bias.inputs[key].default_value = value
    tree.links.new(binder.outputs['Fac'], bias.inputs[0])
    grain_height = tree.nodes.new('ShaderNodeMath')
    grain_height.operation = 'ADD'
    tree.links.new(texture.outputs['Color'], grain_height.inputs[0])
    tree.links.new(bias.outputs[0], grain_height.inputs[1])
    tree.links.new(grain_height.outputs[0], colour.inputs[0])
    tree.links.new(colour.outputs[0], shader.inputs['Base Color'])

    rough = tree.nodes.new('ShaderNodeMapRange')
    for key, value in [('From Min', .18), ('From Max', .42), ('To Min', .39), ('To Max', .58)]:
        rough.inputs[key].default_value = value
    tree.links.new(grain_height.outputs[0], rough.inputs['Value'])
    tree.links.new(rough.outputs[0], shader.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .36
    # Blender uses km for world-space bump distance. A grain is sub-millimetric.
    bump.inputs['Distance'].default_value = .00000125
    tree.links.new(grain_height.outputs[0], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    return mat


def fastener(batch, x, y, phase, rim_mat, drive_mat):
    # Three concentric bevels and an actual hex recess share the dark panel datum.
    n = 24
    verts = []
    rings = ((.0142, .0002), (.0137, .0010), (.0115, .00145), (.0043, .00145), (.0038, .00034))
    for level, (radius, z) in enumerate(rings):
        for j in range(n):
            angle = j*tau/n + phase
            # Radius to a hexagon measured from a vertex of the broached drive.
            r = radius if level < 3 else radius*cos(pi/6)/cos(j*tau/n % (pi/3)-pi/6)
            verts.append((x+r*cos(angle), y+r*sin(angle), z))
    for band in range(len(rings)-1):
        faces = [(j, (j+1)%n, (j+1)%n+n, j+n) for j in range(n)]
        batch.append(verts[band*n:(band+2)*n], faces, rim_mat if band in (1, 2) else drive_mat)
    batch.append(verts[-n:], [tuple(range(n))], drive_mat)


def build(scene, grain_file):
    floor = next(o for o in scene.objects if o.name.startswith('Gallery | pressure deck'))
    grain = bpy.data.images.load(str(grain_file), check_existing=True)
    grain.name = 'Gallery / graphite traction grain'
    grain.colorspace_settings.name = 'Non-Color'
    grain.pack()
    for index, mat in enumerate(list(floor.data.materials)):
        if 'Deck traction surface' in mat.name:
            floor.data.materials[index] = coating(mat, grain, index)

    # The old tiles end in mathematically sharp edges. A 2.5 mm radius catches
    # the grazing cabin light along the actual panel joints.
    bevel = floor.modifiers.new('Rolled edge of floor tiles', 'BEVEL')
    bevel.width = .0025
    bevel.segments = 3
    bevel.harden_normals = True
    floor.modifiers.new('Flat panel normals', 'WEIGHTED_NORMAL')
    fasteners = MeshBatch()
    seal = bpy.data.materials['LIFT · Vitreous seals']
    metal = bpy.data.materials['LIFT · Titanium gunmetal']
    for poly in floor.data.polygons:
        if poly.normal.z < .999 or abs(poly.center.z) > .0001 or len(poly.vertices) != 4:
            continue
        if not -2 < poly.center.x < 15 or not -3 < poly.center.y < 10:
            continue
        corners = [floor.data.vertices[i].co.copy() for i in poly.vertices]
        if any((corners[(i+1)%4]-v).length < .45 for i,v in enumerate(corners)):
            continue
        for j, p in enumerate(corners):
            v = p + .054*(corners[j-1]-p).normalized() + .054*(corners[(j+1)%4]-p).normalized()
            fastener(fasteners, v.x, v.y, poly.index*.74 + j*.47, metal, seal)
    screws = fasteners.make('Gallery print / captive floor tile screws', floor.users_collection[0])
    screws.parent = floor.parent
    return floor
