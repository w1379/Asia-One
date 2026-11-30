"""West Court and the Luyin ferry berth, measured from the original survey."""
from pathlib import Path
import math

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent


def site(x, s, h):
    return Vector((x, (4-h)*math.cos(s/4), (4-h)*math.sin(s/4)))


def court(x, y, z):
    angle = math.radians(1.823)
    a = 14.21210 / 4
    axial = Vector((1, 0, 0))
    tangent = Vector((0, -math.sin(a), math.cos(a)))
    up = Vector((0, -math.cos(a), -math.sin(a)))
    delta_x = x*math.cos(angle) - y*math.sin(angle)
    delta_s = x*math.sin(angle) + y*math.cos(angle)
    return site(7.66270,14.21210,.0012) + .001*(axial*delta_x+tangent*delta_s+up*z)


def quay(x, y, z):
    return Vector((4.826 + x/1000, (4-z/1000)*math.sin(y/4000),
                  -(4-z/1000)*math.cos(y/4000)))


def shore(x):
    return -35 + 12*math.sin((4.826+x/1000-4.6)*4.2)


def evening_timetable(scene):
    name = 'West Court print / folded ferry timetable'
    if name in bpy.data.objects:
        return
    cx, cy, tabletop = 6.57+.053, -10.76+.177, 16.62+.787+.018
    width, height = .252,.173
    angle = math.radians(-13)
    us, vs = (0,.05,.32,.50,.53,.82,.925,1), (0,.11,.51,.88,1)
    vertices, coordinates, faces = [], [], []
    for j,v in enumerate(vs):
        for i,u in enumerate(us):
            x,y = (u-.5)*width, (v-.5)*height
            # The back corner has lifted slightly. The old accordion fold still
            # raises the paper a few millimetres above its supporting slats.
            fold = .0051 * max(0, 1-abs(u-.50)*2)
            curl = .0072 * max(0,(u-.82)/.18)**2 * max(0,(v-.50)/.50)**2
            z = tabletop + .0008 + fold + curl + .0006*math.sin(math.pi*v)
            vertices.append(court(cx+x*math.cos(angle)-y*math.sin(angle),
                                  cy+x*math.sin(angle)+y*math.cos(angle),z))
            coordinates.append((u,v))
            if i and j:
                k = j*len(us)+i
                faces.append((k-len(us)-1,k-len(us),k,k-1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces); mesh.update()
    uv = mesh.uv_layers.new(name='Sheet')
    for poly in mesh.polygons:
        for k in poly.loop_indices:
            uv.data[k].uv = coordinates[mesh.loops[k].vertex_index]
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    bsdf = next(node for node in mat.node_tree.nodes if node.type=='BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = .84
    bsdf.inputs['Specular IOR Level'].default_value = .19
    img = mat.node_tree.nodes.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(str(HERE / 'liangtan_evening_timetable.png'),check_existing=True)
    img.image.pack()
    mat.node_tree.links.new(img.outputs['Color'],bsdf.inputs['Base Color'])
    mesh.materials.append(mat)


VIEWS = {
    'evening_tea': (785, court(4.82,-9.32,17.86), court(78,-42,23.4), 22),
    'ferry_sunset': (470, quay(47.9,shore(24)+27.8,4.30), quay(272,shore(24)+69,40.7), 24),
}


def apply_camera(scene, view_id):
    frame, eye, target, lens = VIEWS[view_id]
    scene.frame_set(frame)
    for marker in scene.timeline_markers:
        marker.camera = None
    for collection in scene.collection.children:
        if not collection.name.startswith('07  |'):
            collection.hide_render = collection.get('shot_family') == 'EXTERIOR'
    if view_id == 'evening_tea':
        evening_timetable(scene)
    paper = bpy.data.objects.get('West Court print / folded ferry timetable')
    if paper:
        paper.hide_render = view_id != 'evening_tea'
    # The low berth's work light otherwise puts a hot, white pool directly
    # in the new sightline. Retain the cabin fill and the axial sun reflection.
    berth_light = bpy.data.lights.get('Luyin / shuttle berth reflection')
    if berth_light:
        if 'print_reference_energy' not in berth_light:
            berth_light['print_reference_energy'] = berth_light.energy
        scale = .26 if view_id == 'ferry_sunset' else 1.
        berth_light.energy = berth_light['print_reference_energy'] * scale
    view = (target - eye).normalized()
    up = Vector((0,-eye.y,-eye.z)).normalized()
    right = view.cross(up).normalized()
    data = bpy.data.cameras.new('Print camera / ' + view_id)
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = 36
    data.lens = lens
    data.clip_start, data.clip_end = .00008, 130
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    obj.matrix_world = Matrix((right, right.cross(view).normalized(), -view)).transposed().to_4x4()
    obj.location = eye
    scene.camera = obj
    print('STUDY', view_id, frame, tuple(eye), tuple(target), lens,flush=True)
    return obj
