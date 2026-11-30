"""Level camera centres in Edition III and its separate, detailed city set."""
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

V3 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(V3), str(V3 / 'still_folio')]

import bridge
from exterior import blackout_background
import photography
import urban
import layout


FRAMES = {'gallery': 1584, 'tea': 785, 'ferry': 301, 'bridge': 740,
          'escort': 260, 'freight': 196, 'market_lane': 360, 'court_lane': 535,
          'east_roof': 590, 'skywalk': 324, 'crossing': 321, 'tower_roof': 380}
QUARTER = layout.DISTRICT_SHOTS
FRAMES.update(market_detail=360, roof_detail=380, book_arcade=360, print_loggia=360,
              crossing_detail=321, cycle_works=321)
EXTERIORS = ('escort', 'freight')


def city_view(eye, target):
    return eye, target - eye, Vector((0, -eye.y, -eye.z))


def scout_view(scene, shot):
    if shot == 'escort':
        tender = next(o for o in scene.objects if o.name.startswith('Passenger tender L-217'))
        eye = tender.matrix_world.translation + Vector((-.045, -.016, -.009))
        return eye, Vector((5, 0, .5)) - eye, Vector((0, 0, 1))
    if shot == 'freight':
        # From the shoulder of the cylinder the gantry is silhouetted against the two discs.
        spin = next(o for o in scene.objects if o.name.startswith('Habitat rotation'))
        angle = 1.49
        up = Vector((0, cos(angle), sin(angle)))
        eye = spin.matrix_world @ (Vector((7.95, 0, 0)) + 4.65 * up)
        heading = Vector((.45, .90*sin(angle), -.90*cos(angle)))
        rotation = spin.matrix_world.to_quaternion()
        return eye, rotation @ heading, rotation @ up
    if shot in ('market_lane', 'market_detail'):
        # Surveyed fruit stand at X=8.06126 km, arc=1.03765 km.
        return city_view(urban.site(8.0674, 1.0410, .00358),
                         urban.site(8.030, 1.029, .00358))
    if shot in ('crossing', 'crossing_detail'):
        return city_view(urban.site(6.2400, 6.9590, .00361),
                         urban.site(6.1400, 6.9820, .00361))
    if shot == 'court_lane':
        return city_view(urban.court(19, -24.5, 1.9), urban.court(-29, -18.6, 1.9))
    if shot == 'east_roof':
        # Coordinates in metres on the seven-storey west wing of East Court.
        plate = next(o for o in scene.objects if o.name.startswith('East / terrace houses / original Poly'))
        eye = plate.matrix_world @ Vector((-25.9, -14.15, 4.06+6*3.14+1.65))
        target = plate.matrix_world @ Vector((-40, -55, 24.55))
        return city_view(eye, target)
    if shot == 'skywalk':
        # Midpoint of the northernmost pair of towers, on the upper bridge slab.
        def point(x, s, h):
            a = -.12
            return urban.site(6.91+x*cos(a)-s*sin(a), 24.08+x*sin(a)+s*cos(a), h)
        return city_view(point(-.055, -.0439, .07775), point(-.037, .044, .07775))
    if shot in ('tower_roof', 'roof_detail'):
        return city_view(urban.site(8.0960, .9032, .20404), urban.site(7.997, .993, .20404))
    if shot == 'book_arcade':
        return city_view(urban.site(8.0660, 1.0108, .00321), urban.site(8.084, .999, .00321))
    if shot == 'print_loggia':
        return city_view(urban.site(7.975812435, 1.078598990, .070559550),
                         urban.site(8.0674, 1.0410, .0706))
    if shot == 'cycle_works':
        return city_view(urban.site(6.1816144, 6.9855297, .0032279),
                         urban.site(6.17045, 6.99113, .00323))
    raise KeyError(shot)


def setup(scene, shot):
    """Prepare one freshly opened scene and return a camera for stereo rendering."""
    if shot in layout.QUAY_SHOTS:
        from river_ward.panoramas import location
        if (scene.get('North quay frontage') != 'Commercial embankment' or
                scene.get('South Bank study') != 'Civil twilight' or scene.frame_current != 948):
            raise ValueError('Open the saved North Quay civil twilight survey, frame 948')
        _, eye, direction = location(scene, shot[-2:])
        up = Vector((0, -eye.y, -eye.z))
        return level_camera(scene, shot, eye, direction, up, .00008, 130)
    if shot == 'gallery_aisle':
        # The new prints and negatives use a different title; Quest viewpoint 01 is identical.
        shot = 'gallery'
    if shot in QUARTER and not scene.get('Market quarter model'):
        raise ValueError('Open scenes/Asia One - City Districts.blend for the refined districts')
    photography.setup(scene)
    scene.frame_set(FRAMES[shot])
    source = bridge.piling(scene) if shot == 'bridge' else scene.camera
    for marker in scene.timeline_markers:
        marker.camera = None
    for collection in scene.collection.children:
        if not collection.name.startswith('07  |'):
            collection.hide_render = (collection.get('shot_family') == 'EXTERIOR') != (shot in EXTERIORS)

    if shot == 'tea':
        # Retain the seated position and folded timetable from the 4:3 photograph.
        urban.evening_timetable(scene)
        _, eye, target, _ = urban.VIEWS['evening_tea']
        direction = target - eye
        up = urban.court(0, 0, 1) - urban.court(0, 0, 0)
    elif shot in ('gallery', 'ferry', 'bridge'):
        expected = {'gallery': 'A |', 'ferry': 'B |', 'bridge': 'Liangtan portrait / piling'}[shot]
        if not source.name.startswith(expected):
            raise RuntimeError(f'Frame {scene.frame_current} opened on {source.name!r}')
        direction = source.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        if shot == 'gallery':
            # The film camera floats 4.06 m over the gallery. Advance 7.8 m to
            # the sloping observation edge and settle at a visitor's eye level.
            lift = next(obj for obj in scene.objects if obj.name.startswith('LIFT | Terminal origin'))
            eye = lift.matrix_world @ Vector((4.00, -.32, 1.65))
            up = lift.matrix_world.to_quaternion() @ Vector((0, 0, 1))
        else:
            # Keep the waterfront film and bridge photograph origins exactly.
            eye = source.matrix_world.translation.copy()
            up = Vector((0, -eye.y, -eye.z))

    else:
        eye, direction, up = scout_view(scene, shot)
        if shot in EXTERIORS:
            blackout_background(scene)

    return level_camera(scene, shot, eye, direction, up, .00005, 7000 if shot in EXTERIORS else 150)


def level_camera(scene, shot, eye, direction, up, near, far):
    up.normalize()
    front = (direction - up * direction.dot(up)).normalized()
    right = front.cross(up).normalized()
    data = bpy.data.cameras.new('VR 360 / ' + shot)
    data.clip_start, data.clip_end = near, far
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    camera.matrix_world = Matrix((right, up, -front)).transposed().to_4x4()
    camera.location = eye
    scene.camera = camera
    scene.render.use_motion_blur = False
    bpy.context.view_layer.update()
    return camera
