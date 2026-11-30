"""Refit the two near-side removable return-air panels for the axial gallery still.

Coordinates in metres under the existing elevator datum. The other eight panels,
joint strips, cabin, tracks, and rail fittings share the original batches.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exterior import MeshBatch


REFIT = 'Gallery refit / near-side return air'
CENTRES = (4.6, 7.3)
DECK_PARTS = (
    ('Gallery | expansion joints, grilles and tactile nosings', 272),
    ('Glazing gaskets, protected conduits and recessed tracks', 16),
    ('Service fittings, translation rails and floor hardware', 32),
)


def remove_old_panels(obj, per_panel):
    """Cut only the disconnected original hatch pieces from each shared batch."""
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        remove = []
        for y in CENTRES:
            near = [v for v in bm.verts if abs(v.co.x - 6) < .871
                    and abs(v.co.y - y) < .491 and .002 < v.co.z < .065]
            if len(near) != per_panel:
                raise ValueError(f'{obj.name}, y={y}: expected {per_panel} original hatch vertices, found {len(near)}.')
            remove.extend(near)
        bmesh.ops.delete(bm, geom=remove, context='VERTS')
        bm.to_mesh(obj.data)
        obj.data.update()
    finally:
        bm.free()


def metal(name, rgb, metallic, roughness, brushed=False):
    mat = bpy.data.materials.new('Gallery hatch / ' + name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if brushed:
        # Keep grain aligned along the long axis of both interchangeable covers.
        coord = tree.nodes.new('ShaderNodeTexCoord')
        stretch = tree.nodes.new('ShaderNodeVectorMath')
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (8, 440, 80)
        tree.links.new(coord.outputs['Object'], stretch.inputs[0])
        grain = tree.nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value = 1
        grain.inputs['Detail'].default_value = 2
        tree.links.new(stretch.outputs[0], grain.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeMapRange')
        ramp.inputs['To Min'].default_value = roughness - .085
        ramp.inputs['To Max'].default_value = roughness + .105
        tree.links.new(grain.outputs['Fac'], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], bsdf.inputs['Roughness'])
    return mat


def outline(cx, cy, w, h, radius):
    points = []
    for i, (dx, dy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        centre = (cx + dx * (w / 2 - radius), cy + dy * (h / 2 - radius))
        for step in range(6):
            angle = (i + step / 5) * math.pi / 2
            points.append((centre[0] + radius * math.cos(angle),
                           centre[1] + radius * math.sin(angle)))
    return points


def circle(cx, cy, r, n=24, angle=0):
    return [(cx + r * math.cos(angle+i*math.tau/n), cy + r * math.sin(angle+i*math.tau/n))
            for i in range(n)]


def face(batch, ring, z, mat):
    batch.append([(x, y, z) for x, y in ring], [tuple(range(len(ring)))], mat)


def band(batch, outer, upper_z, inner, lower_z, mat, inward=False):
    # When the lower ring is a hole, the quad normals face the interior.
    n = len(outer)
    points = [(x, y, upper_z) for x, y in outer] + [(x, y, lower_z) for x, y in inner]
    quads = [(j, (j+1) % n, n+(j+1) % n, n+j) for j in range(n)]
    if not inward:
        quads = [tuple(reversed(q)) for q in quads]
    batch.append(points, quads, mat)


def cut_face(batch, contour, cutouts, z, mat):
    verts, loops = [], []
    for poly in [contour, *cutouts]:
        loops.append(list(range(len(verts), len(verts)+len(poly))))
        verts.extend(Vector(p) for p in poly)
    # Mode 2 triangulates the area between the outer and nested hole contours.
    v, _, triangles, _, _, _ = delaunay_2d_cdt(verts, [], loops, 2, 1.e-7)
    batch.append([(p.x, p.y, z) for p in v], triangles, mat)


def make_hatch(col, lift, y, index, mats):
    brushed, edge, gunmetal, seal, well, ink = mats
    hardware = MeshBatch()
    cover = MeshBatch()
    cx = 6.
    skirt = outline(cx, y, 1.738, .976, .085)
    sill = outline(cx, y, 1.721, .958, .079)
    band(cover, sill, .013, skirt, .001, gunmetal)
    gasket = outline(cx, y, 1.705, .942, .074)
    band(cover, sill, .013, gasket, .013, seal, inward=True)
    lip = outline(cx, y, 1.688, .924, .067)
    band(cover, lip, .020, gasket, .013, edge)

    holes = []
    # Paired slots terminate in radiused ends. Each has a rolled edge, a dark
    # vertical throat, a tilted internal vane, and a backed plenum beneath.
    for i in range(9):
        x = cx - .428 + i * .107
        for side in (-1, 1):
            yy = y + side * .144
            mouth = outline(x, yy, .049, .224, .023)
            inner = outline(x, yy, .042, .216, .019)
            holes.append(mouth)
            band(cover, mouth, .020, inner, .016, edge, inward=True)
            band(cover, inner, .016, inner, .005, gunmetal, inward=True)
            face(cover, inner, .003, well)
            vane = [(x-.017, yy-.088, .006), (x+.007, yy-.088, .013),
                    (x+.007, yy+.088, .013), (x-.017, yy+.088, .006)]
            hardware.append(vane, [(0, 1, 2, 3)], gunmetal)

    # Flush U-pulls stow against a black pocket. Two trunnions hold each grip.
    for end in (-1, 1):
        px = cx + end * .651
        mouth = outline(px, y, .153, .354, .03)
        pocket = outline(px, y, .141, .341, .026)
        holes.append(mouth)
        band(cover, mouth, .020, pocket, .015, edge, inward=True)
        band(cover, pocket, .015, pocket, .004, gunmetal, inward=True)
        face(cover, pocket, .003, well)
        # U stamped from solid alloy with rounded outside corners. Its free edge
        # leaves room for the fingers to lift the grip out of its recess.
        u = [(-.035,-.127), (.021,-.127), (.039,-.112), (.039,.112),
             (.021,.127), (-.035,.127), (-.035,.103), (.010,.103),
             (.015,.096), (.015,-.096), (.010,-.103), (-.035,-.103)]
        if end < 0:
            u = [(-x, yy) for x, yy in reversed(u)]
        grip = [(px+a, y+b) for a, b in u]
        band(hardware, grip, .018, grip, .010, gunmetal)
        face(hardware, grip, .018, edge)
        for dy in (-.120, .120):
            hinge = outline(px-end*.037, y+dy, .025, .053, .006)
            band(hardware, hinge, .019, hinge, .005, gunmetal)
            face(hardware, hinge, .019, gunmetal)

    for i, (dx, dy) in enumerate(((-.735,-.355), (.735,-.355), (.735,.355), (-.735,.355))):
        x, yy = cx+dx, y+dy
        rotation = .24+i*.73+index*.53
        countersink = circle(x, yy, .030, angle=rotation)
        seat = circle(x, yy, .026, angle=rotation)
        holes.append(countersink)
        band(cover, countersink, .020, seat, .015, gunmetal, inward=True)
        head = circle(x, yy, .0248, angle=rotation)
        band(hardware, head, .018, seat, .015, edge)
        # Broach profile in four samples per side shares the 24 head vertices.
        corners = [Vector(p) for p in circle(x, yy, .010, 6, rotation)]
        socket = [tuple(p.lerp(corners[(j+1) % 6], t/4))
                  for j, p in enumerate(corners) for t in range(4)]
        band(hardware, head, .018, socket, .018, edge, inward=True)
        band(hardware, socket, .018, socket, .010, gunmetal, inward=True)
        face(hardware, socket, .010, well)
    cut_face(cover, lip, holes, .020, brushed)
    for batch, desc in ((cover, 'return grille and seals'), (hardware, 'flat pulls, vanes and captive screws')):
        obj = batch.make(f'Gallery refit / {index:02} / {desc}', col)
        obj.parent = lift

    text = bpy.data.curves.new('Return grille service index', 'FONT')
    text.body = f'RA / {index:02}'
    text.size = .052
    text.space_character = 1.08
    text.align_x = 'CENTER'
    text.align_y = 'CENTER'
    text.resolution_u = 3
    text.materials.append(ink)
    tag = bpy.data.objects.new(f'Gallery refit / {index:02} / stamped index', text)
    col.objects.link(tag)
    tag.parent = lift
    tag.location = (cx-.26, y-.35, .02035)
    tag.rotation_euler.z = -math.pi / 2


def build(scene):
    if REFIT in bpy.data.collections:
        return bpy.data.collections[REFIT]
    originals = [scene.objects[name] for name, count in DECK_PARTS]
    lift = originals[0].parent
    for obj, (_, count) in zip(originals, DECK_PARTS):
        remove_old_panels(obj, count)
    col = bpy.data.collections.new(REFIT)
    originals[0].users_collection[0].children.link(col)
    mats = (
        metal('satin titanium cover', (.194,.207,.198), .72, .41, True),
        metal('machined chamfers and pulls', (.37,.39,.365), .81, .33, True),
        metal('phosphated blade and frame', (.084,.101,.101), .65, .44),
        metal('compressed gasket', (.015,.020,.020), .02, .73),
        metal('plenum interior', (.022,.028,.028), .29, .63),
        metal('service index infill', (.46,.46,.38), .27, .57),
    )
    for i, y in enumerate(CENTRES, 1):
        make_hatch(col, lift, y, i, mats)
    return col
