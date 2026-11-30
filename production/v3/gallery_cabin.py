"""Tailored passenger seats and an interior glazing sill for the axial gallery still."""
from bisect import bisect_right
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exterior import MeshBatch
from v2.transfer import box, sleeve
from industrial_quay import shot_visibility


DONOR = "Four formed pressure-car seats / shell, backing and pedestal"
SHARED = "Chair restraints, buckles and fixed translation handles"
CLAMPS = "Service fittings, translation rails and floor hardware"
HANDLES = (5.12, 8.29, 9.55)
NAME = "Gallery still / upholstered pressure-car seats"
HANDLE_NAME = "Gallery still / curved window grips and compression fittings"
SEATS = ((6.42, 10.29), (7.54, 10.29), (8.66, 10.29), (9.78, 10.59))


def woven(name, colour, sheen):
    material = bpy.data.materials.new("Gallery cabin / " + name)
    material.diffuse_color = (*colour, 1)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = .75
    shader.inputs["Sheen Weight"].default_value = sheen
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 210
    noise.inputs["Detail"].default_value = 1
    links.new(coord.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    for key, mul in zip(ramp.color_ramp.elements, (.78, 1.15)):
        key.color = tuple(k*mul for k in colour) + (1,)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    return material


def original_fitting_groups(source):
    """Locate complete seat and window-grip islands in the two shared donor batches."""
    bm = bmesh.new()
    bm.from_mesh(source.data)
    groups = [[] for _ in range(len(SEATS)+len(HANDLES))]
    seen = set()
    for seed in bm.verts:
        if seed in seen:
            continue
        stack, vertices = [seed], []
        seen.add(seed)
        while stack:
            v = stack.pop()
            vertices.append(v)
            for edge in v.link_edges:
                adjacent = edge.other_vert(v)
                if adjacent not in seen:
                    seen.add(adjacent)
                    stack.append(adjacent)
        if source.name == SHARED:
            for i, (x, y) in enumerate(SEATS):
                if all(abs(v.co.x-x) < .46 and y-.60 < v.co.y < y+.18 and .74 < v.co.z < 1.66
                       for v in vertices):
                    groups[i].append(vertices)
                    break
        for j, x in enumerate(HANDLES):
            y = 8.438 + max(0, x-8.6)*.29
            if source.name == SHARED:
                match = all(abs(v.co.x-x)<.042 and y-.251 < v.co.y < y+.032 and .965 < v.co.z < 1.702 for v in vertices)
            else:
                match = len(vertices)==8 and all(abs(v.co.x-x)<.081 and abs(v.co.y-y)<.033 and
                                                 min(abs(v.co.z-1.),abs(v.co.z-1.67))<.059 for v in vertices)
            if match:
                groups[len(SEATS)+j].append(vertices)
                break
    lengths = [sorted(map(len, group)) for group in groups]
    expected = ([[8]*4+[24]*8 for _ in SEATS] + [[32]*7+[36] for _ in HANDLES]
                if source.name == SHARED else [[] for _ in SEATS]+[[8]*2 for _ in HANDLES])
    if lengths != expected:
        bm.free()
        raise RuntimeError(f"Cabin fitting signature has changed in {source.name}: {lengths}")
    return bm, [v for group in groups for island in group for v in island]


def tube(batch, points, radius, mat, n=10):
    points = [Vector(p) for p in points]
    verts, faces = [], []
    previous = None
    for j, p in enumerate(points):
        direction = (points[min(len(points)-1, j+1)]-points[max(0, j-1)]).normalized()
        if previous is None:
            basis = Vector((0, 0, 1)) if abs(direction.z) < .8 else Vector((0, 1, 0))
        else:
            basis = previous
        u = (basis-direction*direction.dot(basis)).normalized()
        v = direction.cross(u)
        previous = u
        r = radius[j] if isinstance(radius, (tuple, list)) else radius
        verts.extend(p+r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n)) for i in range(n))
    for j in range(len(points)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            faces.append((a, b, b+n, a+n))
    faces.extend([tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))])
    batch.append(verts, faces, mat)


# Centreline in local metres; the pan is 43 cm above the cabin floor.
# The flared shoulder returns curve forwards to support a restrained passenger.
PROFILE = [(-.535,.832,.269), (-.553,.871,.296), (-.531,.906,.317), (-.450,.908,.329),
           (-.300,.889,.338), (-.115,.875,.328), (-.025,.889,.316), (.037,.929,.310),
           (.073,1.005,.315), (.097,1.133,.322), (.116,1.250,.332), (.144,1.382,.335),
           (.182,1.516,.324), (.209,1.615,.298), (.224,1.684,.278), (.221,1.738,.250)]
DISTANCE = [0.]
for left, right in zip(PROFILE, PROFILE[1:]):
    DISTANCE.append(DISTANCE[-1]+math.dist(left[:2], right[:2]))


class Seat:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def surface(self, u, t, depth=0):
        length = max(0., min(t, 1.))*DISTANCE[-1]
        i = max(0, min(len(PROFILE)-2, bisect_right(DISTANCE, length)-1))
        f = (length-DISTANCE[i])/(DISTANCE[i+1]-DISTANCE[i])
        a, b = PROFILE[i], PROFILE[i+1]
        y, z, w = [p+(q-p)*f for p, q in zip(a, b)]
        dy, dz = b[0]-a[0], b[1]-a[1]
        inv = 1/math.hypot(dy, dz)
        forward = max(0., min(1., (z-.89)/.28))
        top = max(0., (z-1.63)/.108)
        return Vector((self.x+w*u,
                       self.y+y-.096*forward*u*u-dz*inv*depth,
                       z+.025*(1-forward)*u*u-.045*top*abs(u)**4+dy*inv*depth))

    def layer(self, batch, t0, t1, half, bevel, thickness, face, wing, edge):
        # A four-sided closed skin. Both the cushion crown and the rounded corners
        # turn continuously into the piping; no intersections at the seat-to-back bend.
        rows, cols = 32, 24
        pts, polygons, materials = [], [], []
        def sample(i, j, back=False):
            v, u = j/rows, 2*i/cols-1
            d = min(v, 1-v)
            corner = max(0., 1-d/.115)
            width = half - .12*corner*corner
            # At the head and front of the pad the foam tapers into the cover seam.
            crown = min(1., d/.14, (1-abs(u))/.22)
            height = bevel + (thickness*(.46+.54*math.sin(crown*math.pi/2)) if not back else -.004)
            return self.surface(u*width, t0+(t1-t0)*v, height)
        for back in (False, True):
            pts.extend(sample(i, j, back) for j in range(rows+1) for i in range(cols+1))
        n = cols+1
        count = n*(rows+1)
        def add(indices, mat):
            polygons.append(indices)
            materials.append(mat)
        for j in range(rows):
            for i in range(cols):
                k = j*n+i
                quad = (k, k+1, k+n+1, k+n)
                add(quad, face if 3 <= i < cols-3 else wing)
                add(tuple(count+a for a in quad[::-1]), edge)
        rim = list(range(n)) + [j*n+cols for j in range(1, rows+1)]
        rim += [rows*n+i for i in range(cols-1, -1, -1)] + [j*n for j in range(rows-1, 0, -1)]
        for a, b in zip(rim, rim[1:]+rim[:1]):
            add((a, count+a, count+b, b), edge)
        start = len(batch.indices)
        batch.append(pts, polygons, face)
        for mat in (wing, edge):
            if mat not in batch.materials:
                batch.materials.append(mat)
        batch.indices[start:] = [batch.materials.index(mat) for mat in materials]


def build(scene):
    if NAME in scene.objects:
        return scene.objects[NAME]
    old, grip = scene.objects[DONOR], scene.objects[SHARED]
    lift = old.parent
    materials = bpy.data.materials
    outer = materials["V2 North / Deep marine seat shell"]
    slate = materials["V2 North / Secondary galvanized members"]
    edge = materials["V2 North / Machined aluminium contact face"]
    soot = materials["V2 North / Blackened equipment pocket"]
    amber = materials["V2 North / Muted orange safety coat"]
    cloth = woven("moss-green seat moquette", (.153,.255,.221), .24)
    bolster = woven("bound petrol textile", (.076,.145,.139), .21)
    web = woven("ochre restraint webbing", (.25,.140,.066), .16)
    stitch = woven("undyed cover seam", (.248,.319,.266), .12)
    lining = MeshBatch()
    handles = MeshBatch()
    soft, frame = MeshBatch(), MeshBatch()
    for x, y in SEATS:
        path = Seat(x, y)
        path.layer(soft, 0., 1., 1., -.024, .027, outer, outer, slate)
        for lo, hi in ((.055, .435), (.448, .837), (.852, .983)):
            path.layer(soft, lo, hi, .926, .007, .042, cloth, bolster, bolster)
            for side in (-1, 1):
                line = [path.surface(side*.691, lo+(hi-lo)*j/22, .049) for j in range(2, 21)]
                tube(soft, line, .0025, stitch, 6)
        # Separately fixed shoulder webbing follows the actual upholstered surface.
        for side in (-1, 1):
            count = 24
            vs = []
            for i in range(count):
                f = i/(count-1)
                t = .835 - .466*f
                u = side*(.67-.52*f)
                vs.extend(path.surface(u+du, t, .057) for du in (-.061,.061))
            soft.append(vs, [(i*2,i*2+1,i*2+3,i*2+2) for i in range(count-1)], web)
            socket = path.surface(side*.67, .837, .048)
            tube(frame, (socket+Vector((-.028,0,0)),socket+Vector((.028,0,0))), .011, soot, 12)
            # One-piece swept arm and an overmoulded palm rest land on a real bracket.
            box(frame, (x+side*.305, y-.06, .848), (.095,.130,.084), outer)
            arm_x = x+side*.365
            arm = [(x+side*.292,y-.055,.846),(x+side*.332,y-.055,.854),
                   (arm_x,y-.055,.882),(arm_x,y-.050,1.015),(arm_x,y-.061,1.065),
                   (arm_x,y-.095,1.088),(arm_x,y-.142,1.095),(arm_x,y-.390,1.095)]
            tube(frame, arm, .021, slate, 16)
            palm = [(-.139,1.095),(-.145,1.097),(-.161,1.099),(-.386,1.099),(-.408,1.096),(-.422,1.093),(-.426,1.092)]
            tube(frame, [(arm_x,y+off,z) for off,z in palm], (.022,.028,.031,.031,.027,.014,.004), outer, 20)
            tube(frame, [(x+side*.334,y-.055,.886),(x+side*.391,y-.055,.886)], .030, slate, 20)
            sleeve(frame, (x+side*.390,y-.055,.886), (x+side*.393,y-.055,.886), .014, soot, 6)
        buckle = path.surface(0, .369, .057)
        box(frame, buckle, (.119,.068,.024), slate)
        box(frame, (buckle.x,buckle.y-.005,buckle.z+.015), (.069,.040,.009), amber)
        # The car floor is z=.52. Fit each base to that datum and bridge to the seat pan.
        box(frame, (x,y-.12,.538), (.448,.474,.034), soot)
        box(frame, (x,y-.08,.668), (.190,.178,.255), slate)
        box(frame, (x,y-.137,.791), (.469,.391,.043), outer)
        for side in (-1,1):
            tube(frame, [(x+side*.089,y-.143,.646),(x+side*.205,y-.282,.815)], .021, slate, 12)
    # Three shallow ribs and a graphite gasket on the passenger side of the sill;
    # the curved-end sections meet on the same polygon corners as the glazing.
    inner_sill = [(4.,8.5),(8.6,8.5),(11.3,9.45)]
    for left, right in zip(inner_sill, inner_sill[1:]):
        dx, dy = right[0]-left[0], right[1]-left[1]
        length = math.hypot(dx, dy)
        normal = Vector((-dy/length,dx/length,0))
        for offset, z, r, material in ((.013,.843,.009,soot),(.042,.839,.006,slate),
                                       (.064,.838,.004,edge),(.083,.837,.005,slate)):
            p = Vector((*left,z))+normal*offset
            q = Vector((*right,z))+normal*offset
            tube(lining, (p,q), r, material, 12)
    elastomer = bpy.data.materials.new("Gallery cabin / textured amber grip rubber")
    elastomer.diffuse_color = (.31,.119,.044,1)
    elastomer.use_nodes = True
    rubber_shader = next(n for n in elastomer.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    rubber_shader.inputs["Base Color"].default_value = elastomer.diffuse_color
    rubber_shader.inputs["Roughness"].default_value = .61
    for x in HANDLES:
        slope = .95/2.7 if x>8.6 else 0.
        normal = Vector((-slope,1.,0.)).normalized()
        at = Vector((x, 8.5+(x-8.6)*slope, 0.))
        def on_glass(distance, z):
            return at - normal*distance + Vector((0,0,z))
        lower, upper, bend = 1.014, 1.658, .083
        for height in (lower, upper):
            # Matched inner and outer plates sandwich the pane. Each diameter is
            # carried through the glass on a sleeve isolated by rubber face seals.
            mount = [(-.024,.037),(-.023,.047),(-.019,.052),(-.010,.052),
                     (-.007,.055),(.007,.055),(.010,.058),(.016,.057),(.021,.051),
                     (.027,.050),(.032,.042),(.034,.036),(.041,.036),(.045,.030),(.065,.030)]
            band_materials = (slate,slate,slate,soot,soot,soot,soot,slate,slate,edge,slate,soot,slate,slate)
            for i, ((a,ra),(b,rb)) in enumerate(zip(mount,mount[1:])):
                tube(handles, (on_glass(a,height),on_glass(b,height)), (ra,rb), band_materials[i], 32)
        points = [on_glass(.055, lower)]
        for i in range(17):
            a = i*math.pi/32
            points.append(on_glass(.107+bend*math.sin(a), lower+bend*(1-math.cos(a))))
        for i in range(17):
            a = i*math.pi/32
            points.append(on_glass(.107+bend*math.cos(a), upper-bend*(1-math.sin(a))))
        points.append(on_glass(.055, upper))
        tube(handles, points, .024, slate, 24)
        # Shallow, moulded traction channels in the normal grip area.
        grip_shapes = [(1.172,.025),(1.176,.033),(1.183,.036),(1.195,.037)]
        for i in range(9):
            z = 1.211+i*.031
            grip_shapes.extend(((z-.003,.037),(z-.001,.035),(z+.001,.035),(z+.003,.037)))
        grip_shapes.extend(((1.481,.037),(1.491,.036),(1.497,.032),(1.500,.025)))
        tube(handles, [on_glass(.190,z) for z,r in grip_shapes], [r for z,r in grip_shapes], elastomer, 32)
        for z in (1.170,1.501):
            tube(handles, (on_glass(.190,z-.004),on_glass(.190,z+.004)), .029, soot, 24)
    # Empty only the donor dedicated to these four seats, retaining its action and
    # collection behaviour. The glazing, rear seats and remaining metalwork stay in place.
    for source in (grip, scene.objects[CLAMPS]):
        bm, vertices = original_fitting_groups(source)
        bmesh.ops.delete(bm, geom=vertices, context="VERTS")
        bm.to_mesh(source.data)
        source.data.update()
        bm.free()
    old.data.clear_geometry()
    for batch, name, bevel in ((soft,NAME,0), (frame,"Gallery still / seat armatures and armrests",.003),
                               (lining,"Gallery still / inboard sill and seals",0), (handles,HANDLE_NAME,0)):
        obj = batch.make(name, old.users_collection[0], bevel)
        obj.parent = lift
        shot_visibility(obj, old)
        if "visibility_channels" in old:
            obj["visibility_channels"] = old["visibility_channels"]
        if bevel:
            obj.modifiers[0].segments = 3
        if batch is soft or batch is handles:
            obj.data.polygons.foreach_set("use_smooth", [True]*len(obj.data.polygons))
    return scene.objects[NAME]
