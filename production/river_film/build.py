"""Build the editable River Run scene from the preserved North Quay survey."""
from pathlib import Path
import argparse
import os
import sys

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'production/v3')]

from photography import activate
import cinematography
import frontage_extension
import lighting
import opening
import watercraft
import waves


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--study', action='store_true', help='Build a silent lighting and camera study')
    options = args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source = ROOT / 'scenes/Asia One - Luyin North Quay.blend'
    if Path(bpy.data.filepath).resolve() != source:
        raise ValueError(f'Open the saved North Quay set: {source}')
    scene = bpy.context.scene
    scene.name = '绿荫行舟  ·  River Run'
    scene.sequence_editor_clear()
    rig = cinematography.build(scene)
    frontage_extension.build(scene)
    opening.apply(scene, 'waterline')
    watercraft.build(rig)
    lighting.apply(scene)
    waves.apply(scene)
    for option in ('use_multiview', 'use_border', 'use_sequencer'):
        setattr(scene.render, option, False)
    scene.render.use_compositing = scene.render.use_persistent_data = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .42
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.fps, scene.render.fps_base = 30, 1
    scene.cycles.samples, scene.cycles.adaptive_min_samples = 64, 12
    scene.cycles.adaptive_threshold = .032
    scene.cycles.use_animated_seed = False
    activate(scene)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '16'
    scene.render.image_settings.compression = 22
    scene.render.filepath = '//../cache/river_film/negative/'
    scene['Delivery format'] = '1920 x 1080 / square pixels / 30 fps / 30 seconds'
    if not options.study:
        mix = ROOT / 'audio/river_film/mix.wav'
        if not mix.is_file():
            raise FileNotFoundError(mix)
        strip = scene.sequence_editor_create().strips.new_sound('River Run / stereo printmaster', str(mix), 1, 1)
        strip.sound.filepath = '//../audio/river_film/mix.wav'
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
    destination = source.with_name('Asia One - River Run' + (' - Camera Study' if options.study else '') + '.blend')
    pending = destination.with_suffix('.partial.blend')
    bpy.context.preferences.filepaths.save_version = 0
    # The historic set stores its appended plant libraries under the original
    # drive letter. Resolve those two provenance links within the unpacked set.
    for group in (bpy.data.meshes, bpy.data.objects, bpy.data.materials, bpy.data.images,
                  bpy.data.collections, bpy.data.node_groups):
        for block in group:
            link = block.library_weak_reference
            if link:
                _, marker, tail = link.filepath.replace('\\', '/').partition('media/quay_gardens/')
                if marker:
                    link.filepath = '//../' + marker + tail
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(pending), compress=True, relative_remap=False)
    os.replace(pending, destination)
    print('FILM SCENE', destination, flush=True)


if __name__ == '__main__':
    main()

