"""Fit sectional, undercut restraint tracks to the two existing deck recesses."""
import math
from pathlib import Path
import sys

import bmesh
import bpy

PRODUCTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PRODUCTION))
from exterior import MeshBatch
from v2.transfer import box, sleeve


TRACK_Y = (1.92, 3.12)
ANCHORS = ((5.00, 1.92), (6.35, 3.12))
PITCH = .1843
STATIONS = tuple(-4.54 + i*PITCH for i in range(61))
GASKETS = "Glazing gaskets, protected conduits and recessed tracks"
FITTINGS = "Service fittings, translation rails and floor hardware"
CASTINGS = "Pressure-hoop forgings, dock sockets and intercom casing"
LABEL = "Gallery still / sectional restraint tracks"


def part_key(x, y, z, height, count):
    return (round(x, 4), round(y, 4), round(z, 4), round(height, 4), count)


def original_parts():
    """Describe connected source parts by physical location and stock dimensions."""
    specs = {GASKETS: set(), FITTINGS: set(), CASTINGS: set()}
    for y in TRACK_Y:
        specs[GASKETS].add(part_key(1.02, y, .018, .025, 8))
        for dy in (-.047, .047):
            specs[FITTINGS].add(part_key(1.02, y+dy, .026, .027, 8))
        for i, x in enumerate(STATIONS):
            specs[GASKETS].add(part_key(x, y, .029, .006, 28))
            if i % 5 == 1:
                specs[GASKETS].add(part_key(x, y, .043, .006, 12))
                specs[FITTINGS].add(part_key(x, y, .036, .011, 8))
    for x, y in ANCHORS:
        specs[CASTINGS].add(part_key(x, y, .029, .048, 8))
    return specs


def remove_original_parts(scene):
    # The donor meshes also contain equipment worked on by other departments.
    # Validate all signatures before removing any island. Mesh indices are free to change.
    changes = []
    for name, expected in original_parts().items():
        source = scene.objects[name]
        bm = bmesh.new()
        bm.from_mesh(source.data)
        seen, selected, matches = set(), [], set()
        for seed in bm.verts:
            if seed in seen:
                continue
            pending, island = [seed], []
            seen.add(seed)
            while pending:
                vert = pending.pop()
                island.append(vert)
                for edge in vert.link_edges:
                    other = edge.other_vert(vert)
                    if other not in seen:
                        seen.add(other)
                        pending.append(other)
            xs, ys, zs = zip(*(v.co[:] for v in island))
            key = part_key((min(xs)+max(xs))/2, (min(ys)+max(ys))/2,
                           (min(zs)+max(zs))/2, max(zs)-min(zs), len(island))
            if key in expected:
                if key in matches:
                    raise ValueError(f"Ambiguous track fitting in {name}: {key}")
                matches.add(key)
                selected.extend(island)
        if matches != expected:
            bm.free()
            raise ValueError(f"Missing source restraint track fittings in {name}: {sorted(expected-matches)}")
        changes.append((source, bm, selected))
    for source, bm, selected in changes:
        bmesh.ops.delete(bm, geom=selected, context="VERTS")
        bm.to_mesh(source.data)
        source.data.update()
        bm.free()


def append_coloured(batch, verts, faces, materials):
    first = len(batch.indices)
    batch.append(verts, faces, materials[0])
    for mat in materials:
        if mat not in batch.materials:
            batch.materials.append(mat)
    batch.indices[first:] = [batch.materials.index(mat) for mat in materials]


def rail_pair(batch, x0, x1, y, materials):
    slate, edge, cast, soot = materials
    # Cross-sections follow the true circular mouth until it meets the continuous
    # slot. Beneath the lips is an open channel for the shoulder of the flying stud.
    mouth, radius = .013, .033
    rows = [(x0, mouth)]
    span = math.acos(mouth/radius)
    for x in STATIONS:
        if x0 < x < x1:
            for j in range(25):
                angle = span*(j/12 - 1)
                rows.append((x+radius*math.sin(angle), radius*math.cos(angle)))
    rows.append((x1, mouth))
    section_mats = [slate, cast, slate, slate, edge, slate, cast, cast, soot, soot, slate]
    for sign in (-1, 1):
        verts, faces, mats = [], [], []
        for x, lip in rows:
            section = [(lip, .0345), (lip+.002, .037), (.041, .037), (.045, .039),
                       (.053, .039), (.058, .038), (.061, .034), (.061, .013),
                       (.048, .013), (.048, .025), (lip, .025)]
            verts.extend((x, y+sign*w, z) for w, z in section)
        n = len(section_mats)
        faces.extend([tuple(range(n)), tuple(reversed(range(len(verts)-n, len(verts))))])
        mats.extend((slate, slate))
        for i in range(len(rows)-1):
            for j in range(n):
                k = (j+1) % n
                faces.append((i*n+j, (i+1)*n+j, (i+1)*n+k, i*n+k))
                mats.append(section_mats[j])
        if sign < 0:
            faces = [face[::-1] for face in faces]
        append_coloured(batch, verts, faces, mats)


def socket(batch, x, y, z, radius, head, well):
    """A low conical screw crown with an actual hexagonal drive below the surface."""
    verts = []
    for r, dz in ((1, 0), (.85, .0036), (.40, .0036), (.32, .0016), (.32, .0002)):
        for i in range(24):
            a = i*math.tau/24
            # Intersect the circular radial sample with the flat of a regular hexagon.
            rr = r if r > .4 else r*math.cos(math.pi/6)/math.cos(a % (math.pi/3)-math.pi/6)
            verts.append((x+radius*rr*math.cos(a), y+radius*rr*math.sin(a), z+dz))
    faces, mats = [], []
    for row, mat in enumerate((head, head, well, well)):
        for i in range(24):
            k = (i+1) % 24
            faces.append((row*24+i, row*24+k, (row+1)*24+k, (row+1)*24+i))
            mats.append(mat)
    faces.append(tuple(range(96, 120)))
    mats.append(well)
    append_coloured(batch, verts, faces, mats)


def rounded_plate(batch, x, y, depth, half_x, half_y, corner, mat):
    outline = []
    for q, (cx, cy) in enumerate(((half_x-corner, half_y-corner), (-half_x+corner, half_y-corner),
                                  (-half_x+corner, -half_y+corner), (half_x-corner, -half_y+corner))):
        for j in range(7):
            a = (q+j/6)*math.pi/2
            outline.append((x+cx+corner*math.cos(a), y+cy+corner*math.sin(a)))
    n = len(outline)
    verts = [(px, py, z) for z in depth for px, py in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces.extend((i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n))
    batch.append(verts, faces, mat)


def build(scene):
    if LABEL in scene.objects:
        return scene.objects[LABEL]
    source = scene.objects[GASKETS]
    lift, collection = source.parent, source.users_collection[0]
    palette = ("Secondary galvanized members", "Machined aluminium contact face",
               "Graphite / phosphated casting", "Blackened equipment pocket", "Cable jacket and panel seal")
    slate, edge, cast, soot, black = (bpy.data.materials["V2 North / "+suffix] for suffix in palette)
    remove_original_parts(scene)
    rails, shoes = MeshBatch(), MeshBatch()
    # Divide the extrusions on solid land halfway between two machined pockets.
    joints = [-4.73, *(STATIONS[i]+PITCH/2 for i in (10, 22, 34, 46, 58)), 6.77]
    for y in TRACK_Y:
        box(rails, (1.02, y, .008), (11.5, .128, .014), black)
        for left, right in zip(joints, joints[1:]):
            rail_pair(rails, left+.003, right-.003, y, (slate, edge, cast, soot))
        for x in joints[1:-1]:
            for dx in (-.045, .045):
                for dy in (-.0485, .0485):
                    socket(rails, x+dx, y+dy, .0392, .009, slate, soot)
        for x in (joints[0]+.04, joints[-1]-.04):
            rounded_plate(shoes, x, y, (.023, .041), .038, .057, .009, cast)
            for dy in (-.026, .026):
                socket(rails, x, y+dy, .0413, .009, slate, soot)
    # Keep the actual D handles. Replace each featureless base with a shouldered
    # bogie, hinge knuckles and flush attaching screws; the bolt axes follow the hinge.
    for x, y in ANCHORS:
        rounded_plate(shoes, x, y, (.007, .024), .152, .094, .022, black)
        rounded_plate(shoes, x, y, (.022, .052), .149, .090, .022, cast)
        for dx in (-.099, .099):
            for side in (-1, 1):
                xx = x+dx+side*.024
                rounded_plate(shoes, xx, y, (.052, .070), .010, .035, .006, slate)
                sleeve(shoes, (xx-.010, y, .067), (xx+.010, y, .067), .026, slate, 24)
            sleeve(shoes, (x+dx-.038, y, .067), (x+dx+.038, y, .067), .011, edge, 16)
            for dy in (-.059, .059):
                socket(rails, x+dx, y+dy, .0523, .011, slate, soot)
    tracks = rails.make(LABEL, collection)
    tracks.parent = lift
    bogies = shoes.make("Gallery still / captive floor shoes and hinge pins", collection, .0016)
    bogies.parent = lift
    bogies.modifiers[0].segments = 3
    return tracks
