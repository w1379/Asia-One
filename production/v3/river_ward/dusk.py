"""Late municipal twilight shared by the nine South Bank survey cameras."""
import bpy
from mathutils import Vector

from river_ward.common import far, mat, near, point, section


# The film already animates the axial lamps, lit road atlas, windows and volume.
# This time falls in the handoff while a low, warm afterglow is still plausible.
SURVEY_FRAME = 948


def reflected_light(name, eye, target, energy, size, colour):
    light = bpy.data.objects[name]
    light.location = point(*eye)
    light.rotation_euler = (point(*target) - light.location).to_track_quat('-Z', 'Y').to_euler()
    light.data.shape = 'DISK'
    light.data.size = size / 1000
    light.data.energy = energy
    light.data.color = colour
    # These large panels stand in for indirect sky. The actual city and glass
    # already supply the resolved specular reflection, including the real lamps.
    light.visible_glossy = False


def light_fittings(scene):
    """Register actual downward emitters on the lower faces of the modelled opals."""
    fittings = {
        'Municipal fittings / avenue lanterns, signals, seats and tree trenches':
            ('Avenue', 'Opal luminaire', .00022, (1, .70, .45)),
        '南埠滨水大街 / flagstone quay, park paths and complete street furniture':
            ('Quay', 'civic opal lens', .00021, (1, .51, .26)),
        '鹭汀桥 / pedestrian parapets and lanterns':
            ('Bridge', 'civic opal lens', .000115, (1, .69, .46)),
    }
    collection = section('街区照明 / Reflected daylight')
    for object_name, (line, lens, energy, colour) in fittings.items():
        mesh_object = scene.objects[object_name]
        mesh = mesh_object.data
        slots = {i for i, m in enumerate(mesh.materials) if m.name == 'South Bank / ' + lens}
        if not slots:
            raise ValueError(f'No lamp lens found in {object_name}')
        heads = [face for face in mesh.polygons if face.material_index in slots and face.normal.z < -.98]
        if not heads:
            raise ValueError(f'No downward face found in {object_name}')
        for i, face in enumerate(heads, 1):
            name = f'South Bank lamp / {line} {i:02d}'
            obj = bpy.data.objects.get(name)
            if obj is None:
                lamp = bpy.data.lights.new(name, 'AREA')
                obj = bpy.data.objects.new(name, lamp)
                collection.objects.link(obj)
            normal = (mesh_object.matrix_world.to_3x3() @ face.normal).normalized()
            # Offset the tilted optical disc below the opal's sealed housing.
            obj.location = mesh_object.matrix_world @ face.center + normal * .000034
            direction = normal
            if line == 'Quay':
                # Asymmetric walkway optics put the centre of the beam out on
                # the flagstones, clear of the planter and its stone curb.
                along_quay = (mesh_object.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
                direction = (normal + .45 * along_quay).normalized()
            obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
            obj.visible_volume_scatter = False
            lamp = obj.data
            lamp.shape = 'DISK'
            lamp.size = .00026
            lamp.spread = 2.15 if line == 'Quay' else 2.6
            lamp.energy = energy
            lamp.color = colour


def clock_dials(scene):
    """Backlight only the four real 5.44 m opal panels, behind the clock hands."""
    mesh = scene.objects['Harbour Clock House / street building'].data
    material = mat('Clock house / opal dial', (.82, .70, .52), .53)
    glass = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    glass.inputs['Emission Color'].default_value = (1, .69, .41, 1)
    glass.inputs['Emission Strength'].default_value = .91
    if material.name in mesh.materials:
        return
    old_slot = mesh.materials.find('South Bank / RW architecture / paper')
    slot = len(mesh.materials)
    faces = [f for f in mesh.polygons if f.material_index == old_slot and
             len(f.vertices) == 64 and abs(f.normal.z) < .035 and 23 < f.area < 23.4]
    if len(faces) != 8:
        raise ValueError(f'Expected both caps of four clock dials, found {len(faces)}')
    mesh.materials.append(material)
    for f in faces:
        f.material_index = slot


def landmarks(scene):
    """Low-mounted asymmetric floodlights at the arch shoes and clock cornice."""
    from river_ward.waterfront import BRIDGE, bridge_z

    collection = section('街区照明 / Reflected daylight')
    foot, other_foot = near(BRIDGE) + 40, far(BRIDGE) - 39
    rise = (other_foot - foot) * .148
    placements = []
    for i, (y, direction) in enumerate(((foot, 1), (other_foot, -1))):
        for side in (-1, 1):
            t = .115
            arch_x = BRIDGE + side * (6.65 - .80 * 4 * t * (1 - t))
            target_y = y + direction * (other_foot - foot) * t
            target_z = bridge_z(target_y) + .57 + rise * 4 * t * (1 - t)
            placements.append((f'Arch shoe {i+1}-{side:+d}',
                (BRIDGE + side * 7.36, y + direction * 1.50, bridge_z(y) + .48),
                (arch_x, target_y, target_z), .00165, .53, (1, .64, .37)))
    # Ground + three full storeys, then the louvred belfry and dial stage.
    x, y = -92.7, -14.8
    clock_base = 4.95 + 3 * 3.67 + .12
    for i, (dx, dy) in enumerate(((0, 1), (1, 0), (-1, 0), (0, -1))):
        placements.append((f'Clock cornice {i+1}',
            (x + dx * 5.68, y + dy * 5.68, clock_base + 7.51),
            (x + dx * 4.78, y + dy * 4.78, clock_base + 12.9), .000115, 1.20, (1, .70, .44)))
    for label, start, end, energy, width, colour in placements:
        name = 'South Bank lamp / ' + label
        obj = bpy.data.objects.get(name)
        if obj is None:
            obj = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SPOT'))
            collection.objects.link(obj)
        obj.location = point(*start)
        obj.rotation_euler = (point(*end) - obj.location).to_track_quat('-Z', 'Y').to_euler()
        obj.visible_volume_scatter = False
        light = obj.data
        light.energy = energy
        light.color = colour
        light.spot_size = width
        light.spot_blend = .87
        light.shadow_soft_size = .000105


def apply_dusk(scene=None):
    scene = scene or bpy.context.scene
    scene.frame_set(SURVEY_FRAME)
    # Oblique warm return is weaker than the broad reflected blue vault. Its
    # source is towards the axial suns in the east, above the far bank, so it
    # grazes the tower reveals instead of throwing a white top light on the quay.
    reflected_light('Reservoir daylight', (495, 330, 236), (-6, -60, 50),
                    .77, 295, (1, .44, .25))
    reflected_light('Clerestory skylight', (-125, 440, 360), (0, -55, 20),
                    1.15, 590, (.39, .58, 1))
    bpy.data.lights['District skylight / 02'].exposure = -1.4
    # The film negative clipped individual direct-light samples at 16. On
    # this 45 km emissive habitat that biases the low-probability local lamps
    # dark, even after convergence. Keep their metered incident irradiance.
    scene.cycles.sample_clamp_direct = 0
    for i in range(1, 4):
        bpy.data.lights[f'Fusion {i} | light'].exposure = -1.55
    # Reuse the film's distance-based mist pass and restrained optical bloom.
    # The far wall is kilometres away. Foreground streets retain their clean blacks.
    scene.world.mist_settings.start = .3
    scene.world.mist_settings.depth = 12.
    scene.render.use_compositing = True
    light_fittings(scene)
    landmarks(scene)
    clock_dials(scene)
    scene['South Bank twilight'] = 'Municipal lighting handover, vault return, quay and clock lights'
