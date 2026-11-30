"""North terminal exterior, with procedural shield equipment in hull coordinates."""
import math
import random

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

V = Vector
FULL = (3888, 2592)


def small_works():
    """Fit 15–110 metre cabinet rows and joint access hardware to primary shield rafts."""
    ship = next(c for c in bpy.data.collections if c.name.startswith("E.1 |"))
    hull = next(o for o in ship.objects if o.name.startswith("Shield rafts |"))
    graph = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(hull, graph)
    M = lambda s: bpy.data.materials["E / "+s]
    mats = [M("Oxide primer 02"), M("Oxide primer 01"), M("Uncoated graphite ribs"),
            M("Bare shield lips"), M("Ceramic maintenance panels"), M("Aged safety ochre"),
            M("Red oxide ceramic"), M("White dock lamps"), M("Sodium berth beacons")]
    # Geometry is generated in the spin-parented shield's local coordinates.
    vertices, faces, indices = [], [], []
    dirs = tuple((i,j) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)))
    rng = random.Random(48529)
    X = V((1,0,0))
    def face(points, material):
        k = len(vertices)
        vertices.extend(points)
        faces.append(tuple(range(k,k+len(points))))
        indices.append(material)
    for _ in range(1800):
        x = rng.uniform(.25,44.7)
        t = rng.uniform(1.12,3.58)
        outward = V((0,math.cos(t),math.sin(t)))
        p,n,_,_ = tree.ray_cast(X*x + outward*4.5, -outward, .55)
        if p is None or n.dot(outward)<.93:
            continue
        along = (X - n*n.dot(X)).normalized()
        across = n.cross(along).normalized()
        span = rng.uniform(.016,.076)
        half = rng.uniform(.006,.022)
        def rect(c, a, b, material):
            face([c + i*a*along + j*b*across for i,j in dirs], material)
        # Every bank links its individual buffer boxes with an inspection stripe.
        p += n*.0011
        rect(p, span*1.06, half*1.32, 2)
        count = rng.choice((1,2,3,4,5))
        steel = rng.choices((0,1,3,4),weights=(5,8,3,1))[0]
        for j in range(count):
            c = p + (2*j-count+1)*span/count*along
            rect(c+n*.00035, span*.91/count, half*.93, steel)
            if rng.random()<.38:
                rect(c+n*.00052 - across*half*.47, span*.71/count, half*.13, 2)
        if rng.random()<.21:
            c = p+n*.0006 + along*(span*.68) - across*(half*.86)
            rect(c, max(.0013,span*.105), half*.2, rng.choice((4,5,6)))
        if rng.random()<.045:
            c = p+n*.0008 - along*(span*.95)
            rect(c, .0019,.0015,rng.choice((7,8)))
    mesh = bpy.data.meshes.new("Shield raft | replaceable line units")
    mesh.from_pydata(vertices,[],faces)
    for mat in mats: mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index",indices)
    mesh.update()
    obj = bpy.data.objects.new("North service | local circuit boxes, grouped vents, reflector strips",mesh)
    ship.objects.link(obj)
    bpy.data.collections.get("E.4 | Exterior lighting receivers").objects.link(obj)
    obj.parent = hull

    # In metalworking terms a raft comprises replacement plates, a mastic edge
    # and a shallow undercut. Use 190 × 96 m plates staggered at each girth.
    for mat in [M("Oxide primer %02d"%i) for i in range(7)]:
        tree = mat.node_tree
        node, link = tree.nodes.new, tree.links.new
        geom = node("ShaderNodeNewGeometry")
        sep = node("ShaderNodeSeparateXYZ")
        link(geom.outputs["Position"],sep.inputs[0])
        def op(kind, a, b=None):
            f = node("ShaderNodeMath")
            f.operation = kind
            for idx,k in enumerate((a,b)):
                if k is None: continue
                if isinstance(k,(float,int)): f.inputs[idx].default_value=k
                else: link(k,f.inputs[idx])
            return f.outputs[0]
        circ = op("MULTIPLY", op("ARCTAN2", sep.outputs[2],sep.outputs[1]), 41.97)
        row = op("FLOOR",circ)
        across = op("ADD",op("MULTIPLY",sep.outputs[0],5.26),op("MULTIPLY",row,.472))
        dist = lambda coord: op("ABSOLUTE",op("SUBTRACT",op("FRACT",op("ADD",coord,.5)),.5))
        edge_distance = op("MINIMUM",op("MULTIPLY",dist(across),.19),op("MULTIPLY",dist(circ),.096))
        width = op("MINIMUM",1,op("MULTIPLY",edge_distance,850))
        # Groove/flat reflectance ratio is only 1:1.6 to preserve macro forms.
        value = op("MULTIPLY_ADD",width,.38)
        value.node.inputs[2].default_value=.62
        p = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        old = p.inputs["Base Color"].links[0].from_socket
        tint = node("ShaderNodeMixRGB"); tint.blend_type="MULTIPLY"; tint.inputs[0].default_value=1
        link(old,tint.inputs[1]);link(value,tint.inputs[2]);link(tint.outputs[0],p.inputs["Base Color"])
        bump = node("ShaderNodeBump")
        bump.inputs["Strength"].default_value=.31
        bump.inputs["Distance"].default_value=.0004
        link(width,bump.inputs["Height"]);link(bump.outputs["Normal"],p.inputs["Normal"])


def blackout_background(scene):
    # The photographic star card covers the original camera cone. Beyond its
    # edges keep space black without changing indirect illumination on the hull.
    world = scene.world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    out = next(n for n in nodes if n.type == "OUTPUT_WORLD" and n.is_active_output)
    previous = out.inputs["Surface"].links[0].from_socket
    mix = nodes.new("ShaderNodeMixShader")
    ray = nodes.new("ShaderNodeLightPath")
    vacuum = nodes.new("ShaderNodeBackground")
    vacuum.inputs[0].default_value = (.00038,.00068,.00102,1)
    links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(previous, mix.inputs[1])
    links.new(vacuum.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs["Surface"])


def breakwater(scene):
    scene.frame_set(94)
    scene.render.use_motion_blur = False
    for col in scene.collection.children:
        if not col.name.startswith("07  |"):
            col.hide_render = col.get("shot_family") != "EXTERIOR"
    camera = scene.camera
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    camera.data.dof.use_dof = False
    next(o for o in bpy.data.objects if o.name.startswith("Passenger tender L-217")).animation_data_clear()
    blackout_background(scene)
    small_works()
    eye = (-2.5,-7.15,3.5)
    aim = (9.6,-2.6,2.25)
    focal, degrees = 33, -17
    blocking = (.29,.24,.145)
    cam = scene.camera
    cam.location = eye
    ray = (V(aim) - V(eye)).normalized()
    attitude = ray.to_track_quat("-Z", "Y") @ Quaternion((0,0,1), math.radians(degrees))
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = attitude
    cam.data.lens = focal
    right, up = attitude @ V((1,0,0)), attitude @ V((0,1,0))
    tender = next(o for o in bpy.data.objects if o.name.startswith("Passenger tender L-217"))
    u, v, dist = blocking
    width = 36/focal * dist
    tender.location = V(eye) + dist*ray + (u-.5)*width*right + (.5-v)*width*(FULL[1]/FULL[0])*up
    # The ship is yawed across our line of sight while turning for the port.
    forward = (ray*.58 + right*.87 + up*.16).normalized()
    top = Quaternion(forward, math.radians(-21)) @ up
    side = top.cross(forward).normalized()
    top = forward.cross(side).normalized()
    tender.rotation_quaternion = Matrix((forward,side,top)).transposed().to_quaternion()
    bpy.context.view_layer.update()
    return cam
