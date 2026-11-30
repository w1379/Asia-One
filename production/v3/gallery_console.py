"""North gallery passenger terminal, built in local metres on the existing lift.

The display artwork reads from lower-left UV (0, 0) to upper-right (1, 1).
The original lift and set retain their own scene and mesh datablocks on disk.
"""
from math import cos, radians, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exterior import MeshBatch


NAME = 'A / North gallery passenger terminal'
Z = Vector((0, 0, 1))


def remove_old_terminal(scene):
    old = scene.objects['Station | traveller information lectern']
    # Gallery visibility animation reopens the old object during shutter sampling.
    # Give its dedicated object an empty mesh in this in-memory version.
    old.data = bpy.data.meshes.new('N01 / retired information lectern')
    old.hide_render = True
    old.hide_set(True)
    # V2 put the intercom enclosure, slots and switches into four larger meshes.
    # All of these pieces lie above the original 135 mm deck tie-down eyes.
    batches = {
        'Pressure-hoop forgings, dock sockets and intercom casing': 8,
        'Service fittings, translation rails and floor hardware': 72,
        'Glazing gaskets, protected conduits and recessed tracks': 48,
        'Status lights and contact switches': 64,
    }
    for name, expected in batches.items():
        obj = scene.objects[name]
        # In a saved refined scene the source datablock can still be inspected.
        source = obj.data
        mesh = bmesh.new()
        mesh.from_mesh(source)
        vertices = [v for v in mesh.verts if 7.7 < v.co.x < 8.9 and
                    3.46 < v.co.y < 4.99 and .16 < v.co.z < 1.35]
        if len(vertices) != expected:
            mesh.free()
            raise ValueError(f'Unexpected terminal parts in {name}')
        bmesh.ops.delete(mesh, geom=vertices, context='VERTS')
        obj.data = source.copy()
        mesh.to_mesh(obj.data)
        mesh.free()
        obj.data.update()


def coating(name, rgb, metal, roughness, grain=0, glow=0):
    mat = bpy.data.materials.new('N01 / ' + name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = roughness
    if grain:
        tex = tree.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = grain
        tex.inputs['Detail'].default_value = 2
        coord = tree.nodes.new('ShaderNodeTexCoord')
        tree.links.new(coord.outputs['Object'], tex.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeMapRange')
        ramp.inputs['To Min'].default_value = roughness - .075
        ramp.inputs['To Max'].default_value = roughness + .075
        tree.links.new(tex.outputs['Fac'], ramp.inputs['Value'])
        tree.links.new(ramp.outputs['Result'], shader.inputs['Roughness'])
    if glow:
        shader.inputs['Emission Color'].default_value = (*rgb, 1)
        shader.inputs['Emission Strength'].default_value = glow
    return mat


def rounded_rect(width, height, radius):
    """Counterclockwise outline in the part's own face plane."""
    w, h = width / 2, height / 2
    r = min(radius, w, h)
    points = []
    for cx, cy, angle in ((w-r, h-r, 0), (-w+r, h-r, 90),
                          (-w+r, -h+r, 180), (w-r, -h+r, 270)):
        for i in range(7):
            a = radians(angle + i * 15)
            points.append((cx + r*cos(a), cy + r*sin(a)))
    return points


def shell(mesh, origin, u, v, levels, mats):
    """Loft equal-winding profiles. Each level stores a 2D outline and normal offset."""
    n = u.cross(v).normalized()
    rows = [[origin + u*x + v*y + n*z for x, y in outline] for outline, z in levels]
    count = len(rows[0])
    mesh.append(rows[0], [tuple(reversed(range(count)))], mats[0])
    for lo, hi, mat in zip(rows, rows[1:], mats):
        mesh.append(lo + hi, [(i, (i+1) % count, count+(i+1) % count, count+i)
                              for i in range(count)], mat)
    mesh.append(rows[-1], [tuple(range(count))], mats[-1])


def panel(mesh, center, u, v, w, h, depth, radius, bevel, mat, rim=None):
    """Front surface lies depth/2 along u cross v from center."""
    d = depth / 2
    b = min(bevel, depth * .44, radius * .8)
    outline = rounded_rect(w, h, radius)
    inset = rounded_rect(w-2*b, h-2*b, max(.0002, radius-b))
    shell(mesh, center, u, v, [(inset, -d), (outline, -d+b),
                              (outline, d-b), (inset, d)], [mat, mat, rim or mat])


def disk(mesh, center, u, v, levels, mats, sides=32):
    profiles = []
    for r, z in levels:
        # A half-pitch rotation aligns a flat along the top of hex recesses.
        profiles.append(([(r*cos((i+.5)*tau/sides), r*sin((i+.5)*tau/sides))
                          for i in range(sides)], z))
    shell(mesh, center, u, v, profiles, mats)


def pipe(mesh, start, end, radius, mat, sides=16):
    direction = (end-start).normalized()
    u = direction.cross(Z if abs(direction.z) < .9 else Vector((0, 1, 0))).normalized()
    v = direction.cross(u).normalized()
    disk(mesh, start, u, v, [(radius, 0), (radius, (end-start).length)], [mat], sides)


def label(collection, root, text, center, u, v, size, mat, align='CENTER'):
    curve = bpy.data.curves.new(text, 'FONT')
    curve.body = text
    font_path = Path(__file__).resolve().parents[2] / 'media/fonts/NotoSansJP-Bold.ttf'
    curve.font = bpy.data.fonts.load(str(font_path), check_existing=True)
    if not curve.font.packed_file:
        curve.font.pack()
    curve.align_x = align
    curve.align_y = 'CENTER'
    curve.size = size
    curve.space_character = 1.06
    curve.materials.append(mat)
    obj = bpy.data.objects.new('N01 / marking / ' + text, curve)
    collection.objects.link(obj)
    obj.parent = root
    orient = Matrix((u, v, u.cross(v))).transposed().to_4x4()
    orient.translation = center
    obj.matrix_basis = orient


def screen(collection, root, center, u, v, width, image):
    """Place raw artwork on the luminous layer of a laminated, matte display."""
    if not image.packed_file:
        image.pack()
    height = width / 1.65
    mat = coating('Optically bonded wayfinding display', (.043, .066, .068), .04, .34)
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Specular IOR Level'].default_value = .19
    shader.inputs['Emission Strength'].default_value = .76
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.image = image
    texture.extension = 'EXTEND'
    tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    tree.links.new(texture.outputs['Color'], shader.inputs['Emission Color'])
    # Trim the active area to the outline of the glass inside the black mask.
    uv_xy = rounded_rect(width, height, .022)
    me = bpy.data.meshes.new('N01 / active glass')
    me.from_pydata([center + x*u + y*v for x, y in uv_xy], [], [tuple(range(len(uv_xy)))])
    me.materials.append(mat)
    uv = me.uv_layers.new(name='Display')
    for loop, (x, y) in zip(me.loops, uv_xy):
        uv.data[loop.index].uv = (x/width+.5, y/height+.5)
    me.update()
    obj = bpy.data.objects.new('N01 / passenger wayfinder LCD', me)
    collection.objects.link(obj)
    obj.parent = root


def build(scene, faceplate_path):
    image_file = Path(faceplate_path).resolve(strict=True)
    if NAME in bpy.data.collections:
        return bpy.data.collections[NAME]
    root = next(o for o in scene.objects if o.name.startswith('LIFT | Terminal origin'))
    remove_old_terminal(scene)
    collection = bpy.data.collections.new(NAME)
    root.users_collection[0].children.link(collection)
    image = bpy.data.images.load(str(image_file), check_existing=True)
    return assemble(collection, root, image, base_heading=11, head_heading=32,
                    pitch_degrees=64, cant_degrees=5)


def assemble(collection, root, image, *, base_heading, head_heading, pitch_degrees,
             cant_degrees):
    """Fabricate the six parts around a plumb axle at the existing floor outlet."""
    cast = coating('Storm teal powdercoat', (.061, .126, .134), .39, .39, 135)
    bone = coating('Warm grey powdercoat', (.58, .57, .49), .29, .41, 130)
    edge = coating('Satin aluminium tumble finish', (.46, .49, .47), .77, .31, 103)
    steel = coating('Dull stainless hardware', (.28, .31, .31), .72, .37, 96)
    shadow = coating('Dark pocket and boot seal', (.019, .027, .031), .12, .51)
    rubber = coating('Graphite elastomer', (.035, .045, .047), .08, .54, 200)
    amber = coating('Ochre keycap', (.60, .256, .050), .19, .43)
    porcelain = coating('Ivory key and marking', (.73, .75, .67), .10, .41, glow=.11)
    green = coating('Service lamp diffuser', (.24, .69, .52), .06, .34, glow=.7)

    # Both brackets are clocked about local +Z, measured from the gallery's +X.
    yaw = radians(base_heading)
    u = Vector((sin(yaw), -cos(yaw), 0))
    away = Vector((cos(yaw), sin(yaw), 0))
    foot = Vector((8.25, 4.20, 0))
    hardware = MeshBatch()

    def badge(point, h, k, radius):
        normal = h.cross(k)
        disk(hardware, point, h, k, [(radius, 0), (radius, .0025),
             (.86*radius, .0045)], [shadow, steel], 20)
        disk(hardware, point + normal*.0046, h, k,
             [(radius*.39, 0), (radius*.35, .0007)], [shadow], 6)

    # The flange has a compressible black gasket and four discrete foundation bolts.
    panel(hardware, foot+Z*.021, u, away, .87, .68, .036, .215, .009, rubber)
    panel(hardware, foot+Z*.062, u, away, .88, .68, .059, .210, .012, cast, steel)
    for x in (-.354, .354):
        for y in (-.246, .246):
            pt = foot + x*u + y*away + Z*.091
            disk(hardware, pt, u, away, [(.029, 0), (.029, .006), (.025, .009)], [shadow, steel])
            disk(hardware, pt, u, away, [(.018, .007), (.018, .020), (.015, .023)], [steel, edge], 6)

    # Two broad extrusions form a tapered spine with a gasketed kickplate.
    def upright(width, depth, z, shift):
        return ([(x, y+shift) for x, y in rounded_rect(width, depth, .057)], z)

    shell(hardware, foot, u, away, [upright(.56, .43, .091, 0), upright(.55, .417, .129, 0),
          upright(.438, .295, .208, 0), upright(.421, .287, .890, 0),
          upright(.458, .302, .964, 0)], [cast, cast, bone, cast])
    # On this face the camera sees both the front ID plaque and its service drawer.
    front = -away
    near = foot + front*.163 + Z*.53
    panel(hardware, near, u, Z, .361, .611, .037, .033, .009, shadow)
    panel(hardware, near+front*.027, u, Z, .337, .585, .029, .026, .009, cast)
    service = near+front*.043
    label(collection, root, 'N01', service+Z*.140, u, Z, .285, porcelain)
    label(collection, root, 'AXIAL TRANSFER', service+Z*.048, u, Z, .056, porcelain)
    for x in (-.134, .134):
        for z in (-.254, .252):
            badge(service+x*u+z*Z, u, Z, .0135)
    # Stamped louvers open downward in the service door, with a bright lower reveal.
    for j in range(5):
        pt = service + Z*(-.079-j*.028)
        panel(hardware, pt+.004*front, u, Z, .210, .019, .010, .007, .002, shadow)
        panel(hardware, pt+.008*front+.006*Z, u, Z, .214, .008, .010, .003, .002, steel)

    # Outboard conduit in a short, supported sweep to the deck gland.
    # Both connectors meet the flange and kickplate within the original footprint.
    sweep = [( .221, .006, .342), (.250, .006, .342), (.274, .006, .334),
             (.292, .006, .315), (.300, .006, .290), (.300, .006, .130)]
    points = [foot + x*u + y*away + z*Z for x, y, z in sweep]
    for a, b in zip(points, points[1:]):
        pipe(hardware, a, b, .020, rubber, 20)
    disk(hardware, points[0], away, Z, [(.037, -.015), (.037, .017), (.026, .030)], [steel, cast], 6)
    gland = foot + .300*u + .006*away
    disk(hardware, gland, u, away, [(.040, .090), (.040, .107), (.029, .117),
         (.027, .138)], [steel, cast, rubber], 12)
    for z in (.168, .181, .257, .269):
        disk(hardware, gland, u, away, [(.0223,z),(.0223,z+.004)], [steel], 18)

    # The stand stays plumb. A turntable and twin ears carry the axis on the
    # back of the display; the bottom edge clears the front of the column.
    disk(hardware, foot+Z*.956, u, away,
         [(.132,0),(.135,.012),(.128,.024),(.126,.033)], [cast, steel, rubber])
    head_yaw = radians(head_heading)
    across = Vector((sin(head_yaw), -cos(head_yaw), 0))
    depth = Vector((cos(head_yaw), sin(head_yaw), 0))
    pitch = radians(pitch_degrees)
    inclined = depth*cos(pitch) + Z*sin(pitch)
    cant = radians(cant_degrees)
    u = across*cos(cant) - inclined*sin(cant)
    v = inclined*cos(cant) + across*sin(cant)
    n = u.cross(v)
    center = foot + 1.315*Z

    def face(x, y, z=0):
        return center + x*u + y*v + z*n

    pivot = face(0, -.230, -.171)
    bracket = foot + Z*.995
    panel(hardware, bracket, across, depth, .516, .272, .070, .051, .009, cast)
    panel(hardware, face(0,-.195,-.153), u, v, .535,.178,.048,.043,.006, steel)
    for sign in (-1, 1):
        axle = pivot + .250*sign*u
        disk(hardware, axle, v, n*sign, [(.075,-.055),(.075,.002),(.070,.011),
             (.058,.016),(.042,.020)], [cast, steel, cast, steel])
        badge(axle+u*sign*.020, v, n*sign, .019)
    # Section of the terminal head: sloping rear grey casting, rubber seam,
    # annular aluminium shoulder and a removable deep-teal upper face.
    shell(hardware, center, u, v, [
        (rounded_rect(1.126, .520, .095), -.164),
        (rounded_rect(1.325, .682, .093), -.115),
        (rounded_rect(1.408, .756, .081), -.071),
        (rounded_rect(1.425, .774, .075), -.051),
        (rounded_rect(1.427, .775, .075), -.039),
        (rounded_rect(1.425, .774, .075), -.026),
        (rounded_rect(1.418, .770, .072), -.008),
        (rounded_rect(1.398, .749, .064), .004)
    ], [shadow, cast, bone, rubber, edge, bone, edge])
    panel(hardware, face(0, 0, .008), u, v, 1.370, .718, .013, .053, .005, cast)
    screen_x = -.158
    active_w = .985
    active_h = active_w/1.65
    panel(hardware, face(screen_x, 0, .021), u, v, active_w+.067, active_h+.067,
          .019, .044, .007, rubber)
    panel(hardware, face(screen_x, 0, .031), u, v, active_w+.024, active_h+.024,
          .009, .030, .003, shadow)
    screen(collection, root, face(screen_x, 0, .038), u, v, active_w, image)

    # The intercom module has an earpiece grille, a guarded call button
    # and a detented selector with a pale index.
    cx = .503
    panel(hardware, face(cx, 0, .019), u, v, .269, .643, .010, .025, .004, bone)
    panel(hardware, face(cx, .185, .027), u, v, .182, .114, .010, .025, .004, shadow)
    for i in range(5):
        panel(hardware, face(cx, .147+.018*i, .035), u, v,
              .146 if i in (0, 4) else .161, .008, .009, .004, .002, steel)
    label(collection, root, 'CALL', face(cx, .083, .025), u, v, .070, shadow)
    # Raised side guards let a gloved hand locate the ochre communication key.
    for offset in (-.084, .084):
        panel(hardware, face(cx+offset, .015, .04), u, v, .017, .082, .028, .008, .005, edge)
    panel(hardware, face(cx, .015, .031), u, v, .142, .083, .020, .029, .006, rubber)
    panel(hardware, face(cx, .015, .047), u, v, .122, .059, .022, .018, .008, amber)
    for i in (-1, 0, 1):
        panel(hardware, face(cx+.024*i, .015, .059), u, v, .006, .028, .003, .002, .001, bone)
    disk(hardware, face(cx, -.157, .024), u, v, [(.079,0),(.079,.007),(.074,.011),
         (.064,.016),(.063,.035),(.056,.042)], [steel, edge, shadow, rubber, cast])
    for i in range(16):
        angle = i*tau/16
        tang, rad = -sin(angle)*u+cos(angle)*v, cos(angle)*u+sin(angle)*v
        # u' cross v' follows the panel normal for a bevelled control edge.
        panel(hardware, face(cx, -.157, .054)+.063*rad, -tang, rad,
              .010,.005,.011,.002,.0015,steel)
    panel(hardware, face(cx, -.124, .069), u, v, .011,.035,.005,.003,.001,porcelain)
    label(collection, root, 'SELECT', face(cx, -.265, .025), u, v, .064, shadow)
    for x in (-.663, .665):
        for y in (-.320, .320):
            badge(face(x,y,.016), u,v, .0155)
    # Flush status light at the upper rim, with a short ceramic optical window.
    panel(hardware, face(.437, .284, .029), u, v, .067,.016,.008,.007,.002,shadow)
    panel(hardware, face(.437, .284, .034), u, v, .049,.008,.004,.003,.0015,green)

    node = hardware.make('N01 / terminal chassis, column and anchored flange', collection)
    node.parent = root
    node['Equipment'] = 'Passenger information and call terminal / North axial transfer'
    node['Panel inclination (degrees)'] = pitch_degrees
    return collection
