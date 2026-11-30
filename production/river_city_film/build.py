"""Create a separate city-led edit of Luyin's South and North Banks."""
from pathlib import Path
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT/'production/river_film'), str(ROOT/'production/v3')]
from river_ward.common import basis, point
from cinematography import poses, transform_key
import clocktower
import harbour


# The fourth camera of the river study is the original north-bank walking shot.
CUTS = (
    (1, 72, '01 River arrival', 'passage'),
    (73, 137, '02 Harbour Clock House', 'street'),
    (138, 183, '03 At the hour', 'dial'),
    (184, 300, '04 Between towers', 'skybridge'),
    (301, 375, '05 From the research link', 'bridge_market'),
    (376, 465, '06 Market Street', 'market_street'),
    (466, 552, '07 South Bank skyline', 'skyline'),
    (553, 696, '08 North Bank arcade', 'north'),
    (697, 789, '09 The office towers', 'upper'),
    (790, 900, '10 Park at dusk', 'park'),
)


def camera(collection, first, last, name, take):
    lens = bpy.data.cameras.new(name)
    lens.sensor_fit, lens.sensor_width = 'HORIZONTAL', 36
    lens.clip_start, lens.clip_end = .00008, 120
    obj = bpy.data.objects.new(name, lens)
    obj.rotation_mode = 'QUATERNION'
    collection.objects.link(obj)
    view = clocktower.view if take in ('street', 'dial') else harbour.view
    for frame in poses(first, last, 3):
        eye, aim, lens.lens = view(take, (frame-first)/(last-first))
        origin = point(*eye)
        forward = (point(*aim)-origin).normalized()
        up = basis(*eye).to_3x3() @ Vector((0,0,1))
        right = forward.cross(up).normalized()
        quat = Matrix((right,right.cross(forward),-forward)).transposed().to_quaternion()
        transform_key(obj, origin, quat, frame)
    return obj


def main():
    scene = bpy.context.scene
    source = Path(bpy.data.filepath)
    if source.name != 'Asia One - River Run.blend' or scene.frame_end != 900:
        raise ValueError('Start from the preserved River Run waterline edit')
    north = next(m.camera for m in scene.timeline_markers if m.frame == 553 and m.camera)
    for marker in list(scene.timeline_markers):
        scene.timeline_markers.remove(marker)
    collection = bpy.data.collections.new('Luyin City / shooting cameras')
    scene.collection.children.link(collection)
    for first,last,name,take in CUTS:
        obj = north if take == 'north' else camera(collection, first,last,name,take)
        scene.timeline_markers.new(name, frame=first).camera = obj
    mix = ROOT/'audio/river_city_film/mix.wav'
    if not mix.is_file():
        raise FileNotFoundError(mix)
    editor = scene.sequence_editor_create()
    for strip in list(editor.strips):
        if strip.type == 'SOUND':
            editor.strips.remove(strip)
    strip = editor.strips.new_sound('Luyin City / final stereo mix', str(mix), 1, 1)
    strip.sound.filepath = '//../audio/river_city_film/mix.wav'
    scene.frame_set(1)
    scene.camera = next(m.camera for m in scene.timeline_markers if m.frame == 1)
    scene.render.filepath = '//../cache/river_city_film/negative/'
    scene.cycles.samples, scene.cycles.adaptive_min_samples = 96, 19
    scene.cycles.adaptive_threshold = .025
    scene['Luyin City edit'] = 'The launch introduces the city; from frame 73 every camera is on land.'
    dest = source.with_name('Asia One - Luyin City.blend')
    tmp = dest.with_suffix('.partial.blend')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=True, relative_remap=False)
    os.replace(tmp, dest)
    print('CITY FILM', dest, flush=True)


if __name__ == '__main__':
    main()
